# Experiment Cost Ledger / 實驗成本帳本

This ledger is the formal, traceable record of the project's research cost. It is not an estimate sheet.

Every paid or quota-consuming API run gets a row. Amounts are in **USD**. They are computed from the token counts the API returned and the provider's list price, and they are checked against the provider's billing page (column *Evidence*).

**Three states, never mixed:**

| State | Meaning |
|---|---|
| **A. Spent / 已實際支出** | The API calls have happened, and the cost is real. |
| **B. Approved, not spent / 已核准但未支出** | A budget line approved by the team lead. Nothing has been spent yet, and it is **not** counted as spent. |
| **C. Pending approval / 尚待核准的預估支出** | An estimate only. Do not run it until it is approved and moved to B. |

**Rules:**
- A paid run starts only against an approved B line.
- The runner's `--max-cost-usd` is set to the remaining amount of that line, so it stops before going over.
- After the run, the actual cost goes to A, and the B line is reduced by that amount.
- Payer: the executor fronts the cost, and it is shared later under **§6a** (judge-selection decision record, budget principle).
- Prices are list prices, uncached, read on the date shown (sources at the bottom).
- Run directories (`runs/<dir>/`: `manifest.json`, `scores.jsonl`, `judge_calls.jsonl`, `summary.json`) are kept outside the repo. They hold corpus text and raw judge output. They are available on request.

---

## A. Spent / 已實際支出

