# Muse C1 runbook: cost guard

> **This is not an execution authorization.** Muse C1 is `INCOMPLETE / HOLD — INTENTIONAL`, and S4 is NOT AUTHORIZED.
> - No real Muse API call, no credits and no S4 execution happen until Emma gives a written S4 GO.
> - The US$8 cap and the missing-split rule are frozen (S4 spec, Emma 2026-12-01). They are not raised or changed here.

## 1. One output folder for all three runs (budget governance, required)

US$8 is the **cumulative** hard cap for the whole Muse C1 three-run experiment.

- **All three Muse C1 runs must use the same `--out` folder.** Run them as one invocation with `--runs 3`. A resume after a stop must use the same command and the same `--out`.
- **All three runs share one `budget_ledger.jsonl`.** That file lives in the output folder, so the cap is only cumulative when the folder is the same.
- **Never give a run its own folder.** A new folder starts a new ledger at $0, which would reset the budget for that run. The code does not prevent this, which is why the runbook requires it.
- **Before every execution or resume:**
  1. Check the cumulative charge so far: the sum of `charge_usd` in `budget_ledger.jsonl` (see §4).
  2. Check the halt state in `guard_state.json`.
  3. If the folder is halted, do not run. Follow §3a: only Emma can approve clearing the halt.
- The runner refuses to resume the folder with a different `--max-cost-usd` or price table, because both are part of the run condition.

```
python -m tools.run_baselines --claims <frozen set>/claims.jsonl --bundles <bundles> \
    --dataset-version <set> --scorers ragas --runs 3 \
    --provider fireworks --model accounts/fireworks/models/muse-spark-open \
    --price-table <frozen cost_pricing_table.json> --max-cost-usd 8 \
    --out <ONE folder for all three Muse C1 runs>
```

Before S5, re-fetch the price pages. If any rate differs from the frozen table, the table returns to S3 and nothing runs.

## 2. Two ledgers

| File | Covers | Used for |
|---|---|---|
| `token_log.jsonl` | HTTP attempts **with an HTTP status** and their usage (schema `muse-c1-token-log-v1`, one record per attempt, failed and superseded ones included, no claim / prompt / response text) | observed token usage and cost; `cost_usd` is null when there is no usage, never an estimate |
| `budget_ledger.jsonl` | **every attempt that was sent**, including transport failures (timeout, connection reset) that have no HTTP status; also halts and halt clearances | amount charged against the cap, and the reason |

- **The cumulative budget and every stop decision are based on `budget_ledger.jsonl`.** Never use `token_log.jsonl` alone: it does not contain transport failures, which are charged and counted as failures.
- **Transport failures** are not given an invented HTTP status, are not written as token usage, and are never charged $0. They go to the budget ledger with `http_status: null`, their `error_type` and a conservative charge.
- **Conservative charge** = UTF-8 bytes of the request messages × uncached input price + `max_tokens` × output price.
- **Attempt numbering differs between the two files:**
  - `budget_ledger.attempt_sent` counts every attempt of a call.
  - `token_log.attempt` counts only the attempts that got an HTTP status (invariant I8).

## 3. Stop rules (S4 spec §1, §1b; frozen)

| Event | Effect |
|---|---|
| Spent + conservative charge of the next attempt > cap | the attempt is not sent; run halts |
| HTTP 200 without input or output usage | `no_usage`, charged conservatively; run halts |
| Missing-split rate > 10 % (from the first attempt with usage, no minimum sample) | no further calls; HOLD |
| HTTP 400 | not retried; run halts |
| 3 consecutive failures of one claim | that claim stops |
| 10 consecutive failures in a run | run halts |
| HTTP 429 | waits for `Retry-After`; the retry is an attempt and is charged |
| `service_tier` other than `default` | run halts |

- **A halt is latched in `guard_state.json`.** Later attempts are refused unsent, including instructor's outer retries, and a rerun is refused.
- **Only Emma can approve clearing a halt** (see §3a). The clearance is recorded in the ledger, and the cap does not change.
- **No stop starts the next run by itself.**

## 3a. Partial results and resume (G1, approved by Emma 2026-12-02)

