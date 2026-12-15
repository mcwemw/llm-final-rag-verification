"""Cost guard, R4-P01 Groq rules (Emma 2026-12-12): on_demand is the standard tier, a missing cached
split is charged at the uncached price, unknown tiers and malformed usage fail closed.

Offline only: a local fake of the chat-completions endpoint (httpx.MockTransport), no API key, no cost.
"""
import json
import sys
from pathlib import Path

import httpx
import pytest

from blocks.baselines import RagasScorer
from blocks.cost_guard import GUARD_STATE, TOKEN_LOG, BUDGET_LEDGER, CostGuard, GuardStop, PriceTable, \
    validate_token_log
from blocks.test_cost_guard import CLAIM, DOCS, MUSE, FakeEndpoint, usage

GPT = "openai/gpt-oss-20b"
U, C, O = 0.17, 0.09, 0.36
GROQ_RULES = {"accepted_service_tiers": ["on_demand"], "missing_cached_split": "charge_uncached"}


def write_table(path, model=GPT, rates=(U, C, O), rules=GROQ_RULES):
    t = {"artifact_version": "test-groq", "model_id": model,
         "rates": {"standard": {"uncached_input": rates[0], "cached_input": rates[1], "output": rates[2]}}}
    if rules is not None:
        t["guard_rules"] = rules
    path.write_text(json.dumps(t))
    return path


@pytest.fixture
def gtable(tmp_path):
    return PriceTable(write_table(tmp_path / "groq_table.json"))


@pytest.fixture
def gmake(tmp_path, gtable):
    made = []

    def _make(script=(), cap=8.0, table=None):
        from openai import AsyncOpenAI
        ep = FakeEndpoint(script)
        client = AsyncOpenAI(api_key="test", base_url="https://fake.groq/openai/v1", max_retries=6,
                             http_client=httpx.AsyncClient(transport=httpx.MockTransport(ep.handler)))

        async def sleep(_):
            pass

        guard = CostGuard(tmp_path / "out", table or gtable, run_id="r1", method="ragas-llm-judge", model=GPT,
                          max_cost_usd=cap, max_output_tokens=4096, sleep=sleep)
        s = RagasScorer(client=client, provider="groq", model=GPT, price_in_per_mtok=U, price_out_per_mtok=O,
                        guard=guard)
        s.set_question("What is the capital of France?")
        made.append(s)
        return s, guard, ep

    yield _make
    for s in made:
        s.close()


def score(s, guard, claim_id="c1", run=1):
    guard.begin_claim(run, "b1", claim_id)
    return s.score(CLAIM, DOCS)


def log(guard, name=TOKEN_LOG):
    p = guard.out / name
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


OD = {"usage": usage(), "tier": "on_demand"}


# ── the frozen table carries the rules ──────────────────────────────────────────

def test_table_rules_are_read_and_bound_by_the_table_sha(gtable, tmp_path):
    assert gtable.accepted_service_tiers == ("on_demand",)
    assert gtable.missing_cached_split == "charge_uncached"
    assert (gtable.uncached_input, gtable.cached_input, gtable.output) == (U, C, O)
    other = PriceTable(write_table(tmp_path / "t2.json", rules={**GROQ_RULES, "accepted_service_tiers": ["flex"]}))
    assert other.sha256 != gtable.sha256


def test_table_without_rules_keeps_the_muse_c1_rules(tmp_path):
    t = PriceTable(write_table(tmp_path / "fw.json", model=MUSE, rates=(1.25, 0.15, 4.25), rules=None))
    assert t.accepted_service_tiers == (None, "default") and t.missing_cached_split == "halt_above_rate"


@pytest.mark.parametrize("rules", [{"accepted_service_tiers": []}, {"accepted_service_tiers": "on_demand"},
                                   {"accepted_service_tiers": [1]}, {"missing_cached_split": "ignore"}])
def test_bad_rules_in_the_table_are_refused(tmp_path, rules):
    with pytest.raises(ValueError):
        PriceTable(write_table(tmp_path / "bad.json", rules=rules))


# ── tier ──────────────────────────────────────────────────────────────────────

