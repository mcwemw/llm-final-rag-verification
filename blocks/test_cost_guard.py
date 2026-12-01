"""Cost guard (Muse C1 harness): attempt log, cost bases, budget and fail-safe stops.

Everything runs against a local fake of the chat-completions endpoint (httpx.MockTransport):
no network, no API key, no cost.
"""
import json
import sys
from pathlib import Path

import httpx
import pytest

from blocks.aligner import AlignedClaim
from blocks.baselines import RagasScorer
from blocks.cost_guard import (BUDGET_LEDGER, GUARD_STATE, TOKEN_LOG, ClaimFailed, CostGuard, GuardStop,
                               PriceTable, validate_token_log)

MUSE = "accounts/fireworks/models/muse-spark-open"
U, C, O = 1.25, 0.15, 4.25


@pytest.fixture
def table(tmp_path):
    p = tmp_path / "cost_pricing_table.json"
    p.write_text(json.dumps({"artifact_version": "test", "model_id": MUSE,
                             "rates": {"standard": {"uncached_input": U, "cached_input": C, "output": O}}}))
    return PriceTable(p)


def usage(p=1000, c=800, cached=200, reasoning=500, details=True):
    u = {"prompt_tokens": p, "completion_tokens": c, "total_tokens": p + c,
         "completion_tokens_details": {"reasoning_tokens": reasoning}}
    if details:
        u["prompt_tokens_details"] = {"cached_tokens": cached}
    return u


class FakeEndpoint:
    """Scripted chat-completions endpoint. Each HTTP request takes the next outcome:
    an int (error status), "connect" (no HTTP response), or a dict {"usage": ..., "tier": ...}.
    When the script runs out, every request succeeds with usage()."""

    def __init__(self, script=(), verdicts=(1, 0)):
        self.script = list(script)
        self.verdicts = verdicts
        self.n = 0

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.n += 1
        out = self.script.pop(0) if self.script else {"usage": usage()}
        if out == "connect":
            raise httpx.ConnectError("connection reset", request=request)
        if isinstance(out, int):
            headers = {"retry-after": "2"} if out == 429 else {}
            return httpx.Response(out, headers=headers, json={"error": {"message": f"fake {out}"}})
        stmts = [f"s{i}" for i in range(len(self.verdicts))]
        if "judge the faithfulness" in request.content.decode():
            content = {"statements": [{"statement": s, "reason": "r", "verdict": v}
                                      for s, v in zip(stmts, self.verdicts)]}
        else:
            content = {"statements": stmts}
        body = {"id": "x", "object": "chat.completion", "created": 0, "model": MUSE,
                "choices": [{"index": 0, "finish_reason": "stop",
                             "message": {"role": "assistant", "content": json.dumps(content)}}]}
        if out.get("usage") is not None:
            body["usage"] = out["usage"]
        if out.get("tier"):
            body["service_tier"] = out["tier"]
        return httpx.Response(200, json=body)


CLAIM = AlignedClaim(claim_text="Paris is the capital of France.", char_start=0, char_end=31,
                     cited_doc_id="d1", cited_span_text="Paris is the capital and largest city of France.",
                     alignment="explicit")
DOCS = [{"doc_id": "d1", "text": "Paris is the capital and largest city of France."}]


@pytest.fixture
def make(tmp_path, table):
    made = []

    def _make(script=(), cap=8.0, **guard_kw):
        from openai import AsyncOpenAI
        ep = FakeEndpoint(script)
        client = AsyncOpenAI(api_key="test", base_url="https://fake.fireworks/inference/v1", max_retries=6,
                             http_client=httpx.AsyncClient(transport=httpx.MockTransport(ep.handler)))
        sleeps = []

        async def sleep(s):
            sleeps.append(s)

        guard = CostGuard(tmp_path / "out", table, run_id="r1", method="ragas-llm-judge", model=MUSE,
                          max_cost_usd=cap, max_output_tokens=4096, sleep=sleep, **guard_kw)
        s = RagasScorer(client=client, provider="fireworks", model=MUSE, price_in_per_mtok=U,
                        price_out_per_mtok=O, guard=guard)
        s.set_question("What is the capital of France?")
        made.append(s)
        return s, guard, ep, sleeps

    yield _make
    for s in made:
        s.close()


def score(s, guard, claim_id="c1", run=1):
    guard.begin_claim(run, "b1", claim_id)
    return s.score(CLAIM, DOCS)


