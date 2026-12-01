"""Run the Block 5 baselines over a folder of AnswerBundles; write per-claim scores + run metadata.

Usage (repo root, venv active):
    # pilot: 3 calib_v1 bundles, all baselines, 3 reruns, Fireworks, hard budget $0.20
    python -m tools.run_baselines --bundles ../runs/calib_v1_input/bundles \
        --gold ../runs/calib_v1_input/responses.jsonl --dataset-version calib_v1 \
        --provider fireworks --limit-bundles 3 --max-cost-usd 0.2 --out ../runs/pilot
    # then convert to score-export-v1 for the harness:
    python -m tools.export_scores --run-dir ../runs/pilot

Output (--out DIR):
    manifest.json  run id, git sha, packages, dataset (bundle ids + sha256), and the exact
                   config of every scorer. Resuming with a different config / dataset / code
                   is refused: one run directory = one experimental condition.
    scores.jsonl   one row per (scorer, rerun, claim): score, status, error, y_true, latency,
                   LLM tokens / calls / HTTP requests / retries, NLI pairs / ms, cost.
                   Appended as it goes; rerunning the same command resumes, and retries rows
                   whose status was "error". The last row for a key wins.
    summary.json   per scorer: F1/P/R at --threshold per rerun, AUROC, Det-var, coverage,
                   determinism_trusted, LLM usage, NLI usage, estimated vs actual cost.

Budget: --max-cost-usd is a hard cap on the ACTUAL cost recorded in this run directory (all
reruns and resumes, retries and failed calls included). The run stops cleanly when reached.

Gold: a claim is hallucinated (y_true=1) if [char_start, char_end) overlaps any human-labelled
RAGTruth span (labels deduplicated by (start, end)) — the same rule as calib_v1 `y_true`.

--claims <frozen set>/claims.jsonl (judge pilot, formal runs): use the frozen set's own claims and
gold (e.g. calib_v1.1, gold rules v1.1) instead of re-segmenting. Each claim is aligned to the
bundle's citations with blocks/aligner.align. The claims file is checked against the set's
manifest.json, and the set name, manifest sha256 and gold rules version go into the run manifest,
so results under different gold rules can never be mixed.

--price-table <frozen cost_pricing_table.json> (Muse C1, Emma 2026-12-01): turns on the cost guard
(blocks/cost_guard.py) for the RAGAS judge. Every HTTP attempt is logged to token_log.jsonl
(schema muse-c1-token-log-v1) and charged to budget_ledger.jsonl; --max-cost-usd (required) is a
cumulative cap over every run in --out, checked before each attempt; the fail-safe stops of the
guard apply (HTTP 200 without usage, HTTP 400, 3 failures per claim, 10 failures in a row, missing
cached split > 10 %). A halt is latched in guard_state.json: the runner refuses to resume until a
reviewer clears it with --clear-halt "<who reviewed, why>". No run starts the next one by itself.
The cap is cumulative only within ONE --out folder: all three Muse C1 runs must use the same --out
(docs/MUSE_C1_RUNBOOK.md). The budget and stops are based on budget_ledger.jsonl, not token_log.jsonl.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import warnings
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from blocks.aligner import align, align_bundle  # noqa: E402
from blocks.segmenter import Claim  # noqa: E402

SCORERS = ("presence", "ragas", "selfcheck")

# USD per 1M tokens (input, output), with where the number comes from.
PRICES = {
    ("groq", "openai/gpt-oss-20b"): (0.075, 0.30, "third-party listings, 2026-11 (unverified)"),
    ("fireworks", "accounts/fireworks/models/glm-5p3-flash"):
        (0.15, 0.50, "app.fireworks.ai/models, uncached, read 2026-11-27"),
    ("fireworks", "accounts/fireworks/models/muse-spark-open"):
        (1.25, 4.25, "app.fireworks.ai/models, uncached, read 2026-11-27"),
    ("fireworks", "accounts/fireworks/models/inkling-2-small"):
        (0.30, 1.00, "app.fireworks.ai/models, uncached, read 2026-11-27"),
    ("nim", "mistralai/mistral-large-4-1t-a52b"):
        (0.0, 0.0, "NVIDIA NIM hosted API, no charge observed; free-tier terms UNKNOWN (2026-11-27)"),
    ("nim", "nvidia/nemotron-3-ultra-550b-a55b"):
        (0.0, 0.0, "NVIDIA NIM hosted API, no charge observed; free-tier terms UNKNOWN (2026-11-27)"),
}
# Pre-run cost estimate inputs, measured in the 2026-11-27 model comparison (6 claims / 1 response):
#   RAGAS per claim, SelfCheckGPT sampling per response (3 samples).
EST_TOKENS = {
    ("ragas", "accounts/fireworks/models/glm-5p3-flash"): (1712, 1023),
    ("selfcheck", "accounts/fireworks/models/glm-5p3-flash"): (1512, 511),
    ("ragas", "openai/gpt-oss-20b"): (1877, 1043),
    ("selfcheck", "openai/gpt-oss-20b"): (1059, 307),
}
STOP_ERRORS = ("RateLimitError", "AuthenticationError", "PermissionDeniedError",
               "APIConnectionError", "NotFoundError", "InternalServerError", "GuardStop")


class BudgetExceeded(Exception):
    pass


def load_env() -> None:
    """Fill API keys from .env (repo root or its parent) without overriding the environment."""
    for env in (REPO / ".env", REPO.parent / ".env"):
        if env.is_file():
            for line in env.read_text(encoding="utf-8").splitlines():
                line = line.strip().removeprefix("export ")
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    if k.endswith("_API_KEY"):
                        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def load_gold(path: Path) -> dict[str, list[tuple[int, int]]]:
    """bundle stem -> deduplicated (start, end) hallucination spans."""
    gold: dict[str, list[tuple[int, int]]] = {}
    if path.suffix == ".jsonl":  # RAGTruth response records
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                gold[f"ragtruth-{r['id']}"] = sorted({(l["start"], l["end"]) for l in r["labels"]})
    else:  # {stem: {"labels": [...]}} as in examples/answer_bundle_gold.json
        for stem, g in json.loads(path.read_text(encoding="utf-8")).items():
            gold[stem] = sorted({(l["start"], l["end"]) for l in g["labels"]})
    return gold


def load_frozen_claims(path: Path) -> tuple[list[dict], dict]:
    """Non-excluded claims of a frozen set + its identity, checked against the set's manifest."""
    man_path = path.parent / "manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    got = hashlib.sha256(path.read_bytes()).hexdigest()
    if man["outputs"].get(path.name) != got:
        sys.exit(f"{path} does not match {man_path} (sha256 {got[:12]}): not the frozen set")
    claims = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    ident = {"name": man["name"], "manifest_sha256": hashlib.sha256(man_path.read_bytes()).hexdigest(),
             "claims_sha256": got, "gold_rules_version": man.get("gold_rules_version", "1.0"),
             "segmenter_rules_version": man.get("segmenter_rules_version")}
    return [c for c in claims if not c["excluded"]], ident