def test_on_demand_is_the_standard_tier_and_is_priced_from_the_table(gmake, gtable):
    s, guard, ep = gmake(script=[OD, OD])
    score(s, guard)
    recs = log(guard)
    assert guard.halted is None and ep.n == 2
    assert all(r["service_tier"] == "on_demand" and r["cost_basis"] == "exact_cached_split" for r in recs)
    want = (800 * U + 200 * C + 800 * O) / 1e6
    assert all(r["cost_usd"] == pytest.approx(want, abs=1e-12) for r in recs)
    assert all(r["price_table_sha256"] == gtable.sha256 for r in recs)
    assert validate_token_log(recs, gtable) == []


@pytest.mark.parametrize("tier", ["flex", "performance", "auto", "default", "priority", None])
def test_any_other_or_missing_tier_fails_closed(gmake, tier):
    s, guard, ep = gmake(script=[{"usage": usage(), "tier": tier}])
    with pytest.raises(GuardStop, match="service_tier"):
        score(s, guard)
    assert ep.n == 1 and guard.halted["reason"] == "service_tier"
    assert json.loads((guard.out / GUARD_STATE).read_text())["halted"]["reason"] == "service_tier"


def test_fireworks_table_still_refuses_on_demand(tmp_path, gmake):
    fw = PriceTable(write_table(tmp_path / "fw.json", rules=None))   # same model, no Groq rules
    s, guard, ep = gmake(script=[OD], table=fw)
    with pytest.raises(GuardStop, match="service_tier"):
        score(s, guard)


# ── missing cached split ─────────────────────────────────────────────────────────

def test_missing_split_is_charged_uncached_and_does_not_stop_the_run(gmake, gtable):
    miss = {"usage": usage(details=False), "tier": "on_demand"}
    s, guard, ep = gmake(script=[miss] * 20)
    for i in range(10):
        score(s, guard, f"c{i}")
    recs = log(guard)
    assert guard.halted is None and len(recs) == 20 and guard.missing_split_rate == 1.0
    assert all(r["cost_basis"] == "upper_bound_all_uncached" for r in recs)
    assert all(r["cost_usd"] == pytest.approx((1000 * U + 800 * O) / 1e6, abs=1e-12) for r in recs)
    assert guard.summary()["missing_cached_split"] == "charge_uncached"
    assert validate_token_log(recs, gtable) == []


# ── malformed usage fails closed ───────────────────────────────────────────────

@pytest.mark.parametrize("u", [
    usage(cached=1200),                        # cached > prompt
    usage(cached=-1),                          # negative cached
    usage(cached=None),                        # field present but null: treated as absent, see below
    usage(p=0),                                # empty prompt
    usage(c=-5, reasoning=0),                  # negative completion
    usage(c=5000, reasoning=0),                # completion above max_tokens 4096
    usage(reasoning=900),                      # reasoning > completion
    {**usage(), "prompt_tokens": True},        # SDK coerces True -> 1, then cached 200 > prompt 1
])
def test_malformed_usage_stops_the_run_and_is_charged_conservatively(gmake, gtable, u):
    # Note: the OpenAI SDK parses usage with pydantic before the guard sees it; a string "200" or a
    # bool in an integer field is coerced to an int there, so those shapes never reach the guard.
    s, guard, ep = gmake(script=[{"usage": u, "tier": "on_demand"}, OD])
    if u.get("prompt_tokens_details", {}).get("cached_tokens", 0) is None:
        score(s, guard)                        # null cached split = not reported -> uncached price, no stop
        assert guard.halted is None and log(guard)[0]["cost_basis"] == "upper_bound_all_uncached"
        return
    with pytest.raises(GuardStop, match="usage_invalid"):
        score(s, guard)
    assert ep.n == 1
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    assert led[0]["cost_basis"] == "no_usage" and led[0]["charge_basis"] == "conservative_estimate"
    assert led[0]["charge_usd"] == pytest.approx((led[0]["est_input_tokens"] * U + 4096 * O) / 1e6)
    assert validate_token_log(log(guard), gtable) == []


# ── cap ──────────────────────────────────────────────────────────────────────