def log(guard, name=TOKEN_LOG):
    p = guard.out / name
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def est_usd(guard, rec):
    return (rec["est_input_tokens"] * U + rec["max_output_tokens"] * O) / 1e6


# ── mock: normal path ─────────────────────────────────────────────────────────

def test_exact_cached_split_records_every_attempt_and_prices_cached_tokens(make, table):
    s, guard, ep, _ = make()
    res = score(s, guard)
    recs = log(guard)
    assert ep.n == 2 and len(recs) == 2                       # RAGAS: 2 calls, 1 attempt each
    assert [r["call_index"] for r in recs] == [0, 1] and all(r["attempt"] == 1 for r in recs)
    assert all(r["cost_basis"] == "exact_cached_split" and r["superseded"] is False for r in recs)
    want = (800 * U + 200 * C + 800 * O) / 1e6                # (prompt - cached) x 1.25 + cached x 0.15 + out x 4.25
    assert all(abs(r["cost_usd"] - want) < 1e-12 for r in recs)
    assert recs[0]["cached_prompt_tokens"] == 200 and recs[0]["uncached_prompt_tokens"] == 800
    assert recs[0]["reasoning_tokens"] == 500 and recs[0]["service_tier"] == "default"
    assert validate_token_log(recs, table) == []
    assert abs(res.cost_usd - 2 * want) < 1e-12 and abs(guard.spent - 2 * want) < 1e-12
    assert not any(k in json.dumps(recs) for k in ("Paris", "France"))   # no claim / evidence text


def test_sdk_retries_are_off_under_the_guard(make):
    s, *_ = make()
    assert s.config["cost_guard"]["sdk_max_retries"] == 0


# ── missing fields ────────────────────────────────────────────────────────────

def test_missing_cached_split_is_upper_bound_all_uncached(make, table):
    s, guard, _, _ = make(script=[{"usage": usage()}, {"usage": usage(details=False)}], missing_split_max=0.5)
    score(s, guard)                                          # 1/2 = 50 %, not above the limit
    r = log(guard)[1]
    assert r["cost_basis"] == "upper_bound_all_uncached" and r["cached_tokens_reported"] is False
    assert r["cached_prompt_tokens"] is None and r["uncached_prompt_tokens"] == 1000
    assert abs(r["cost_usd"] - (1000 * U + 800 * O) / 1e6) < 1e-12
    assert validate_token_log(log(guard), table) == []


def test_missing_split_rate_at_10_percent_continues_above_stops_further_calls(make):
    ok, miss = {"usage": usage()}, {"usage": usage(details=False)}
    # 9 exact + 1 missing = 10 % (allowed); the next missing makes 2/11 > 10 % -> HOLD
    s, guard, ep, _ = make(script=[ok] * 9 + [miss] + [ok] * 2 + [miss])
    for i in range(6):                                       # 12 attempts
        score(s, guard, f"c{i}")
    assert guard.halted is None and guard.missing_split_rate == pytest.approx(1 / 12)
    with pytest.raises(GuardStop, match="missing_split_rate"):
        score(s, guard, "c6")                                # attempt 13 is missing: 2/13 > 10 %
    assert ep.n == 13                                        # its second call is not sent
    with pytest.raises(GuardStop):
        score(s, guard, "c7")
    assert ep.n == 13                                        # nothing sent after the HOLD


def test_attempts_without_usage_are_not_in_the_missing_split_denominator(make):
    s, guard, _, _ = make(script=[412, {"usage": usage()}, {"usage": usage(details=False)}],
                          missing_split_max=0.5)
    score(s, guard)
    assert guard.n_with_usage == 2 and guard.n_missing_split == 1    # the 412 is not counted


def test_http200_without_usage_is_no_usage_charged_and_stops_the_run(make, table):
    s, guard, ep, _ = make(script=[{"usage": None}])
    with pytest.raises(GuardStop, match="http200_no_usage"):
        score(s, guard)
    assert ep.n == 1                                          # instructor's retries cannot send again
    r, = log(guard)
    assert r["cost_basis"] == "no_usage" and r["cost_usd"] is None and r["http_status"] == 200
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    assert led[0]["charge_basis"] == "conservative_estimate" and led[0]["charge_usd"] > 0
    assert led[0]["charge_usd"] == pytest.approx(est_usd(guard, led[0]))
    assert validate_token_log(log(guard), table) == []


def test_http200_with_partial_usage_is_no_usage(make):
    s, guard, _, _ = make(script=[{"usage": {"prompt_tokens": 10}}])
    with pytest.raises(GuardStop, match="http200_no_usage"):
        score(s, guard)