def git_info() -> dict:
    def run(*cmd):
        return subprocess.run(cmd, cwd=REPO, capture_output=True, text=True).stdout.strip()
    tracked_dirty = run("git", "status", "--porcelain", "--untracked-files=no")
    return {"git_sha": run("git", "rev-parse", "HEAD"), "git_dirty": bool(tracked_dirty)}


def packages() -> dict:
    out = {"python": platform.python_version()}
    for p in ("ragas", "openai", "instructor", "transformers", "torch", "httpx"):
        try:
            out[p] = metadata.version(p)
        except metadata.PackageNotFoundError:
            pass
    return out


def make_scorer(name: str, args, price_in, price_out, guard=None):
    from blocks import baselines as b
    if name == "presence":
        return b.PresenceOnlyScorer()
    common = dict(provider=args.provider, model=args.model, seed=args.seed,
                  price_in_per_mtok=price_in, price_out_per_mtok=price_out)
    if name == "ragas":
        return b.RagasScorer(temperature=args.ragas_temperature, context=args.ragas_context, guard=guard,
                             **common)
    if name == "selfcheck":
        return b.SelfCheckGPTScorer(n_samples=args.sc_samples, **common)
    raise ValueError(name)


def prf(y: list[int], pred: list[int]) -> dict:
    tp = sum(a and b for a, b in zip(y, pred))
    fp = sum((not a) and b for a, b in zip(y, pred))
    fn = sum(a and (not b) for a, b in zip(y, pred))
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"f1": f, "precision": p, "recall": r, "tp": tp, "fp": fp, "fn": fn}