def test_cap_is_never_exceeded_with_groq_rules_and_429_retries(gmake):
    s, guard, ep = gmake(script=[429, OD, 429, OD] + [OD] * 50, cap=0.006)
    with pytest.raises(GuardStop, match="cost_cap"):
        for i in range(50):
            score(s, guard, f"c{i}")
    assert guard.spent <= 0.006
    led = [x for x in log(guard, BUDGET_LEDGER) if x["event"] == "attempt"]
    assert sum(x["http_status"] == 429 for x in led) == 2 and all(x["charge_usd"] > 0 for x in led)


def test_cap_is_cumulative_across_processes_with_groq_rules(gmake, gtable, tmp_path):
    s, guard, ep = gmake(script=[OD, OD])
    score(s, guard)
    again = CostGuard(tmp_path / "out", gtable, run_id="r1", method="ragas-llm-judge", model=GPT,
                      max_cost_usd=8.0, max_output_tokens=4096)
    assert again.spent == pytest.approx(guard.spent) and again.spent > 0


# ── runner reads the price table ──────────────────────────────────────────────

def _runner(tmp_path, monkeypatch, table_path, script, extra=()):
    import tools.run_baselines as rb
    from openai import AsyncOpenAI
    ep = FakeEndpoint(script)
    seen = {}

    def make_scorer(name, args, pin, pout, guard=None):
        seen.update(price_in=pin, price_out=pout, guard=guard)
        if guard is not None:
            async def no_sleep(_):
                pass
            guard._sleep = no_sleep
        client = AsyncOpenAI(api_key="test", base_url="https://fake.groq/openai/v1",
                             http_client=httpx.AsyncClient(transport=httpx.MockTransport(ep.handler)))
        return RagasScorer(client=client, provider="groq", model=GPT, price_in_per_mtok=pin,
                           price_out_per_mtok=pout, guard=guard)

    monkeypatch.setattr(rb, "make_scorer", make_scorer)
    monkeypatch.setattr(rb, "load_env", lambda: None)
    root = Path(__file__).resolve().parent.parent
    argv = ["run_baselines", "--bundles", str(root / "examples"),
            "--gold", str(root / "examples" / "answer_bundle_gold.json"), "--dataset-version", "t",
            "--out", str(tmp_path / "run"), "--scorers", "ragas", "--runs", "3",
            "--provider", "groq", "--model", GPT, "--price-table", str(table_path), *extra]
    monkeypatch.setattr(sys, "argv", argv)
    return rb, ep, seen


def test_runner_uses_the_groq_price_table_for_three_runs(tmp_path, monkeypatch, gtable):
    rb, ep, seen = _runner(tmp_path, monkeypatch, gtable.path, [OD] * 200, ["--max-cost-usd", "0.5"])
    rb.main()
    out = tmp_path / "run"
    assert (seen["price_in"], seen["price_out"]) == (U, O) and seen["guard"].prices.sha256 == gtable.sha256
    man = json.loads((out / "manifest.json").read_text())
    assert man["cost_guard"]["price_table_sha256"] == gtable.sha256 and man["cost_guard"]["cap_usd"] == 0.5
    assert man["scorers"]["ragas"]["condition"]["cost_guard_price_table"] == gtable.sha256  # binds the rules
    recs = [json.loads(l) for l in (out / TOKEN_LOG).read_text().splitlines()]
    assert {r["run"] for r in recs} == {1, 2, 3} and validate_token_log(recs, gtable) == []
    summ = json.loads((out / "summary.json").read_text())
    g = summ["cost_guard"]
    assert g["halted"] is None and g["charged_usd"] <= 0.5
    assert g["accepted_service_tiers"] == ["on_demand"] and g["missing_cached_split"] == "charge_uncached"


def test_runner_refuses_price_flags_with_the_price_table(tmp_path, monkeypatch, gtable):
    rb, _, _ = _runner(tmp_path, monkeypatch, gtable.path, [],
                       ["--max-cost-usd", "0.5", "--price-in", "0.17", "--price-out", "0.36"])
    with pytest.raises(SystemExit, match="do not pass --price-in"):
        rb.main()


def test_runner_refuses_a_table_for_another_model(tmp_path, monkeypatch):
    p = write_table(tmp_path / "wrong.json", model=MUSE)
    rb, _, _ = _runner(tmp_path, monkeypatch, p, [], ["--max-cost-usd", "0.5"])
    with pytest.raises((SystemExit, ValueError)):
        rb.main()