# ── retries ──────────────────────────────────────────────────────────────────

def test_retry_numbering_superseded_and_failed_attempts_charged(make, table):
    s, guard, ep, sleeps = make(script=[412, 503])
    score(s, guard)
    recs = log(guard)
    first = [r for r in recs if r["call_index"] == 0]
    assert [(r["attempt"], r["http_status"], r["superseded"]) for r in first] == \
        [(1, 412, True), (2, 503, True), (3, 200, False)]
    assert [r["cost_basis"] for r in first] == ["no_usage", "no_usage", "exact_cached_split"]
    assert validate_token_log(recs, table) == []
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    failed = [x for x in led if x["http_status"] != 200]
    assert len(failed) == 2 and all(x["charge_usd"] == pytest.approx(est_usd(guard, x)) for x in failed)
    assert guard.spent == pytest.approx(sum(x["charge_usd"] for x in led))
    assert len(sleeps) == 2


def test_429_waits_retry_after_and_counts_as_an_attempt(make):
    s, guard, ep, sleeps = make(script=[429])
    score(s, guard)
    assert sleeps == [2.0] and ep.n == 3
    assert log(guard)[0]["http_status"] == 429 and log(guard)[0]["superseded"] is True


def test_http_400_is_not_retried_and_stops_the_run(make):
    s, guard, ep, _ = make(script=[400])
    with pytest.raises(GuardStop, match="http_400"):
        score(s, guard)
    assert ep.n == 1


def test_transport_failure_is_charged_in_the_ledger_and_counts_as_a_failure(make, table):
    s, guard, ep, _ = make(script=["connect"])
    score(s, guard)
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    assert led[0]["http_status"] is None and led[0]["charge_basis"] == "conservative_estimate"
    recs = log(guard)                                        # token log: HTTP responses only
    assert [r["attempt"] for r in recs if r["call_index"] == 0] == [1]
    assert validate_token_log(recs, table) == []


def test_transport_failure_ledger_record_fields_and_numbering(make, table):
    """Emma round 2 (1): a transport failure (no HTTP status) is in the budget ledger with its error
    type and attempt number, is charged > 0, and is NOT recorded as token usage."""
    s, guard, ep, _ = make(script=["connect", {"usage": usage()}])
    score(s, guard)
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    call0 = [x for x in led if x["call_index"] == 0]
    assert [(x["attempt_sent"], x["http_status"]) for x in call0] == [(1, None), (2, 200)]
    fail = call0[0]
    assert fail["error_type"] == "APIConnectionError"          # httpx ConnectError as raised by the SDK
    assert fail["cost_basis"] == "no_usage" and fail["charge_basis"] == "conservative_estimate"
    assert fail["charge_usd"] > 0 and fail["charge_usd"] == pytest.approx(est_usd(guard, fail))
    assert guard.spent == pytest.approx(sum(x["charge_usd"] for x in led))   # in the cumulative budget
    assert fail["spent_usd_after"] == pytest.approx(fail["charge_usd"])
    # token log: only the HTTP 200 of call 0, numbered attempt 1 of the HTTP attempts, not superseded
    recs = [r for r in log(guard) if r["call_index"] == 0]
    assert [(r["attempt"], r["http_status"], r["superseded"]) for r in recs] == [(1, 200, False)]
    assert guard.n_with_usage == 2                             # the failure is not a usage record
    assert validate_token_log(log(guard), table) == []


def test_transport_failures_count_toward_the_claim_and_run_failure_caps(make):
    """Emma round 2 (1): transport failures count as failed attempts, never as usage."""
    s, guard, ep, _ = make(script=["connect"] * 3)
    with pytest.raises(ClaimFailed):
        score(s, guard)
    assert ep.n == 3 and guard.run_consecutive_failures == 3
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    assert all(x["error_type"] == "APIConnectionError" for x in led)
    assert [x["attempt_sent"] for x in led] == [1, 2, 3] and all(x["http_status"] is None for x in led)
    assert all(x["charge_usd"] > 0 for x in led) and guard.spent == pytest.approx(sum(x["charge_usd"] for x in led))
    assert log(guard) == [] and guard.n_with_usage == 0      # nothing in the token log


# ── failure caps ─────────────────────────────────────────────────────────────