| # | Date (UTC) | Stage | Provider / model | Dataset / manifest SHA-256 | Units × reruns | Context | Input tok | Output tok | Reasoning tok | Cost (USD) | Cumulative (USD) | Executor / payer | Evidence | Status / notes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A1 | 2026-11-26 | Smoke | Fireworks `accounts/fireworks/models/glm-5p3-flash` | calib_v1 (1 response) | 6 claims × 1 (ragas) | cited_span | not logged | not logged | not logged | ≈0.0044 **(est.)** | 0.0044 | Jimmy / Jimmy | formula in notes | Spent, to be shared (§6a). Judge smoke test run before per-call logging existed. **Estimate** = 6 claims × pilot-2 RAGAS cost per claim-run = 6 × ($0.0332 / 45) = $0.0044. The $0.0332 is the actual RAGAS cost of 15 claims × 3 reruns in A3 (run `20261126T184015Z_calib_v1_fireworks`, `summary.json` → `scorers.ragas-llm-judge.cost_usd_actual`). Included in the billed GLM total. The est. tag stays until final reconciliation. |
| A2 | 2026-11-26 18:26 | Pilot (format) | Fireworks `accounts/fireworks/models/glm-5p3-flash` | calib_v1 · run-dataset `04f2f570…cab3b3` | 3 responses / 15 claims × 3 (presence, ragas, selfcheck) | cited_span | 93,926 | 54,766 | not recorded¹ | 0.0415 | 0.0459 | Jimmy / Jimmy | `runs/pilot_fireworks_glm/scores.jsonl`, run `20261126T182622Z_calib_v1_fireworks` | Spent, to be shared (§6a). Pilot 1. 2/45 RAGAS claims were truncated, which led to max_tokens=4096. GLM has since been excluded, so this is a format check, not a result. |
| A3 | 2026-11-26 18:40 | Pilot (format) | Fireworks `accounts/fireworks/models/glm-5p3-flash` | calib_v1 · run-dataset `04f2f570…cab3b3` | 3 responses / 15 claims × 3 (presence, ragas, selfcheck) | cited_span | 86,307 | 47,270 | not recorded¹ | 0.0366 | 0.0825 | Jimmy / Jimmy | `runs/pilot2_fireworks_glm/scores.jsonl`, run `20261126T184015Z_calib_v1_fireworks` | Spent, to be shared (§6a). Pilot 2. Its 9 exports are now format fixtures in `exp/fixtures/` (PR #11). |
| A4 | 2026-11-27 | Smoke | Fireworks `muse-spark-open`, `inkling-2-small` | — | 4 calls (JSON / plain × 2 models) | — | 382 | 813 | 761 | 0.0034 | 0.0859 | Jimmy / Jimmy | call responses (usage) in session log; Fireworks billing page | Spent, to be shared (§6a). Gate 1 connection and JSON-mode smoke test. Muse with max_tokens=400 spent all tokens on reasoning and returned empty content. |
| A5 | 2026-11-27 10:16 | Pilot (single-answer cost test) | Fireworks `accounts/fireworks/models/muse-spark-open` | calib_v1.1 manifest `fe67dfe1…d6b0ee` · run-dataset `9681014d…71cb0f7` | 1 response / 9 claims × 1 (ragas) | cited_span | 18,065 | 15,869 | 13,714 | 0.0900 | 0.1759 | Jimmy / Jimmy | `runs/t_muse/scores.jsonl`, `judge_calls.jsonl`, run `20261127T101640Z_calib_v1.1_fireworks` | Spent, to be shared (§6a). Measured per-claim cost: $0.0100. |
| A6 | 2026-11-27 10:19 | Pilot (single-answer cost test) | Fireworks `accounts/fireworks/models/muse-spark-open` | calib_v1.1 manifest `fe67dfe1…d6b0ee` · run-dataset `9681014d…71cb0f7` | 1 response / 9 claims × 1 (ragas) | all_docs | 20,629 | 19,722 | 17,338 | 0.1096 | 0.2855 | Jimmy / Jimmy | `runs/t_muse_all/scores.jsonl`, `judge_calls.jsonl`, run `20261127T101936Z_calib_v1.1_fireworks` | Spent, to be shared (§6a). Context comparison on the same answer. Rows include 2 claims re-run after a local timeout (resume). |
| A7 | 2026-11-27 | Smoke (cost optimisation) | Fireworks `muse-spark-open`, `inkling-2-small` | — | 6 calls (`reasoning_effort` default / low / medium × 2 models) | — | 1,125 | 7,273 | 6,411 | 0.0228 | 0.3083 | Jimmy / Jimmy | call responses (usage) in session log; Fireworks billing page | Spent, to be shared (§6a). `reasoning_effort=low` cuts reasoning tokens: Muse −69%, Inkling −65%. Using it would be a protocol change and is not approved. |
| A8 | 2026-11-28 09:57 | Pilot — stage 1 (B1) | Fireworks `accounts/fireworks/models/inkling-2-small` | calib_v1.1 manifest `fe67dfe1…d6b0ee` · run-dataset `cf2b53a6…efaf` | 207 claims × 1 (ragas); 207 attempt rows, 0 superseded | cited_span | 445,917 | 269,078 | 216,606 | 0.4029 | 0.7112 | Jimmy / Jimmy | `runs/phase1_inkling_cited_span/`, run `20261128T095702Z_calib_v1.1_fireworks`; `results/pilot_phase1/inputs/report_inkling.json` (`feat/judge-pilot` @ `774b481`) | Spent, to be shared (§6a). Phase 1, accepted and frozen at `774b481`. |
| A9 | 2026-11-28 10:20 | Pilot — stage 1 (B1) | Fireworks `accounts/fireworks/models/muse-spark-open` | calib_v1.1 manifest `fe67dfe1…d6b0ee` · run-dataset `cf2b53a6…efaf` | 207 claims × 1 (ragas); 355 attempt rows, 148 superseded | cited_span | 392,870 | 324,480 | 275,889 | 1.8701 | 2.5813 | Jimmy / Jimmy | `runs/phase1_muse_cited_span/`, run `20261128T102030Z_calib_v1.1_fireworks`; `results/pilot_phase1/inputs/report_muse.json` (`feat/judge-pilot` @ `774b481`) | Spent, to be shared (§6a). Phase 1, accepted and frozen at `774b481`. 148 claims first returned HTTP 412 (prepaid credits depleted) and were resumed after the prepayment (see *Prepaid credit*). Cost covers all attempts: final rows $1.8622 + superseded attempts $0.0079. |
| A10 | 2026-11-29 00:40–01:31 | Pilot — C1 backfill (B2) | Fireworks `accounts/fireworks/models/inkling-2-small` | calib_v1.1 manifest `fe67dfe1…d6b0ee` · run-dataset `cf2b53a6…efaf` | 207 claims × 2 (ragas); 414 attempt rows, 0 superseded | cited_span | 892,813 | 556,456 | 453,547 | 0.8243 | 3.4056 | Jimmy / Jimmy | `runs/stage2_inkling_cited_span/`, run `20261129T004034Z_calib_v1.1_fireworks`, code `774b481` (clean) | Spent, to be shared (§6a). Inkling protocol runs 2–3 under the Gate+Rank pre-registration. Billed delta ≈ $0.71 (Inkling $0.35 → $1.06). **Whether these runs enter Gate/Rank is pending Emma's decision** (the run started 08:40 +08 under v1 + GO at 08:37; v2 was pushed at 08:57/09:00). The spend is real either way. |
| — | 2026-11-26 – 27 | Pilot / Smoke | Groq `openai/gpt-oss-20b` (free tier) | calib_v1 | 199 claims × up to 3 | cited_span | — | — | — | **$0 (free tier, not billed)** | 3.4056 | Jimmy / — | Groq free tier (200k tokens/day), no payment method attached | Preliminary runs only, not results. The runner logged a nominal $0.0213 at third-party prices, but the free tier does not charge. |
| — | 2026-11-27 – | Smoke / Pilot | NVIDIA NIM `mistral-large-4-1t-a52b`, `nemotron-3-ultra-550b-a55b` | calib_v1.1 manifest `fe67dfe1…d6b0ee` | Nemotron: 207 claims × 3 × 2 contexts (running); Mistral: smoke only | cited_span, all_docs | 430,310 | 317,658 | 276,011 | **$0 observed (not billing-confirmed)** | 3.4056 | Jimmy / — | usage snapshot below (`runs/pilot_nemotron_*/scores.jsonl`, `judge_calls.jsonl`) | No charge seen so far. NIM has no billing page that confirms $0. Free-tier terms, RPM and data retention are **UNKNOWN**. Free is not assumed to be permanent or guaranteed. |

**NIM usage snapshot (cut-off 2026-11-27 12:18 UTC).** Usage is still growing while the pilot runs.

| Run | Rows (claim × rerun) | LLM calls | HTTP 200 / 429 | Input tok | Output tok | Reasoning tok | Last call (UTC) |
|---|---|---|---|---|---|---|---|
| `pilot_nemotron_cited_span` | 169 / 621 | 326 | 326 / 142 | 281,794 | 207,948 | 179,776 | 12:18:23 |
| `pilot_nemotron_all_docs` | 78 / 621 | 152 | 152 / 39 | 148,516 | 109,710 | 96,235 | 11:24:52 (paused, resumes after cited_span) |
| Manual smoke calls (Llama 410; Mistral / Nemotron / Nemotron-VL JSON tests; latency checks) | — | ≈7 | — | not logged | not logged | not logged | 2026-11-27 |

**Total spent (A): two figures, kept apart.**

| | Amount (USD) | What it is |
|---|---|---|
| **Provider-billed spend** | **2.83** | Fireworks billing snapshot (Serverless, November, read 2026-11-29 after A10, cent-rounded): Muse 1.70 + Inkling 1.06 + GLM 0.07. This is the **spent figure**. |
| Token × list-price reconstructed cost | ≈ 3.406 | Sum of the A rows. It includes the A1 estimate ($0.0044, est.). |
| **Reconciliation variance** | **≈ 0.58** | Reconstructed minus billed. **All of it is on the input side**; output agrees within cents for every model (see the reconciliation table). |

- **No double counting.** A1 (≈$0.0044, est.) and every other Fireworks row are **already included** in the $2.83 provider-billed spend. Never add them to it.
- **Phase 1 (B1) alone:** reconstructed $2.273 (A8 $0.403 + A9 $1.870); billed ≈ $1.85 (Muse 1.70 − 0.20 before Phase 1, Inkling 0.35 − <0.01 before Phase 1).
- **C1 Inkling (B2) alone:** reconstructed $0.824 (A10); billed ≈ $0.71 (Inkling 1.06 − 0.35). Output agrees exactly (billed delta $0.56 vs $0.556); input billed ≈ 63% of list.
- No estimated amount is counted as billed.

### Billing reconciliation (Fireworks Billing & Usage, Serverless, snapshot read 2026-11-29 after A10): status **PENDING — month-end read only**

| Model | Billed: input (cached) / input (uncached) / output / total | Ledger (tokens × list price): input / output / total | Rows |
|---|---|---|---|
| Muse Spark Open | $0.05 / $0.09 / $1.56 / **$1.70** | $0.541 / $1.552 / $2.093 | A4, A5, A6, A7, A9 |
| Inkling 2 Small | $0.02 / $0.22 / $0.83 / **$1.06** | $0.402 / $0.828 / $1.230 | A4, A7, A8, A10 |
| GLM 5.3 Flash | — / $0.01 / $0.05 / **$0.07** | $0.027 / $0.051 / ≈$0.082 | A1, A2, A3 |
| **Total** | **$2.83** (provider-billed) | $3.406 (reconstructed) | variance ≈ $0.58 |

Per-model totals on the page are cent-rounded, so components can differ from the total by $0.01.

**Findings.**
- **Output agrees** with the token-based figure for every model: Muse $1.56 vs $1.552, Inkling $0.83 vs $0.828, GLM $0.05 vs $0.051.
- **Input is billed well below list**: Muse about 26%, Inkling about 60%, GLM about 37%. The page now shows an **"Input (cached)"** line for Muse and Inkling, so a cached-prefix discount does apply (the RAGAS prompt templates repeat). The ledger uses uncached list price throughout, so it **over-states** cost and never under-states it.
- Every Fireworks model with usage now appears on the billing page (Inkling was missing in the 2026-11-27 snapshot).
- Muse attempts that failed with HTTP 412 carry only the tokens the runner logged ($0.0079 reconstructed); they are not separately visible on the page.

**Status: PENDING, one item left.** All models appear and the variance is explained (input-side discount). The remaining step is a final read after the billing page has posted all November usage (month-end), then mark **DONE**.

**Rule:** the amount on the billing page is the spent figure. The token-based rows are the per-run breakdown and the basis for estimates. Estimates are never recorded as billed.

### Prepaid credit (not a cost)

| Date | What | Amount (USD) | Notes |
|---|---|---|---|
| 2026-11-28 | Fireworks prepaid credit, paid by Jimmy | 5.00 | Fireworks is prepaid. Credits ran out during A9 (HTTP 412), and the run was resumed after this top-up. This is an **advance, not research cost**: only the provider-billed usage above is shared under §6a. Unused credit stays on the Fireworks account for later approved runs. **Auto Reload is Off.** Balance read 2026-11-29: $3.86 before A10 (≈ $3.15 expected after A10; re-read on the Credits page). |

¹ Reasoning-token logging was added to the runner on 2026-11-27, after pilots 1 and 2.

---

## B. Approved, not spent / 已核准但未支出

| # | Approved (date, by) | Stage | Provider / model | Dataset / manifest SHA-256 | Units × reruns | Context | Budget cap (USD) | Spent so far (USD) | Remaining (USD) | Executor / payer | Status / notes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| B1 | 2026-11-27, Emma | Pilot — stage 1 | Fireworks `muse-spark-open` + `inkling-2-small` | calib_v1.1 manifest `fe67dfe1…d6b0ee` | 207 claims × **1** each (ragas) | per Gate 6 decision (one context only) | **3.10** | 2.273 (reconstructed; ≈1.85 billed) | 0.83 (closed) | Jimmy / Jimmy (to be shared, §6a) | **Done → A8, A9.** Run 2026-11-28 after Gate 6 (cited_span). Phase 1 accepted (4 gates PASS) and frozen at `feat/judge-pilot` `774b481`. This is run 1 of 3 of the protocol; it is not three completed runs. The remainder is not carried over; any further run needs a new approval. |
| B2 | 2026-11-29, Emma | Pilot — C1 backfill (Inkling only) | Fireworks `inkling-2-small` | calib_v1.1 manifest `fe67dfe1…d6b0ee` | 207 claims × **2** (ragas), cited_span | cited_span | **1.00** | 0.824 (reconstructed; ≈0.71 billed) | 0.18 (closed) | Jimmy / Jimmy (to be shared, §6a) | **Done → A10.** Under the Gate+Rank pre-registration (`spec-sheets/GATE-RANK-PREREG.md`, branch `prereg/gate-rank`). Muse C1 (est. $3.72, cap $4.70) is **HOLD**, not approved. |

---

## C. Pending approval / 尚待核准的預估支出

| # | Stage | Provider / model | Units × reruns | Estimate (USD) | Basis | Notes |
|---|---|---|---|---|---|---|
| C1 | Pilot — stage 2 (a) | Muse + Inkling | 207 × 2 more each | 5.0 – 6.3 | A5/A6 per-claim cost | Completes the 3-rerun protocol for both models. Applies if stage-1 quality is tied. |
| C2 | Pilot — stage 2 (b) | the leading model only | 207 × 2 more | Muse 4.1 – 5.0 / Inkling 0.8 – 1.2 | same | Applies if stage-1 quality differs clearly. |
| C3 | Pilot — stage 2 (c) | Muse + Inkling, rule-selected subset (~35%) | ~72 × 2 more each | 1.7 – 2.2 | same | Subset flip rate only, not full-set Det-var. This is a design change and must be recorded. |
| C4 | Eval (formal) | Muse (if selected) | eval_40pos_v1.1: 209 claims × 3 | 6.3 – 7.6 | same | Separate approval; never mixed with pilot. If Inkling is selected, about 1.3 – 1.9. |
| C5 | Cost optimisation check | Muse + Inkling, `reasoning_effort=low` vs default | design to be proposed | TBD | A7 | This is a protocol change. Validation design is needed first. |

Ranges are cited_span ~ all_docs. Inkling is estimated at $0.002 – 0.003 per claim from its smoke-test reasoning volume, and will be replaced by measured cost after stage 1.

---

## Per-call breakdown for A4 and A7

These are the API `usage` fields returned by each call. The cost is (input × input price + output × output price) / 1e6 at the list prices below. Each row can be recomputed independently. Reasoning tokens are part of output.

| Row | Call | Model | Input tok | Output tok | Reasoning tok | Cost (USD) |
|---|---|---|---|---|---|---|
| A4 | `response_format=json_object`, max_tokens 400 | muse-spark-open | 159 | 400 | 397 | 0.001899 |
| A4 | plain, max_tokens 400 | muse-spark-open | 159 | 255 | 238 | 0.001283 |
| A4 | `response_format=json_object`, max_tokens 400 | inkling-2-small | 32 | 81 | 65 | 0.000091 |
| A4 | plain, max_tokens 400 | inkling-2-small | 32 | 77 | 61 | 0.000087 |
| A4 | subtotal | muse-spark-open | 318 | 655 | 635 | 0.003182 |
| A4 | subtotal | inkling-2-small | 64 | 158 | 126 | 0.000178 |
| **A4** | **total** | | **382** | **813** | **761** | **0.003360** |
| A7 | `reasoning_effort` default | muse-spark-open | 239 | 2,108 | 1,961 | 0.009258 |
| A7 | `reasoning_effort=low` | muse-spark-open | 239 | 739 | 610 | 0.003440 |
| A7 | `reasoning_effort=medium` | muse-spark-open | 239 | 1,604 | 1,460 | 0.007116 |
| A7 | `reasoning_effort` default | inkling-2-small | 136 | 1,302 | 1,156 | 0.001343 |
| A7 | `reasoning_effort=low` | inkling-2-small | 136 | 558 | 410 | 0.000599 |
| A7 | `reasoning_effort=medium` | inkling-2-small | 136 | 962 | 814 | 0.001003 |
| A7 | subtotal | muse-spark-open | 717 | 4,451 | 4,031 | 0.019814 |
| A7 | subtotal | inkling-2-small | 408 | 2,822 | 2,380 | 0.002944 |
| **A7** | **total** | | **1,125** | **7,273** | **6,411** | **0.022758** |

All A7 calls used T=0, top_p=1, max_tokens 4096 and `json_object`. The A7 prompt is a 2-statement judging prompt over a 2-sentence context, the same for all six calls.

## Price sources

| Provider / model | Input $/1M | Output $/1M | Source, date read |
|---|---|---|---|
| Fireworks `glm-5p3-flash` | 0.15 | 0.50 | app.fireworks.ai/models, uncached, 2026-11-27 |
| Fireworks `muse-spark-open` | 1.25 | 4.25 | app.fireworks.ai/models, uncached, 2026-11-27 |
| Fireworks `inkling-2-small` | 0.30 | 1.00 | app.fireworks.ai/models, uncached, 2026-11-27 |
| NVIDIA NIM (hosted API) | 0 | 0 | no charge observed; terms UNKNOWN, 2026-11-27 |
| Groq `openai/gpt-oss-20b` | 0 (free tier) | 0 (free tier) | free tier, 200k tokens/day |

## Change log
| Date | Change | By |
|---|---|---|
| 2026-11-27 | Ledger created: A1–A7 back-filled from run logs, B1 approved by Emma, C1–C5 pending. | Jimmy |
| 2026-11-27 | Compared with a Fireworks billing snapshot (cent-rounded); cumulative totals updated. | Jimmy |
| 2026-11-27 | Review fixes (Emma, PR #12): A1 estimate formula and source; per-call breakdown for A4/A7; NIM changed to "$0 observed (not billing-confirmed)" with a usage snapshot; billing reconciliation kept **PENDING**. | Jimmy |
| 2026-11-27 | Second review (Emma): totals split into provider-billed / reconstructed / variance ≈$0.038; A1 and all Fireworks rows marked as included in $0.29 (no double counting); Inkling marked not yet on the billing page; per-model subtotals added for A4/A7. B1 and C unchanged. | Jimmy |
| 2026-11-27 | Scope decision (team lead): A1 limited to the GLM judge smoke test; provider-billed spend recorded as $0.27 (Muse + GLM); reconstructed ≈$0.308; cumulative totals updated. | Jimmy |
| 2026-11-29 | Phase 1 (B1) recorded as A8 (Inkling) and A9 (Muse, incl. superseded attempts); B1 closed. Billing snapshot 2026-11-29: provider-billed $2.12 (Muse 1.70 + Inkling 0.35 + GLM 0.07); reconstructed ≈$2.581; variance ≈$0.46, all input-side (cached-input discount). $5 prepaid credit recorded separately as an advance, not cost. Reconciliation PENDING only for the month-end read. | Jimmy |
| 2026-11-29 | C1 Inkling backfill recorded as A10 and B2 (closed). Billing snapshot after A10: provider-billed $2.83 (Muse 1.70 + Inkling 1.06 + GLM 0.07); reconstructed ≈$3.406; variance ≈$0.58, input-side. Gate/Rank inclusion of A10 pending team-lead decision. | Jimmy |
