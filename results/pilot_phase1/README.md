# Judge Pilot Phase 1 — figures and provenance

calib_v1.1 (gold rules v1.1), context `cited_span`, threshold 0.5, 1 run per model
(Nemotron: run 1 of its existing 3-run pilot). No corpus text in this folder: ids, counts and metrics only.

| folder | content | written by |
|---|---|---|
| `inputs/` | `phase1_compare_cited_span.json` (own-valid / common-valid), `report_*.json` (per model) | `tools/pilot_report.py` from the raw run logs (`scores.jsonl`, `judge_calls.jsonl`, `manifest.json`) |
| `figures/` | F1 AUROC + gold agreement · F2 False Entailment (priority) + False Unfaithful · F3 cost + latency P95 · F4 criteria coverage · `figures_provenance.json` | `tools/make_pilot_figures.py` (read-only, offline, 0 API calls) |

Regenerate:
```bash
python -m tools.pilot_report --compare nemotron=<runs>/pilot_nemotron_cited_span@1 \
    inkling=<runs>/phase1_inkling_cited_span@1 muse=<runs>/phase1_muse_cited_span@1 \
    --out results/pilot_phase1/inputs/phase1_compare_cited_span.json
python -m tools.pilot_report <runs>/phase1_inkling_cited_span --out results/pilot_phase1/inputs/report_inkling.json
python -m tools.pilot_report <runs>/phase1_muse_cited_span --out results/pilot_phase1/inputs/report_muse.json
python -m tools.pilot_report <runs>/pilot_nemotron_cited_span --run 1 --out results/pilot_phase1/inputs/report_nemotron_run1.json
python -m tools.pilot_report <runs>/pilot_nemotron_cited_span --out results/pilot_phase1/inputs/report_nemotron_3runs.json
python -m tools.make_pilot_figures
```
`figures_provenance.json` records the sha256 of every input and figure, the generator sha256, and every
plotted value with its source file, JSON path, N, denominator and exclusions.

Notes
- Cost is reconstructed from token usage × list price over **all attempts** (including the 148 Muse
  attempts replaced by the resume); it is not billing-reconciled. Nemotron: NIM free tier, $0 observed,
  not billing-confirmed.
- Not measured in Phase 1 and never filled in: Muse / Inkling determinism (1 run), Chinese /
  cross-lingual. Nemotron's 3-run identity (154/199) is a separate note, not a cross-model comparison.
- F4's "Phase 1 未測" label needs a CJK font (the committed figures used Microsoft JhengHei, recorded
  in the provenance as `cjk_font`); without one the label falls back to "not tested in Phase 1".