def test_three_consecutive_failures_stop_the_claim_not_the_run(make, table):
    s, guard, ep, _ = make(script=[412, 412, 412])
    with pytest.raises(ClaimFailed):
        score(s, guard, "c1")
    assert ep.n == 3                                          # instructor re-calls are refused unsent
    assert guard.halted is None
    score(s, guard, "c2")                                     # the run goes on
    assert ep.n == 5
    assert validate_token_log(log(guard), table) == []


def test_instructor_outer_retries_cannot_bypass_the_guard(make):
    """Emma round 2 (2): regression. instructor (inside RAGAS) retries any exception by calling the
    guarded create again. After the claim's 3rd consecutive failure, those outer retries must be
    refused before a request is sent."""
    s, guard, ep, _ = make(script=[412] * 3)
    entered = []
    inner = guard.guarded_call

    async def counting(send, kwargs):                         # every call coming down from instructor
        entered.append(guard.ctx["consecutive_failures"])
        return await inner(send, kwargs)

    guard.guarded_call = counting
    with pytest.raises(ClaimFailed):
        score(s, guard, "c1")
    assert len(entered) >= 2                                  # instructor really retried from outside
    assert entered[1:] == [3] * (len(entered) - 1)            # ... only after the cap was reached
    assert ep.n == 3                                          # ... and none of those retries was sent
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    assert len(led) == 3 and {x["call_index"] for x in led} == {0}
    # a further outer retry of the same claim (no new begin_claim) is refused unsent as well
    with pytest.raises(ClaimFailed):
        s.score(CLAIM, DOCS)
    assert ep.n == 3


def test_instructor_outer_retries_cannot_bypass_a_run_halt(make):
    """Emma round 2 (2): same for a run-level halt (HTTP 400): no outer retry gets a request out."""
    s, guard, ep, _ = make(script=[400])
    entered = []
    inner = guard.guarded_call

    async def counting(send, kwargs):
        entered.append(1)
        return await inner(send, kwargs)

    guard.guarded_call = counting
    with pytest.raises(GuardStop, match="http_400"):
        score(s, guard)
    assert len(entered) >= 2 and ep.n == 1


def test_ten_consecutive_failures_stop_the_run(make):
    s, guard, ep, _ = make(script=[412] * 12)
    for i in range(3):                                        # 9 failures, 3 claims abandoned
        with pytest.raises(ClaimFailed):
            score(s, guard, f"c{i}")
    with pytest.raises(GuardStop, match="run_failure_cap"):
        score(s, guard, "c3")
    assert ep.n == 10


def test_a_success_resets_the_consecutive_failure_counts(make):
    s, guard, ep, _ = make(script=[412, 412] + [{"usage": usage()}] + [412, 412])
    score(s, guard)
    assert guard.halted is None and guard.run_consecutive_failures == 0


def test_non_default_service_tier_stops_the_run(make):
    s, guard, ep, _ = make(script=[{"usage": usage(), "tier": "priority"}])
    with pytest.raises(GuardStop, match="service_tier"):
        score(s, guard)                                       # the claim's second call is not sent
    assert ep.n == 1 and log(guard)[0]["service_tier"] == "priority"


# ── cost cap ─────────────────────────────────────────────────────────────────

def test_cap_is_checked_before_each_attempt_and_never_exceeded(make):
    s, guard, ep, _ = make(cap=0.03)
    # one attempt is charged ~$0.0049 but may cost up to ~$0.02 (4096 output tokens): after the
    # first claim's two calls ($0.0098 spent) the next call cannot fit and is not sent
    score(s, guard, "c1")
    with pytest.raises(GuardStop, match="cost_cap"):
        score(s, guard, "c2")
    assert ep.n == 3 and guard.spent <= 0.03
    assert json.loads((guard.out / GUARD_STATE).read_text())["halted"]["reason"] == "cost_cap"


def test_cap_is_cumulative_across_runs_and_processes(make, table, tmp_path):
    s, guard, ep, _ = make()
    score(s, guard, "c1", run=1)
    spent = guard.spent
    again = CostGuard(tmp_path / "out", table, run_id="r1", method="ragas-llm-judge", model=MUSE,
                      max_cost_usd=8.0, max_output_tokens=4096)
    assert again.spent == pytest.approx(spent) and again.n_with_usage == 2


def test_halt_is_latched_on_disk_until_cleared_with_a_note(make, table, tmp_path):
    s, guard, ep, _ = make(script=[400])
    with pytest.raises(GuardStop):
        score(s, guard)
    again = CostGuard(tmp_path / "out", table, run_id="r1", method="ragas-llm-judge", model=MUSE,
                      max_cost_usd=8.0, max_output_tokens=4096)
    assert again.halted["reason"] == "http_400"
    with pytest.raises(ValueError):
        again.clear_halt("  ")
    again.clear_halt("Emma reviewed the 400 on 2026-12-02")
    assert again.halted is None
    assert [x["event"] for x in log(again, BUDGET_LEDGER) if x.get("event") != "attempt"] == ["halt", "halt_cleared"]


