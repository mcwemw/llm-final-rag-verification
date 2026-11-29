# Analysis note — written BEFORE the Inkling C1 run (no new data seen)
Written: 2026-11-29T00:40:28Z
Prereg: mcwemw/llm-final-rag-verification @ 4c1bc50036c24756fa528f79fba434531c8e12cb,
spec-sheets/GATE-RANK-PREREG.md sha256 fbe957340f389b5daa772c44acd6c301ceb175a55eb0e97a8f7dc53d2c59f74f
(verified from raw.githubusercontent.com, unauthenticated).

Points the prereg leaves implicit, and how they are implemented (fixed now, before any result):
1. F1 positive class = gold y_true=1 (hallucinated: FAIL/UNSOURCED), predicted positive = judge score < 0.5.
   This is the dataset's own label definition and the convention of every earlier report. For transparency
   the faithful-class F1 and its variance are reported alongside, but the ranking uses the y_true=1 F1.
2. FE ("負例中被判 entailed") = gold-hallucinated claims judged faithful / valid gold-hallucinated claims
   (the 48-denominator metric of Phase 1).
3. Invalid = final status invalid_output OR error after resume (retries exhausted); skipped_no_source excluded
   from the denominator; one count per (claim, run), final row.
4. Rank metrics (FE, Gold Agreement) = mean of the 3 per-run values; per-run values reported. Cross-model
   comparison on the common-valid intersection, own-valid reported alongside.
5. Inkling protocol runs: run 1 = runs/phase1_inkling_cited_span run 1; runs 2-3 = runs/stage2_inkling_cited_span
   runs 1-2 (new folder because the runner refuses to change "runs" in an existing folder; judge code identical
   between 97b6801 and 774b481).
6. Cost (rank) = Fireworks billing delta for inkling-2-small: before this run the page shows Inkling $0.35
   (2026-11-29 snapshot). Token reconstruction reported for comparison only.
7. Muse has 1 run (C1 HOLD): reported as incomplete, not ranked on Determinism.