1. **A halt mid-way leaves C1 `INCOMPLETE / HOLD`.**
2. **Completed runs are descriptive only.** They must be labelled partial / incomplete and never enter the formal ranking.
3. **`ClaimFailed` is recorded as an error.** It is never a zero score or a valid score.
4. **Before any resume, review four things:**
   - the halt reason;
   - `budget_ledger.jsonl`;
   - the completed results;
   - the remaining budget.
5. **Jimmy must not clear a halt or resume on his own.**
   - Only Emma's explicit written approval allows `--clear-halt`.
   - The `--clear-halt` note must cite that approval: date and content.
6. **Existing partial outputs are never overwritten.**
   - `scores.jsonl`, `token_log.jsonl` and `budget_ledger.jsonl` are append-only.
   - The runner **rewrites** `summary.json` and `manifest.json` on every invocation. So before every resume, archive `summary.json`, `manifest.json` and `guard_state.json` with the fail-closed command below.
   - **Resume only if the command exits 0 and its last line is `ARCHIVE OK: <folder>`.** Any other outcome means the archive is not complete: stop, do not resume, do not request or use `--clear-halt`, and report to Emma. A folder left behind by a failed attempt is not an archive.
   - A resume uses the same command and the same `--out` (§1). All three runs keep the one cumulative `budget_ledger.jsonl`.

Set `OUT` to the absolute path of the Muse C1 output folder. If `OUT` is unset, empty, still the placeholder, or not a Muse C1 guard folder, the command stops before copying anything. It only copies local files; nothing is sent and the runner is not started.

```
OUT=/absolute/path/to/muse_c1_out bash -s <<'ARCHIVE'
set -euo pipefail
trap 'echo "ARCHIVE FAILED: command failed (line $LINENO): $BASH_COMMAND" >&2' ERR
fail() { echo "ARCHIVE FAILED: $*" >&2; exit 1; }
OUT="${OUT:?OUT is not set}"
case "$OUT" in /*) ;; *) fail "OUT must be an absolute path: $OUT" ;; esac
[ -d "$OUT" ] || fail "not a directory: $OUT"
[ -s "$OUT/budget_ledger.jsonl" ] || fail "no budget_ledger.jsonl, not a Muse C1 guard folder: $OUT"
FILES=(summary.json manifest.json guard_state.json)
for f in "${FILES[@]}"; do
  [ -f "$OUT/$f" ] && [ -s "$OUT/$f" ] || fail "source missing or empty: $OUT/$f"
done
TS=$(date -u +%Y%m%dT%H%M%SZ)
DEST="$OUT/archive/$TS"
mkdir -p "$OUT/archive"
mkdir "$DEST"                                  # fails if it already exists
for f in "${FILES[@]}"; do
  cp -p "$OUT/$f" "$DEST/$f"
  [ -s "$DEST/$f" ] || fail "copy missing or empty: $DEST/$f"
  cmp -s "$OUT/$f" "$DEST/$f" || fail "copy differs from source: $f"
done
( cd "$DEST" && sha256sum -- "${FILES[@]}" ) > "$DEST/SHA256SUMS"
[ -s "$DEST/SHA256SUMS" ] || fail "SHA256SUMS missing or empty"
[ "$(wc -l < "$DEST/SHA256SUMS")" -eq 3 ] || fail "SHA256SUMS must have exactly 3 lines"
for f in "${FILES[@]}"; do
  grep -Eq "^[0-9a-f]{64}  $f\$" "$DEST/SHA256SUMS" || fail "no valid checksum line for $f"
done
( cd "$DEST" && sha256sum --check --strict --quiet SHA256SUMS ) || fail "checksum verification failed"
cat "$DEST/SHA256SUMS"
echo "ARCHIVE OK: $DEST"
ARCHIVE
```

## 4. Pre-run check (read-only)

```
python - <<'EOF'
import json, pathlib
out = pathlib.Path("<the Muse C1 output folder>")
led = [json.loads(l) for l in (out / "budget_ledger.jsonl").read_text().splitlines()] \
      if (out / "budget_ledger.jsonl").exists() else []
print("charged so far: $%.6f of $8" % sum(r.get("charge_usd") or 0 for r in led if r["event"] == "attempt"))
st = out / "guard_state.json"
print("halt:", json.loads(st.read_text())["halted"] if st.exists() else None)
EOF
```

After the runs, compare the actual usage with the month-end Fireworks bill (Jimmy). Reasoning tokens billed as output is still an assumption.
