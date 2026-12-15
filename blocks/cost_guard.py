"""Attempt-level token logging, cost accounting and fail-safe stops for the Muse C1 judge runs.

Rules (Emma 2026-12-01, Muse C1 execution spec + the clarification of the same day):

Per HTTP attempt, cost basis
    HTTP 200, usage + cached split       exact_cached_split        exact cost
    HTTP 200, usage, no cached split     upper_bound_all_uncached  input priced as uncached; counts
                                                                    toward the 10 % missing-split limit
    HTTP 200, input or output usage      no_usage                  charged the conservative estimate;
      missing                                                       the run stops at once (manual check)
    HTTP != 200                          no_usage                  charged the conservative estimate

Conservative estimate of one attempt = estimated input tokens x uncached price + max_tokens x output
price. The estimated input tokens are the UTF-8 byte length of the JSON-serialised messages: a
byte-level BPE token covers at least one byte, so this never under-counts.

Stops
    * US$ cap (cumulative over every run in the output folder): before every attempt, if
      spent + conservative estimate of this attempt > cap, the attempt is not sent and the run stops.
    * missing-split rate = attempts with usage but no cached split / attempts with usage.
      Above 10 % no further API call is sent (HOLD). Attempts without usage are not in the denominator.
    * HTTP 200 without input or output usage: the run stops at once.
    * HTTP 400: not retried; the run stops so the request can be checked.
    * the same claim fails 3 times in a row (non-200 or no HTTP response): that claim stops retrying.
    * 10 failed attempts in a row in the run: the run stops.
    * HTTP 429: wait (Retry-After, else exponential backoff) and retry; every retry is an attempt and
      is charged against the cap.
    * a service tier other than "default" in the response: the run stops (the price table is Standard).

A run-level stop is latched: every later attempt in the process is refused before it is sent (the
retry layers above this one, e.g. instructor, cannot get a request out), and guard_state.json in the
output folder keeps the halt, so a rerun refuses to start until a person clears it.

Files in the output folder (two ledgers; see docs/MUSE_C1_RUNBOOK.md)
    token_log.jsonl      schema muse-c1-token-log-v1. Covers the HTTP attempts that got an HTTP
                         status, with their usage; no claim / prompt / response text. Observed usage
                         only: cost_usd is null when there is no usage (never an estimate).
                         Transport failures (timeout, connection reset: no HTTP status) are NOT in it.
    budget_ledger.jsonl  covers EVERY attempt that was sent, including transport failures with no
                         HTTP status: the amount charged against the cap and why. Also records halts
                         and halt clearances.
                         The cumulative budget and every stop decision are based on this file, never
                         on token_log.jsonl alone (which misses transport failures).
    guard_state.json     the halt latch.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCHEMA_VERSION = "muse-c1-token-log-v1"
TOKEN_LOG = "token_log.jsonl"
BUDGET_LEDGER = "budget_ledger.jsonl"
GUARD_STATE = "guard_state.json"
COST_BASES = ("exact_cached_split", "upper_bound_all_uncached", "no_usage")
# halt_above_rate: Muse C1 rule (stop when > missing_split_max of attempts lack the cached split).
# charge_uncached: R4-P01 Groq rule; a missing split is charged with every input token at the uncached
# price (an upper bound), counted and reported, and does not stop the run.
MISSING_SPLIT_MODES = ("halt_above_rate", "charge_uncached")


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def usage_problem(u: dict, max_output_tokens: int | None) -> str | None:
    """Why a HTTP-200 usage block cannot be trusted, or None. Fail-closed check (R4-P01)."""
    p, c = u.get("prompt_tokens"), u.get("completion_tokens")
    if not (_is_int(p) and _is_int(c)):
        return None  # absent usage is handled by the http200_no_usage rule
    if p <= 0 or c < 0:
        return f"prompt_tokens={p} completion_tokens={c}"
    if max_output_tokens and c > max_output_tokens:
        return f"completion_tokens={c} > max_tokens={max_output_tokens}"
    raw = u.get("cached_raw")
    if raw is not None and not (_is_int(raw) and 0 <= raw <= p):
        return f"cached_tokens={raw!r} (prompt_tokens={p})"
    r = u.get("reasoning_tokens")
    if r is not None and not (_is_int(r) and 0 <= r <= c):
        return f"reasoning_tokens={r!r} (completion_tokens={c})"
    return None


class GuardStop(Exception):
    """Run-level stop. Latched: no further attempt is sent by this process or a rerun."""


class ClaimFailed(Exception):
    """The current claim reached its consecutive-failure cap; the run goes on to the next claim."""


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _get(obj: Any, key: str) -> Any:
    if obj is None:
        return None
    if isinstance(obj, dict):
        return obj.get(key)
    return getattr(obj, key, None)


class PriceTable:
    """The frozen cost_pricing_table.json (Standard rates). Its SHA-256 goes into every record."""

    def __init__(self, path: str | Path) -> None:
        raw = Path(path).read_bytes()
        self.path = str(path)
        self.sha256 = hashlib.sha256(raw).hexdigest()
        table = json.loads(raw)
        std = table["rates"]["standard"]
        self.model_id = table["model_id"]
        self.uncached_input = float(std["uncached_input"])
        self.cached_input = float(std["cached_input"])
        self.output = float(std["output"])
        self.version = table.get("artifact_version")
        # R4-P01 (Emma 2026-12-12): provider-specific rules live in the frozen table, so the table's SHA-256
        # binds them. Without "guard_rules" the Muse C1 (Fireworks) behaviour is unchanged.
        rules = table.get("guard_rules") or {}
        tiers = rules.get("accepted_service_tiers", [None, "default"])
        if not isinstance(tiers, list) or not tiers or not all(t is None or isinstance(t, str) for t in tiers):
            raise ValueError("guard_rules.accepted_service_tiers must be a non-empty list of strings / null")
        self.accepted_service_tiers = tuple(tiers)
        self.missing_cached_split = rules.get("missing_cached_split", "halt_above_rate")
        if self.missing_cached_split not in MISSING_SPLIT_MODES:
            raise ValueError(f"guard_rules.missing_cached_split must be one of {MISSING_SPLIT_MODES}")

    def cost(self, uncached: int, cached: int, completion: int) -> float:
        return (uncached * self.uncached_input + cached * self.cached_input + completion * self.output) / 1e6


def read_usage(resp: Any) -> dict:
    """Usage fields of one chat completion response (object or dict); None where not reported."""
    usage = _get(resp, "usage")
    p_det = _get(usage, "prompt_tokens_details")
    c_det = _get(usage, "completion_tokens_details")
    cached = _get(p_det, "cached_tokens")
    choice = (_get(resp, "choices") or [None])[0]
    return {"prompt_tokens": _get(usage, "prompt_tokens"),
            "completion_tokens": _get(usage, "completion_tokens"),
            "cached_prompt_tokens": cached if isinstance(cached, int) and not isinstance(cached, bool) else None,
            "cached_raw": cached,
            "reasoning_tokens": _get(c_det, "reasoning_tokens"),
            "model_returned": _get(resp, "model"),
            "service_tier": _get(resp, "service_tier"),
            "finish_reason": _get(choice, "finish_reason")}


class CostGuard:
    """One per output folder. The scorer calls `guarded_call`; the runner calls `begin_claim`."""

    def __init__(self, out_dir: str | Path, price_table: PriceTable, *, run_id: str, method: str,
                 model: str, max_cost_usd: float, max_output_tokens: int | None,
                 claim_fail_cap: int = 3, run_fail_cap: int = 10, missing_split_max: float = 0.10,
                 backoff_s: float = 1.0, max_backoff_s: float = 60.0,
                 sleep: Callable[[float], Any] | None = None) -> None:
        if model != price_table.model_id:
            raise ValueError(f"price table is for {price_table.model_id}, not {model}")
        self.out = Path(out_dir)
        self.out.mkdir(parents=True, exist_ok=True)
        self.prices = price_table
        self.run_id, self.method, self.model = run_id, method, model
        self.max_cost_usd = float(max_cost_usd)
        self.max_output_tokens = max_output_tokens
        self.claim_fail_cap, self.run_fail_cap = claim_fail_cap, run_fail_cap
        self.missing_split_max = missing_split_max
        self.backoff_s, self.max_backoff_s = backoff_s, max_backoff_s
        self._sleep = sleep or asyncio.sleep
        self.halted: dict | None = None
        state = self.out / GUARD_STATE
        if state.exists():
            self.halted = json.loads(state.read_text(encoding="utf-8")).get("halted")
        # cumulative state over every earlier process writing to this folder
        self.spent = 0.0
        self.n_with_usage = self.n_missing_split = 0
        for r in self._read(BUDGET_LEDGER):
            self.spent += r.get("charge_usd") or 0.0
        for r in self._read(TOKEN_LOG):
            if r.get("cost_basis") in ("exact_cached_split", "upper_bound_all_uncached"):
                self.n_with_usage += 1
                self.n_missing_split += r["cost_basis"] == "upper_bound_all_uncached"
        self.run_consecutive_failures = 0
        self.ctx: dict | None = None

    # -- files ------------------------------------------------------------------
    def _read(self, name: str) -> list[dict]:
        p = self.out / name
        if not p.exists():
            return []
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    def _append(self, name: str, rec: dict) -> None:
        with (self.out / name).open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()

    # -- halt latch -------------------------------------------------------------
    def check_not_halted(self) -> None:
        if self.halted:
            raise GuardStop(f"halted: {self.halted['reason']} ({self.halted['detail']})")

    def halt(self, reason: str, detail: str) -> GuardStop:
        if not self.halted:
            self.halted = {"reason": reason, "detail": detail, "at_utc": _utc(),
                           "spent_usd": self.spent, "cap_usd": self.max_cost_usd}
            (self.out / GUARD_STATE).write_text(json.dumps({"halted": self.halted}, indent=2), encoding="utf-8")
            self._append(BUDGET_LEDGER, {"event": "halt", **self.halted})
        return GuardStop(f"halted: {reason} ({detail})")

    def clear_halt(self, note: str) -> None:
        """A person reviewed the halt (Emma) and allows a rerun. Recorded; the cap is unchanged."""
        if not note.strip():
            raise ValueError("clearing a halt needs a note saying who reviewed it and why")
        self._append(BUDGET_LEDGER, {"event": "halt_cleared", "at_utc": _utc(), "note": note,
                                     "previous": self.halted})
        self.halted = None
        (self.out / GUARD_STATE).write_text(json.dumps({"halted": None}, indent=2), encoding="utf-8")

    # -- per claim ----------------------------------------------------------------
    def begin_claim(self, run: int, bundle: str, claim_id: str) -> None:
        self.ctx = {"run": run, "bundle": bundle, "claim_id": claim_id, "next_call": 0,
                    "consecutive_failures": 0, "failed": False,
                    "charged_usd": 0.0, "observed_usd": 0.0, "cost_basis_counts": {b: 0 for b in COST_BASES}}

    # -- estimates ----------------------------------------------------------------
    def estimate_input_tokens(self, request_kwargs: dict) -> int:
        """Upper bound: UTF-8 bytes of the JSON-serialised messages (>= tokens for byte-level BPE)."""
        msgs = request_kwargs.get("messages") or []
        return len(json.dumps(msgs, ensure_ascii=False).encode("utf-8"))

    def conservative_usd(self, request_kwargs: dict) -> tuple[int, int, float]:
        max_out = request_kwargs.get("max_tokens") or self.max_output_tokens
        if not max_out:
            raise self.halt("no_max_tokens", "request without max_tokens: the cost of an attempt has no upper bound")
        est_in = self.estimate_input_tokens(request_kwargs)
        return est_in, int(max_out), self.prices.cost(est_in, 0, int(max_out))

    @property
    def missing_split_rate(self) -> float | None:
        return self.n_missing_split / self.n_with_usage if self.n_with_usage else None

    # -- the guarded LLM call -------------------------------------------------------
    async def guarded_call(self, send: Callable[[], Any], request_kwargs: dict) -> Any:
        """Send one LLM call with retries handled here, one record per attempt.

        `send()` performs ONE HTTP attempt (no SDK retries) and returns (http_status, response,
        headers) or raises; an openai.APIStatusError carries the status of a non-200 attempt.
        """
        if self.ctx is None:
            raise RuntimeError("begin_claim() was not called")
        ctx = self.ctx
        call_index = None
        attempt = 0          # attempts with an HTTP status (token log numbering, I8)
        attempt_sent = 0     # every attempt sent (budget ledger numbering)
        pending: dict | None = None  # last token-log record of this call, written once superseded is known

        def flush(superseded: bool) -> None:
            nonlocal pending
            if pending is not None:
                pending["superseded"] = superseded
                self._append(TOKEN_LOG, pending)
                pending = None

        try:
            while True:
                # ---- before the attempt: latches and the budget, nothing is sent if refused
                self.check_not_halted()
                if ctx["failed"]:
                    raise ClaimFailed(f"{ctx['claim_id']}: {self.claim_fail_cap} consecutive failed attempts")
                est_in, max_out, est_usd = self.conservative_usd(request_kwargs)
                if self.spent + est_usd > self.max_cost_usd:
                    raise self.halt("cost_cap", f"spent ${self.spent:.6f} + next attempt up to ${est_usd:.6f} "
                                                f"> cap ${self.max_cost_usd}")
                if call_index is None:
                    call_index = ctx["next_call"]
                    ctx["next_call"] += 1
                attempt_sent += 1
                started = _utc()
                t0 = time.perf_counter()
                status, resp, headers, err = None, None, {}, None
                try:
                    status, resp, headers = await send()
                except Exception as e:  # noqa: BLE001 — classified below, always recorded
                    status = getattr(e, "status_code", None)
                    r = getattr(e, "response", None)
                    headers = dict(getattr(r, "headers", {}) or {})
                    err = e
                latency_ms = round((time.perf_counter() - t0) * 1000, 1)

                u = read_usage(resp) if resp is not None and status == 200 else {}
                has_usage = _is_int(u.get("prompt_tokens")) and _is_int(u.get("completion_tokens"))
                bad_usage = usage_problem(u, max_out) if status == 200 and has_usage else None
                if bad_usage:
                    has_usage = False  # recorded and charged as no_usage (conservative estimate)
                if status == 200 and has_usage:
                    cached = u["cached_prompt_tokens"]
                    basis = "exact_cached_split" if cached is not None else "upper_bound_all_uncached"
                    uncached = u["prompt_tokens"] - (cached or 0)
                    cost = self.prices.cost(uncached, cached or 0, u["completion_tokens"])
                    charge, charge_basis = cost, basis
                else:
                    basis, cached, uncached, cost = "no_usage", None, None, None
                    charge, charge_basis = est_usd, "conservative_estimate"

                # ---- record: budget ledger now, token log once `superseded` is known
                self.spent += charge
                ctx["charged_usd"] += charge
                ctx["observed_usd"] += cost or 0.0
                ctx["cost_basis_counts"][basis] += 1
                self._append(BUDGET_LEDGER, {
                    "event": "attempt", "run_id": self.run_id, "run": ctx["run"], "bundle": ctx["bundle"],
                    "claim_id": ctx["claim_id"], "call_index": call_index, "attempt_sent": attempt_sent,
                    "http_status": status, "error_type": type(err).__name__ if err else None,
                    "cost_basis": basis, "charge_usd": charge, "charge_basis": charge_basis,
                    "est_input_tokens": est_in, "max_output_tokens": max_out,
                    "service_tier_returned": u.get("service_tier"),
                    "spent_usd_after": self.spent, "cap_usd": self.max_cost_usd,
                    "price_table_sha256": self.prices.sha256, "t_utc": started})
                if status is not None:
                    flush(True)  # an earlier HTTP attempt of this call was replaced by this one
                    attempt += 1
                    tier = u.get("service_tier")
                    pending = {
                        "schema_version": SCHEMA_VERSION, "run_id": self.run_id, "run": ctx["run"],
                        "method": self.method, "bundle": ctx["bundle"], "claim_id": ctx["claim_id"],
                        "call_index": call_index, "attempt": attempt, "superseded": None,
                        "request_started_utc": started, "model_requested": self.model,
                        "model_returned": u.get("model_returned"),
                        "service_tier": "default" if tier is None else tier,
                        "http_status": status, "finish_reason": u.get("finish_reason"),
                        "prompt_tokens": u.get("prompt_tokens") if has_usage else None,
                        "cached_prompt_tokens": cached,
                        "cached_tokens_reported": cached is not None,
                        "uncached_prompt_tokens": uncached,
                        "completion_tokens": u.get("completion_tokens") if has_usage else None,
                        "reasoning_tokens": u.get("reasoning_tokens") if has_usage else None,
                        "latency_ms": latency_ms, "price_table_sha256": self.prices.sha256,
                        "cost_usd": cost, "cost_basis": basis}

                # ---- decide
                if status == 200:
                    if bad_usage:
                        raise self.halt("usage_invalid", f"{ctx['claim_id']} call {call_index}: {bad_usage}")
                    if not has_usage:
                        raise self.halt("http200_no_usage", f"{ctx['claim_id']} call {call_index}: HTTP 200 "
                                                            "without input or output usage")
                    self.run_consecutive_failures = 0
                    ctx["consecutive_failures"] = 0
                    self.n_with_usage += 1
                    self.n_missing_split += basis == "upper_bound_all_uncached"
                    if tier not in self.prices.accepted_service_tiers:
                        self.halt("service_tier", f"response service_tier={tier!r}; the price table accepts "
                                                  f"{list(self.prices.accepted_service_tiers)}")
                    elif self.prices.missing_cached_split == "halt_above_rate" \
                            and self.missing_split_rate > self.missing_split_max:
                        # stop FURTHER calls; this response is already paid for and is used
                        self.halt("missing_split_rate", f"{self.n_missing_split}/{self.n_with_usage} attempts "
                                                        f"with usage lack the cached split (> {self.missing_split_max:.0%})")
                    return resp

                # failed attempt (non-200, or no HTTP response at all)
                if status == 400:
                    raise self.halt("http_400", f"{ctx['claim_id']} call {call_index}: HTTP 400, request "
                                                f"or parameter problem; not retried ({str(err)[:200]})")
                self.run_consecutive_failures += 1
                ctx["consecutive_failures"] += 1
                if self.run_consecutive_failures >= self.run_fail_cap:
                    raise self.halt("run_failure_cap", f"{self.run_consecutive_failures} failed attempts in a row "
                                                       f"(last: HTTP {status}, {type(err).__name__})")
                if ctx["consecutive_failures"] >= self.claim_fail_cap:
                    ctx["failed"] = True
                    raise ClaimFailed(f"{ctx['claim_id']}: {self.claim_fail_cap} consecutive failed attempts "
                                      f"(last: HTTP {status}, {type(err).__name__}: {str(err)[:200]})")
                await self._sleep(self._backoff(status, headers, ctx["consecutive_failures"]))
        finally:
            flush(False)

    def _backoff(self, status: int | None, headers: dict, n: int) -> float:
        if status == 429:
            ra = {k.lower(): v for k, v in headers.items()}.get("retry-after")
            try:
                return min(self.max_backoff_s, max(0.0, float(ra)))
            except (TypeError, ValueError):
                pass
        return min(self.max_backoff_s, self.backoff_s * 2 ** (n - 1) * (1 + 0.1 * random.random()))

    # -- summary -------------------------------------------------------------------
    def summary(self) -> dict:
        recs = self._read(TOKEN_LOG)
        return {"price_table_sha256": self.prices.sha256, "price_table_version": self.prices.version,
                "cap_usd": self.max_cost_usd, "charged_usd": self.spent,
                "token_log_attempts": len(recs),
                "cost_basis_counts": {b: sum(r["cost_basis"] == b for r in recs) for b in COST_BASES},
                "observed_cost_usd_exact": sum(r["cost_usd"] for r in recs if r["cost_basis"] == "exact_cached_split"),
                "observed_cost_usd_upper_bound": sum(r["cost_usd"] for r in recs
                                                     if r["cost_basis"] == "upper_bound_all_uncached"),
                "missing_split_rate": self.missing_split_rate, "missing_split_max": self.missing_split_max,
                "missing_cached_split": self.prices.missing_cached_split,
                "accepted_service_tiers": list(self.prices.accepted_service_tiers),
                "halted": self.halted}


# ── token-log check (schema muse-c1-token-log-v1, invariants I1-I8) ────────────────

REQUIRED = ("schema_version", "run_id", "run", "method", "bundle", "claim_id", "call_index", "attempt",
            "superseded", "request_started_utc", "model_requested", "model_returned", "service_tier",
            "http_status", "finish_reason", "prompt_tokens", "cached_prompt_tokens", "cached_tokens_reported",
            "uncached_prompt_tokens", "completion_tokens", "reasoning_tokens", "latency_ms",
            "price_table_sha256", "cost_usd", "cost_basis")


def validate_token_log(recs: list[dict], prices: PriceTable) -> list[tuple[int, str]]:
    """(record index, rule) for every violation of the required fields and invariants I1-I8."""
    errs: list[tuple[int, str]] = []
    for i, r in enumerate(recs):
        if set(r) != set(REQUIRED):
            errs.append((i, "fields"))
            continue
        if r["schema_version"] != SCHEMA_VERSION \
                or r["service_tier"] not in {"default" if t is None else t for t in prices.accepted_service_tiers} \
                or r["cost_basis"] not in COST_BASES or not isinstance(r["http_status"], int):
            errs.append((i, "schema"))
        usage_absent = all(r[k] is None for k in ("prompt_tokens", "completion_tokens", "cached_prompt_tokens",
                                                  "uncached_prompt_tokens", "cost_usd"))
        b = r["cost_basis"]
        if (b == "no_usage") != usage_absent:
            errs.append((i, "I1"))
        if b == "exact_cached_split" and not (r["cached_tokens_reported"] is True
                                             and isinstance(r["cached_prompt_tokens"], int)):
            errs.append((i, "I2"))
        if b == "upper_bound_all_uncached" and not (not usage_absent and r["cached_tokens_reported"] is False
                                                   and r["cached_prompt_tokens"] is None
                                                   and r["uncached_prompt_tokens"] == r["prompt_tokens"]):
            errs.append((i, "I3"))
        if b != "no_usage" and not usage_absent:
            p, c, uc = r["prompt_tokens"], r["cached_prompt_tokens"] or 0, r["uncached_prompt_tokens"]
            if not (0 <= c <= p and uc == p - c):
                errs.append((i, "I4"))
            if r["reasoning_tokens"] is not None and r["reasoning_tokens"] > r["completion_tokens"]:
                errs.append((i, "I5"))
            if abs(prices.cost(uc, c, r["completion_tokens"]) - r["cost_usd"]) > 1e-9:
                errs.append((i, "I6"))
        if r["price_table_sha256"] != prices.sha256:
            errs.append((i, "I7"))
    groups: dict[tuple, list] = {}
    for i, r in enumerate(recs):
        groups.setdefault((r.get("run_id"), r.get("run"), r.get("bundle"), r.get("claim_id"),
                           r.get("call_index")), []).append((i, r))
    for g in groups.values():
        g.sort(key=lambda x: x[1].get("attempt", 0))
        if [r.get("attempt") for _, r in g] != list(range(1, len(g) + 1)) \
                or any(r.get("superseded") is not True for _, r in g[:-1]) or g[-1][1].get("superseded") is not False:
            errs += [(i, "I8") for i, _ in g]
    return errs