def test_price_table_must_match_the_model(table, tmp_path):
    with pytest.raises(ValueError):
        CostGuard(tmp_path, table, run_id="r", method="m", model="accounts/fireworks/models/inkling-2-small",
                  max_cost_usd=8.0, max_output_tokens=4096)


def test_conservative_estimate_never_under_counts_input_tokens(table, tmp_path):
    g = CostGuard(tmp_path, table, run_id="r", method="m", model=MUSE, max_cost_usd=8.0, max_output_tokens=4096)
    msgs = [{"role": "user", "content": "今天 是 2026 年。" * 50}]
    est_in, max_out, usd = g.conservative_usd({"messages": msgs, "max_tokens": 4096})
    assert est_in >= len("今天 是 2026 年。" * 50)              # >= characters, = UTF-8 bytes
    assert usd == pytest.approx((est_in * U + 4096 * O) / 1e6)


def test_validator_rejects_broken_records(make, table):
    s, guard, _, _ = make(script=[412])
    score(s, guard)
    recs = log(guard)
    assert validate_token_log(recs, table) == []
    bad = [dict(r) for r in recs]
    bad[0]["superseded"] = False                             # I8
    bad[1]["cost_usd"] = bad[1]["cost_usd"] + 1e-6           # I6
    rules = {rule for _, rule in validate_token_log(bad, table)}
    assert {"I6", "I8"} <= rules


# ── runner ──────────────────────────────────────────────────────────────────

def _runner(tmp_path, monkeypatch, table_path, script, extra=()):
    import tools.run_baselines as rb
    from openai import AsyncOpenAI
    ep = FakeEndpoint(script)

    def make_scorer(name, args, pin, pout, guard=None):
        async def no_sleep(_):
            pass
        if guard is not None:
            guard._sleep = no_sleep
        client = AsyncOpenAI(api_key="test", base_url="https://fake.fireworks/inference/v1",
                             http_client=httpx.AsyncClient(transport=httpx.MockTransport(ep.handler)))
        return RagasScorer(client=client, provider="fireworks", model=MUSE, price_in_per_mtok=pin,
                           price_out_per_mtok=pout, guard=guard)

    monkeypatch.setattr(rb, "make_scorer", make_scorer)
    monkeypatch.setattr(rb, "load_env", lambda: None)
    root = Path(__file__).resolve().parent.parent
    argv = ["run_baselines", "--bundles", str(root / "examples"),
            "--gold", str(root / "examples" / "answer_bundle_gold.json"), "--dataset-version", "t",
            "--out", str(tmp_path / "run"), "--scorers", "ragas", "--runs", "1",
            "--provider", "fireworks", "--model", MUSE, "--price-table", str(table_path), *extra]
    monkeypatch.setattr(sys, "argv", argv)
    return rb, ep


def test_runner_with_guard_writes_token_log_and_ledger(tmp_path, monkeypatch, table):
    rb, ep = _runner(tmp_path, monkeypatch, table.path, [], ["--max-cost-usd", "8"])
    rb.main()
    out = tmp_path / "run"
    recs = [json.loads(l) for l in (out / TOKEN_LOG).read_text().splitlines()]
    assert recs and validate_token_log(recs, table) == []
    summ = json.loads((out / "summary.json").read_text())
    g = summ["cost_guard"]
    assert g["halted"] is None and g["cost_basis_counts"]["exact_cached_split"] == len(recs)
    rows = [json.loads(l) for l in (out / "scores.jsonl").read_text().splitlines()]
    ok = [r for r in rows if r["status"] == "ok"]
    assert ok and all("budget_charge_usd" in r and r["cost_basis_counts"] for r in ok)
    man = json.loads((out / "manifest.json").read_text())
    assert man["cost_guard"]["price_table_sha256"] == table.sha256
    assert man["scorers"]["ragas"]["condition"]["cost_cap_usd"] == 8.0