def auroc(y: list[int], halluc_score: list[float]) -> float | None:
    """P(random hallucinated claim ranks above a random faithful one); ties count 1/2."""
    pos = [s for s, t in zip(halluc_score, y) if t]
    neg = [s for s, t in zip(halluc_score, y) if not t]
    if not pos or not neg:
        return None
    wins = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def scorer_stub_config(name: str, args) -> dict:
    """Config that identifies the experimental condition, known before building the scorer."""
    return {"scorer": name, "provider": args.provider if name != "presence" else None,
            "model": args.model if name != "presence" else None, "seed": args.seed,
            "ragas_temperature": args.ragas_temperature if name == "ragas" else None,
            "ragas_context": args.ragas_context if name == "ragas" else None,
            "sc_samples": args.sc_samples if name == "selfcheck" else None,
            "threshold": args.threshold,
            # only present when the guard is on, so legacy run folders still resume
            **({"cost_guard_price_table": args.price_table_sha256, "cost_cap_usd": args.max_cost_usd}
               if getattr(args, "price_table_sha256", None) and name == "ragas" else {})}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bundles", required=True, help="folder of AnswerBundle *.json files")
    ap.add_argument("--gold", default=None, help="responses.jsonl (RAGTruth) or *_gold.json")
    ap.add_argument("--claims", default=None,
                    help="claims.jsonl of a frozen set (uses its claims + gold; replaces --gold)")
    ap.add_argument("--dataset-version", required=True, help="e.g. calib_v1 | ragtruth-qa-test-strat100")
    ap.add_argument("--out", required=True, help="output folder (one folder = one experimental condition)")
    ap.add_argument("--scorers", default=",".join(SCORERS))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--limit-bundles", type=int, default=None, help="first N bundles (sorted by id)")
    ap.add_argument("--bundle-ids", default=None, help="file with one bundle id per line (overrides order)")
    ap.add_argument("--threshold", type=float, default=0.5)
    ap.add_argument("--provider", default="fireworks", choices=["fireworks", "groq", "nim"])
    ap.add_argument("--model", default=None, help="default: the provider's default model")
    ap.add_argument("--seed", type=int, default=None,
                    help="off by default: a fixed sampling seed would suppress the run-to-run "
                         "variance that Det-var is meant to measure")
    ap.add_argument("--ragas-temperature", type=float, default=0.0)
    ap.add_argument("--ragas-context", default="cited_span", choices=["cited_span", "all_docs"],
                    help="judge context: the aligned passage only, or every cited passage "
                         "(RAGTruth annotators judged against all passages)")
    ap.add_argument("--sc-samples", type=int, default=3)
    ap.add_argument("--price-in", type=float, default=None, help="USD per 1M input tokens")
    ap.add_argument("--price-out", type=float, default=None, help="USD per 1M output tokens")
    ap.add_argument("--max-cost-usd", type=float, default=None,
                    help="hard cap on actual cost in --out (default 2.0; required with --price-table)")
    ap.add_argument("--price-table", default=None,
                    help="frozen cost_pricing_table.json: turns on the cost guard (RAGAS judge only)")
    ap.add_argument("--clear-halt", default=None, metavar="NOTE",
                    help="clear a cost-guard halt after review; NOTE = who reviewed it and why")
    args = ap.parse_args()
    args.price_table_sha256 = None
    if args.price_table:
        from blocks.cost_guard import PriceTable
        if args.max_cost_usd is None:
            sys.exit("--price-table needs an explicit --max-cost-usd (the approved cumulative cap)")
        if args.scorers != "ragas":
            sys.exit("the cost guard covers the RAGAS judge only: use --scorers ragas")
        table = PriceTable(args.price_table)
        args.price_table_sha256 = table.sha256
    elif args.clear_halt:
        sys.exit("--clear-halt only applies with --price-table")
    if args.max_cost_usd is None:
        args.max_cost_usd = 2.0
    warnings.filterwarnings("ignore", category=DeprecationWarning)

    from blocks.baselines import PROVIDERS
    args.model = args.model or PROVIDERS[args.provider]["model"]
    price = PRICES.get((args.provider, args.model))
    price_in = args.price_in if args.price_in is not None else (price[0] if price else None)
    price_out = args.price_out if args.price_out is not None else (price[1] if price else None)
    price_source = "command line" if args.price_in is not None else (price[2] if price else None)
    if args.price_table:
        if args.price_in is not None or args.price_out is not None:
            sys.exit("--price-table sets the prices; do not pass --price-in / --price-out")
        price_in, price_out = table.uncached_input, table.output
        price_source = f"{args.price_table} (sha256 {table.sha256}, Standard, cached split applied per attempt)"
    scorer_names = args.scorers.split(",")
    if any(n != "presence" for n in scorer_names) and (price_in is None or price_out is None):
        sys.exit(f"No known price for {args.provider}/{args.model}: pass --price-in and --price-out.")

    load_env()
    if bool(args.gold) == bool(args.claims):
        sys.exit("pass exactly one of --gold or --claims")
    frozen = None
    if args.claims:
        fclaims, frozen = load_frozen_claims(Path(args.claims))
        by_stem: dict[str, list[dict]] = {}
        for c in fclaims:
            by_stem.setdefault(f"ragtruth-{c['response_id']}", []).append(c)
        gold = by_stem
    else:
        gold = load_gold(Path(args.gold))
    paths = {p.stem: p for p in Path(args.bundles).glob("*.json") if p.stem in gold}
    if args.bundle_ids:
        ids = [l.strip() for l in Path(args.bundle_ids).read_text().splitlines() if l.strip()]
        missing = [i for i in ids if i not in paths]
        if missing:
            sys.exit(f"bundle ids not found: {missing[:5]}")
    else:
        ids = sorted(paths)
    ids = ids[: args.limit_bundles]
    sha = hashlib.sha256()
    items = []  # (stem, bundle, aligned claim, y_true, claim_id)
    for stem in ids:
        raw = paths[stem].read_bytes()
        sha.update(stem.encode() + b"\0" + raw)
        bundle = json.loads(raw)
        if frozen:
            for fc in gold[stem]:
                assert bundle["answer"][fc["char_start"]:fc["char_end"]] == fc["claim_text"], fc["claim_id"]
                c = align(Claim(claim_text=fc["claim_text"], char_start=fc["char_start"],
                                char_end=fc["char_end"]), bundle["citations"])
                items.append((stem, bundle, c, fc["y_true"], fc["claim_id"]))
        else:
            for c in align_bundle(bundle):
                y = int(any(c.char_start < e and s < c.char_end for s, e in gold[stem]))
                items.append((stem, bundle, c, y, f"c{c.char_start}"))
    if frozen:
        sha.update(frozen["claims_sha256"].encode())
    if not items:
        sys.exit("no claims selected")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    condition = {
        "dataset": {"version": args.dataset_version, "sha256": sha.hexdigest(), "bundle_ids": ids,
                    "n_bundles": len(ids), "n_claims": len(items),
                    "n_hallucinated": sum(it[3] for it in items),
                    "segmenter": ("frozen claims (" + frozen["name"] + ") + blocks/aligner.py (align)") if frozen
                    else "blocks/segmenter.py + blocks/aligner.py (align_bundle)",
                    "frozen_set": frozen,
                    "gold_rules_version": frozen["gold_rules_version"] if frozen else "1.0 (runner overlap rule)"},
        "scorers": {n: scorer_stub_config(n, args) for n in scorer_names},
        "runs": args.runs,
        "code": git_info(),
    }
    man_path = out / "manifest.json"
    if man_path.exists():
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
        old = {k: manifest[k] for k in ("dataset", "runs", "code")}
        old_scorers = {n: manifest["scorers"].get(n, {}).get("condition") for n in scorer_names}
        new = {k: condition[k] for k in ("dataset", "runs", "code")}
        if old != new or old_scorers != condition["scorers"]:
            sys.exit("Refusing to resume: dataset / runs / code / scorer settings differ from "
                     f"{man_path}. Use a new --out folder for a new experimental condition.")
    else:
        manifest = {"run_id": f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}_{args.dataset_version}_{args.provider}",
                    "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "packages": packages(), "price_source": price_source,
                    **{k: condition[k] for k in ("dataset", "runs", "code")},
                    "scorers": {}, "rerun_policy": "no response cache; SelfCheckGPT samples reset before every rerun",
                    "budget_usd": args.max_cost_usd}
    if condition["code"]["git_dirty"]:
        print("WARNING: tracked files have uncommitted changes; results are not reportable (git_dirty=true).")

    guard = None
    if args.price_table:
        from blocks.cost_guard import CostGuard
        guard = CostGuard(out, table, run_id=manifest["run_id"], method="ragas-llm-judge", model=args.model,
                          max_cost_usd=args.max_cost_usd, max_output_tokens=4096)
        if guard.halted and args.clear_halt:
            guard.clear_halt(args.clear_halt)
            print(f"halt cleared: {args.clear_halt}", flush=True)
        if guard.halted:
            sys.exit(f"Cost guard HALTED: {guard.halted['reason']} ({guard.halted['detail']}). "
                     "Nothing was sent. Review it (Emma), then rerun with --clear-halt \"<who, why>\".")
        manifest["cost_guard"] = {"price_table": args.price_table, "price_table_sha256": table.sha256,
                                  "cap_usd": args.max_cost_usd, "cap_scope": "cumulative over every run in --out",
                                  "token_log": "token_log.jsonl", "budget_ledger": "budget_ledger.jsonl"}

    rows_path = out / "scores.jsonl"
    done: dict[tuple, dict] = {}
    if rows_path.exists():
        for line in rows_path.read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            done[(r["method"], r["run"], r["bundle"], r["claim_id"])] = r  # last row wins
    spent = sum(r["cost_usd"] for r in done.values())
    if guard is not None:
        spent = guard.spent  # every attempt charged so far (ledger), incl. failed and superseded ones
    n_resp = len(ids)
    print(f"{manifest['run_id']}: {n_resp} bundles, {len(items)} claims "
          f"({condition['dataset']['n_hallucinated']} hallucinated), {args.runs} run(s); "
          f"already spent ${spent:.4f} of ${args.max_cost_usd}", flush=True)

    summary = {"run_id": manifest["run_id"], "dataset": condition["dataset"], "threshold": args.threshold,
               "runs": args.runs, "scorers": {}}
    stopped = None
    with rows_path.open("a", encoding="utf-8") as fout:
        for name in scorer_names:
            scorer = make_scorer(name, args, price_in, price_out, guard=guard)
            method = scorer.name
            cfg = getattr(scorer, "config", {"method": method})
            manifest["scorers"][name] = {"method": method, "condition": condition["scorers"][name],
                                         "config": cfg}
            man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
            est = EST_TOKENS.get((name, args.model))
            if est and price_in is not None:
                units = len(items) if name == "ragas" else n_resp
                estimate = args.runs * units * (est[0] * price_in + est[1] * price_out) / 1e6
            else:
                estimate = 0.0 if name == "presence" else None
            try:
                for run in range(1, args.runs + 1):
                    if hasattr(scorer, "reset_samples"):
                        scorer.reset_samples()  # fresh SelfCheckGPT samples every rerun
                    t0, n_new = time.perf_counter(), 0
                    for i, (stem, bundle, c, y, cid) in enumerate(items):
                        key = (method, run, stem, cid)
                        if key in done and done[key]["status"] != "error":
                            continue
                        if spent >= args.max_cost_usd:
                            raise BudgetExceeded(f"budget ${args.max_cost_usd} reached (spent ${spent:.4f})")
                        if hasattr(scorer, "set_question"):
                            scorer.set_question(bundle["question"])
                        if guard is not None:
                            guard.begin_claim(run, stem, cid)
                        row = {"run_id": manifest["run_id"], "method": method, "run": run,
                               "bundle": stem, "claim_id": key[3], "char_start": c.char_start,
                               "char_end": c.char_end, "claim": c.claim_text,
                               "alignment": c.alignment, "y_true": y}
                        t_claim = time.perf_counter()
                        try:
                            res = scorer.score(c, bundle["citations"])
                            status = getattr(scorer, "last_status", "ok")
                            if status == "invalid_output":
                                # never scored as 0: kept with score=None, excluded from metrics,
                                # and not retried on resume (the judge did answer; re-asking until
                                # it gives a scorable answer would be selective)
                                row.update(score=None, status=status,
                                           error="invalid_output: " + str(getattr(scorer, "last_invalid_reason", "")),
                                           latency_ms=round(res.latency_ms, 1), cost_usd=res.cost_usd)
                            else:
                                row.update(score=res.score, status=status,
                                           error=None, latency_ms=round(res.latency_ms, 1),
                                           cost_usd=res.cost_usd)
                        except Exception as e:  # noqa: BLE001 — recorded, never swallowed as 0
                            usage = getattr(scorer, "last_usage", {})
                            cost = 0.0
                            if guard is not None:
                                cost = guard.ctx["observed_usd"]
                            elif usage and price_in is not None:
                                cost = (usage.get("prompt_tokens", 0) * price_in
                                        + usage.get("completion_tokens", 0) * price_out) / 1e6
                            row.update(score=None, status="error",
                                       error=f"{type(e).__name__}: {str(e)[:300]}",
                                       latency_ms=round((time.perf_counter() - t_claim) * 1000, 1),
                                       cost_usd=cost)
                            if type(e).__name__ in STOP_ERRORS:
                                stopped = row["error"]
                        u = getattr(scorer, "last_usage", None) or {}
                        calls = list(getattr(scorer, "last_calls", None) or [])
                        http = list(getattr(scorer, "last_http", None) or [])
                        row.update(prompt_tokens=u.get("prompt_tokens", 0),
                                   completion_tokens=u.get("completion_tokens", 0),
                                   reasoning_tokens=u.get("reasoning_tokens", 0),
                                   models_returned=sorted({x["model_returned"] for x in calls if x["model_returned"]}),
                                   finish_reasons=[x["finish_reason"] for x in calls],
                                   json_invalid_calls=sum(not x["json_valid"] for x in calls),
                                   http_status=[h["status"] for h in http],
                                   llm_calls=u.get("calls", 0), http_requests=u.get("http_requests", 0),
                                   retries=max(0, u.get("http_requests", 0) - u.get("calls", 0)))
                        g = getattr(scorer, "last_guard", None)
                        if g is not None:
                            row.update(budget_charge_usd=g["charged_usd"], cost_basis_counts=g["cost_basis_counts"])
                        nli = getattr(scorer, "last_nli", None)
                        if nli is not None:
                            row.update(nli_pairs=nli["pairs"], nli_ms=round(nli["ms"], 1))
                        if calls or http:
                            with (out / "judge_calls.jsonl").open("a", encoding="utf-8") as fc_out:
                                fc_out.write(json.dumps({"method": method, "run": run, "bundle": stem,
                                                         "claim_id": cid, "t": datetime.now(timezone.utc)
                                                         .isoformat(timespec="seconds"),
                                                         "calls": calls, "http": http},
                                                        ensure_ascii=False) + "\n")
                        spent = guard.spent if guard is not None else spent + row["cost_usd"]
                        done[key] = row
                        fout.write(json.dumps(row, ensure_ascii=False) + "\n")
                        fout.flush()
                        n_new += 1
                        if stopped:
                            raise BudgetExceeded(f"stopped on provider error: {stopped}")
                        if (i + 1) % 20 == 0:
                            print(f"  {method} run {run}: {i + 1}/{len(items)}  spent ${spent:.4f}", flush=True)
                    print(f"  {method} run {run} done ({n_new} new rows, "
                          f"{time.perf_counter() - t0:.0f}s, spent ${spent:.4f})", flush=True)
            except BudgetExceeded as e:
                stopped = str(e)
                if guard is not None and guard.halted:
                    print(f"STOP (cost guard halt, latched): {stopped}. Needs review before any rerun.", flush=True)
                else:
                    print(f"STOP: {stopped}. Rerun the same command to resume.", flush=True)
            finally:
                if hasattr(scorer, "close"):
                    scorer.close()

            per_run, all_rows = [], []
            for run in range(1, args.runs + 1):
                rows = [done.get((method, run, it[0], it[4])) for it in items]
                all_rows.extend(r for r in rows if r)
                ok = [r for r in rows if r and r["score"] is not None]
                m = {"run": run, "coverage": len(ok) / len(items) if items else 0.0,
                     "n_invalid_output": sum(1 for r in rows if r and r["status"] == "invalid_output"),
                     "n_missing_or_error": sum(1 for r in rows if not r or r["status"] == "error")}
                if ok:
                    ys = [r["y_true"] for r in ok]
                    m.update(prf(ys, [int(r["score"] < args.threshold) for r in ok]))
                    m["auroc"] = auroc(ys, [1 - r["score"] for r in ok])
                per_run.append(m)
            # complete = every claim has a final row; invalid_output rows are final (excluded, not retried)
            complete = all(m["n_missing_or_error"] == 0 for m in per_run)
            f1s = [m["f1"] for m in per_run if "f1" in m]
            scores_by_claim = [[(done.get((method, r, it[0], it[4])) or {}).get("score")
                                for r in range(1, args.runs + 1)] for it in items]
            changed = sum(len(set(col)) > 1 for col in scores_by_claim if None not in col)
            llm = {k: sum(r.get(k, 0) for r in all_rows)
                   for k in ("prompt_tokens", "completion_tokens", "reasoning_tokens", "llm_calls",
                             "http_requests", "retries", "json_invalid_calls")}
            lat = sorted(r["latency_ms"] for r in all_rows if r.get("latency_ms") is not None)
            http_codes = [s for r in all_rows for s in r.get("http_status", [])]
            ops = {"models_returned": sorted({m for r in all_rows for m in r.get("models_returned", [])}),
                   "finish_reasons": {f: sum(x == f for r in all_rows for x in r.get("finish_reasons", []))
                                      for f in sorted({str(x) for r in all_rows
                                                       for x in r.get("finish_reasons", [])})},
                   "http_status_counts": {str(s): http_codes.count(s) for s in sorted(set(http_codes))},
                   "latency_ms_per_claim": ({"p50": lat[len(lat) // 2], "p95": lat[int(len(lat) * 0.95)],
                                             "max": lat[-1]} if lat else None)}
            trusted = (args.runs >= 2 and complete and len(f1s) == args.runs
                       and (name != "selfcheck" or hasattr(scorer, "reset_samples")))
            summary["scorers"][method] = {
                "per_run": per_run,
                "complete": complete,
                "f1_mean": statistics.mean(f1s) if f1s else None,
                "det_var_f1_population": statistics.pvariance(f1s) if complete and len(f1s) > 1 else None,
                "det_var_f1_sample": statistics.variance(f1s) if complete and len(f1s) > 1 else None,
                "determinism_trusted": trusted,
                "claims_with_score_change": changed,
                "samples_reset": True if name == "selfcheck" else None,
                "llm_usage": llm if name != "presence" else None,
                "operations": ops if name != "presence" else None,
                "nli_usage": ({"model": cfg.get("nli_model"), "device": cfg.get("nli_device"),
                               "pairs": sum(r.get("nli_pairs", 0) for r in all_rows),
                               "ms": round(sum(r.get("nli_ms", 0) for r in all_rows), 1)}
                              if name == "selfcheck" else None),
                "cost_usd_estimate": estimate,
                "cost_usd_actual": sum(r["cost_usd"] for r in all_rows),
                "n_error_rows": sum(r["status"] == "error" for r in all_rows),
                "n_invalid_output_rows": sum(r["status"] == "invalid_output" for r in all_rows),
                "status_counts": {s: sum(r["status"] == s for r in all_rows)
                                  for s in sorted({r["status"] for r in all_rows})},
                "config": cfg,
            }
            if stopped:
                break

    summary["stopped"] = stopped
    if guard is not None:
        summary["cost_guard"] = guard.summary()
    summary["cost_usd_actual_total"] = spent
    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: {kk: v[kk] for kk in ("f1_mean", "det_var_f1_population", "determinism_trusted",
                                                "claims_with_score_change", "cost_usd_estimate",
                                                "cost_usd_actual")}
                      for k, v in summary["scorers"].items()}, indent=2))
    print(f"wrote {out}/manifest.json, scores.jsonl, summary.json" + (f"  [STOPPED: {stopped}]" if stopped else ""))


if __name__ == "__main__":
    main()