def test_runner_stops_on_halt_and_refuses_to_resume_until_cleared(tmp_path, monkeypatch, table):
    rb, ep = _runner(tmp_path, monkeypatch, table.path, [400], ["--max-cost-usd", "8"])
    rb.main()
    assert ep.n == 1
    summ = json.loads((tmp_path / "run" / "summary.json").read_text())
    assert "http_400" in summ["stopped"] and summ["cost_guard"]["halted"]["reason"] == "http_400"
    with pytest.raises(SystemExit, match="HALTED"):
        rb.main()                                             # rerun: refused, nothing sent
    assert ep.n == 1
    rb2, ep2 = _runner(tmp_path, monkeypatch, table.path, [],
                       ["--max-cost-usd", "8", "--clear-halt", "Emma reviewed (test)"])
    rb2.main()
    assert ep2.n > 0


def test_runner_claim_failure_continues_with_next_claim(tmp_path, monkeypatch, table):
    rb, ep = _runner(tmp_path, monkeypatch, table.path, [412, 412, 412], ["--max-cost-usd", "8"])
    rb.main()
    rows = [json.loads(l) for l in (tmp_path / "run" / "scores.jsonl").read_text().splitlines()]
    assert rows[0]["status"] == "error" and rows[0]["error"].startswith("ClaimFailed")
    assert rows[0]["budget_charge_usd"] > 0 and rows[0]["cost_usd"] == 0.0   # charged, not observed
    assert any(r["status"] == "ok" for r in rows[1:])


def test_runner_guard_needs_explicit_cap_and_refuses_a_changed_cap(tmp_path, monkeypatch, table):
    rb, _ = _runner(tmp_path, monkeypatch, table.path, [])
    with pytest.raises(SystemExit, match="max-cost-usd"):
        rb.main()
    rb, _ = _runner(tmp_path, monkeypatch, table.path, [], ["--max-cost-usd", "8"])
    rb.main()
    rb, _ = _runner(tmp_path, monkeypatch, table.path, [], ["--max-cost-usd", "9"])
    with pytest.raises(SystemExit, match="Refusing to resume"):
        rb.main()


# ── legacy compatibility ─────────────────────────────────────────────────────

def test_legacy_condition_is_unchanged_without_the_guard():
    """Run folders made before this change still resume: no guard keys in the condition."""
    from types import SimpleNamespace as NS
    from tools.run_baselines import scorer_stub_config
    args = NS(provider="fireworks", model=MUSE, seed=None, ragas_temperature=0.0, ragas_context="cited_span",
              sc_samples=3, threshold=0.5, price_table_sha256=None, max_cost_usd=2.0)
    assert set(scorer_stub_config("ragas", args)) == {"scorer", "provider", "model", "seed", "ragas_temperature",
                                                     "ragas_context", "sc_samples", "threshold"}


def test_legacy_scorer_without_guard_keeps_sdk_retries_and_old_cost(tmp_path):
    from openai import AsyncOpenAI
    ep = FakeEndpoint([{"usage": usage(cached=200)}] * 2)
    client = AsyncOpenAI(api_key="test", base_url="https://fake/v1",
                         http_client=httpx.AsyncClient(transport=httpx.MockTransport(ep.handler)))
    s = RagasScorer(client=client, provider="fireworks", model=MUSE, price_in_per_mtok=U, price_out_per_mtok=O)
    try:
        res = s.score(CLAIM, DOCS)
    finally:
        s.close()
    assert "cost_guard" not in s.config and s.last_guard is None
    assert res.cost_usd == pytest.approx(2 * (1000 * U + 800 * O) / 1e6)     # unchanged: all uncached
    assert not (tmp_path / TOKEN_LOG).exists()


def test_pilot_report_reads_rows_with_guard_fields(tmp_path):
    from tools.pilot_report import report
    base = {"method": "m", "run": 1, "latency_ms": 1, "prompt_tokens": 1, "completion_tokens": 1,
            "reasoning_tokens": 0, "budget_charge_usd": 0.02,
            "cost_basis_counts": {"exact_cached_split": 2, "upper_bound_all_uncached": 0, "no_usage": 0}}
    rows = [{**base, "claim_id": "c1", "y_true": 1, "score": 0.0, "status": "ok", "error": None, "cost_usd": 0.01},
            {**base, "claim_id": "c2", "y_true": 0, "score": 1.0, "status": "ok", "error": None, "cost_usd": 0.01}]
    d = tmp_path / "r"
    d.mkdir()
    (d / "scores.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "manifest.json").write_text(json.dumps({"run_id": "r", "dataset": {}, "scorers": {}, "code": {}}))
    r = report(d)
    assert r["per_run"][0]["n_scored"] == 2 and r["operations"]["cost_usd"] == pytest.approx(0.02)
