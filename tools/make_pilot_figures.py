"""Judge Pilot Phase 1 figures — read-only, offline, zero API calls.

    python -m tools.make_pilot_figures            # reads results/pilot_phase1/inputs/, writes figures/ + provenance

Inputs (written by tools/pilot_report.py; never modified here):
    inputs/phase1_compare_cited_span.json   own-valid / common-valid metrics (F1, F2)
    inputs/report_{inkling,muse,nemotron_run1}.json   cost + latency (F3), status counts
    inputs/report_nemotron_3runs.json       Nemotron 3-run determinism (F4 note only)
Outputs:
    figures/F1_auroc_agreement.png, F2_false_entailment_unfaithful.png, F3_cost_latency_p95.png,
    F4_criteria_coverage.png, figures_provenance.json

Rules (Emma 2026-11-28):
  * A null value is drawn as an "N/A" gap, never as 0. invalid_output / skipped_no_source are never
    scores; they are listed as exclusions.
  * Every panel shows valid N, the denominator and per-status exclusions; own-valid and common-valid
    are separate bar groups.
  * Captions carry dataset version + sha, context, threshold, code commits and source file names.
  * Fixed Okabe-Ito colours per model, independent of input order.
  * Not measured in Phase 1 (Muse / Inkling determinism; Chinese / cross-lingual) is labelled
    "not tested in Phase 1", never filled in. Nemotron's 3-run identity is a separate note only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "results" / "pilot_phase1"
MODELS = ["nemotron", "inkling", "muse"]                       # fixed order
COLORS = {"nemotron": "#0072B2", "inkling": "#E69F00", "muse": "#009E73"}   # Okabe-Ito, fixed
NAMES = {"nemotron": "Nemotron-3-Ultra", "inkling": "Inkling-2-Small", "muse": "Muse-Spark-Open"}
REPORTS = {"nemotron": "report_nemotron_run1.json", "inkling": "report_inkling.json",
           "muse": "report_muse.json"}
VIEWS = [("own_valid", "own-valid"), ("common_valid", "common-valid")]
CJK_FONTS = ["/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
             "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
             "/mnt/c/Windows/Fonts/msjh.ttc", "/mnt/c/Windows/Fonts/NotoSansTC-VF.ttf"]


def na(x, spec: str = ".3f") -> str:
    """Format a value; a null is shown as N/A, never as 0."""
    return "N/A" if x is None else format(x, spec)


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load(base: Path):
    inp = base / "inputs"
    cmp_ = json.loads((inp / "phase1_compare_cited_span.json").read_text(encoding="utf-8"))
    reps = {m: json.loads((inp / REPORTS[m]).read_text(encoding="utf-8"))[0] for m in MODELS}
    det = json.loads((inp / "report_nemotron_3runs.json").read_text(encoding="utf-8"))[0]["determinism"]
    return cmp_, reps, det


def not_tested_label() -> tuple[str, str | None]:
    for f in CJK_FONTS:
        if Path(f).exists():
            font_manager.fontManager.addfont(f)
            name = font_manager.FontProperties(fname=f).get_name()
            plt.rcParams["font.family"] = ["DejaVu Sans", name]
            return "Phase 1 未測\n(not tested)", f
    return "not tested\nin Phase 1", None


def caption(cmp_: dict, sources: list[str]) -> str:
    c = cmp_["conditions"]
    ds = {(v["dataset_version"], v["dataset_sha256"], v["gold_rules_version"], v["context"]) for v in c.values()}
    assert len(ds) == 1, f"models were not run on the same condition: {ds}"
    (ver, dsha, gold, ctx), = ds
    commits = ", ".join(f"{m}={c[m]['code_commit'][:7]}" for m in MODELS)
    return (f"Dataset {ver} (sha256 {dsha[:12]}…, gold rules v{gold}) · context={ctx} · threshold={cmp_['threshold']} "
            f"(unfaithful if score < threshold) · 1 run per model (Nemotron: run 1)\n"
            f"Runner commits: {commits} · Sources: {', '.join(sources)} · "
            f"null = N/A gap (never 0); skipped_no_source / invalid_output excluded, never scored")


def excl_text(cmp_: dict, m: str) -> str:
    own = cmp_["own_valid"][m]["excluded"]
    dropped = list(cmp_["common_valid"][m]["dropped_by_intersection"])
    parts = [f"{k} {len(v)}" for k, v in sorted(own.items())] or ["none"]
    return f"{NAMES[m]}: excluded {', '.join(parts)}; common-valid drops {len(dropped)}"


def grouped_bars(ax, cmp_, metric, getter, label_fmt, ylim=(0, 1), prov=None, fig_id=None, src=None):
    """getter(view_metrics) -> (value or None, label text, provenance dict)."""
    width, gap = 0.26, 0.25
    xt, xl = [], []
    for gi, (view, vlabel) in enumerate(VIEWS):
        x0 = gi * (len(MODELS) * width + gap)
        for mi, m in enumerate(MODELS):
            x = x0 + mi * width
            val, text, rec = getter(cmp_[view][m])
            if val is None:
                ax.text(x, ylim[0] + 0.02 * (ylim[1] - ylim[0]), "N/A", ha="center", va="bottom",
                        fontsize=8, color="#555555")
            else:
                ax.bar(x, val, width=width * 0.92, color=COLORS[m], edgecolor="black", linewidth=0.5,
                       hatch="//" if view == "common_valid" else None, label=NAMES[m] if gi == 0 else None)
                ax.text(x, val + 0.01 * (ylim[1] - ylim[0]), label_fmt(val, text), ha="center", va="bottom",
                        fontsize=7)
            if prov is not None:
                prov.append({"figure": fig_id, "panel": metric, "view": view, "model": m, "value": val,
                             "source_file": src, "source_path": f"{view}.{m}", **rec})
        xt.append(x0 + width * (len(MODELS) - 1) / 2)
        xl.append(vlabel)
    ax.set_xticks(xt, xl)
    ax.set_ylim(*ylim)
    ax.set_title(metric, fontsize=10)
    ax.grid(axis="y", alpha=0.3)


def rate_getter(key):
    def g(v):
        d = v[key]
        return d["rate"], f"{d['n']}/{d['of']}", {"numerator": d["n"], "denominator": d["of"],
                                                   "n_valid": v["n_valid"], "n_positive": v["n_positive"],
                                                   "n_negative": v["n_negative"]}
    return g


def auroc_getter(v):
    return v["auroc"], f"N={v['n_valid']}\n{v['n_positive']}+/{v['n_negative']}-", {
        "n_valid": v["n_valid"], "n_positive": v["n_positive"], "n_negative": v["n_negative"]}


def _legend(fig):
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(facecolor=COLORS[m], edgecolor="black", label=NAMES[m]) for m in MODELS]
               + [Patch(facecolor="white", edgecolor="black", hatch="//", label="common-valid")],
               loc="upper center", bbox_to_anchor=(0.5, 0.93), ncol=4, fontsize=7.5, frameon=False)


def finish(fig, cap, cmp_, out):
    fig.text(0.01, 0.01, cap + "\n" + " | ".join(excl_text(cmp_, m) for m in MODELS),
             fontsize=6.2, va="bottom", ha="left", wrap=True)
    fig.savefig(out, dpi=200, metadata={"Software": None})
    plt.close(fig)


def make(base: Path = BASE) -> dict:
    cmp_, reps, det = load(base)
    figs = base / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    nt_label, font = not_tested_label()
    prov: list[dict] = []
    src_cmp = "inputs/phase1_compare_cited_span.json"

    # F1: AUROC + gold agreement
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6))
    fig.subplots_adjust(bottom=0.27, top=0.80, wspace=0.18)
    grouped_bars(axes[0], cmp_, "AUROC (hallucination = 1 − score)", auroc_getter,
                 lambda v, t: f"{v:.3f}\n{t}", (0, 1.05), prov, "F1", src_cmp)
    grouped_bars(axes[1], cmp_, "Gold agreement", rate_getter("gold_agreement"),
                 lambda v, t: f"{v:.3f}\n{t}", (0, 1.05), prov, "F1", src_cmp)
    _legend(fig)
    fig.suptitle("F1 · Judge quality vs RAGTruth human labels (hatched = common-valid)", fontsize=11)
    finish(fig, caption(cmp_, [src_cmp]), cmp_, figs / "F1_auroc_agreement.png")

    # F2: False Entailment (priority) + False Unfaithful
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6), gridspec_kw={"width_ratios": [1.25, 1]})
    fig.subplots_adjust(bottom=0.27, top=0.80, wspace=0.18)
    grouped_bars(axes[0], cmp_, "False Entailment (PRIORITY)\ngold-unfaithful judged faithful",
                 rate_getter("false_entailment"), lambda v, t: f"{v:.3f}\n{t}", (0, 0.6), prov, "F2", src_cmp)
    grouped_bars(axes[1], cmp_, "False Unfaithful\ngold-faithful judged unfaithful",
                 rate_getter("false_unfaithful"), lambda v, t: f"{v:.3f}\n{t}", (0, 0.6), prov, "F2", src_cmp)
    axes[0].set_title(axes[0].get_title(), fontsize=10, fontweight="bold")
    _legend(fig)
    fig.suptitle("F2 · Error types (lower is better; hatched = common-valid)", fontsize=11)
    finish(fig, caption(cmp_, [src_cmp]), cmp_, figs / "F2_false_entailment_unfaithful.png")

    # F3: cost + latency P95 (per model, all attempts of the compared run)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.6))
    fig.subplots_adjust(bottom=0.27, top=0.86, wspace=0.25)
    for ax, key, title, fmt in [
        (axes[0], "cost", "API cost, USD (all attempts; reconstructed, not billing-reconciled)", "${:.3f}"),
        (axes[1], "lat", "Claim latency P95, s (ok + invalid_output rows)", "{:.1f}s")]:
        vals = []
        for i, m in enumerate(MODELS):
            ops = reps[m]["operations"]
            src = f"inputs/{REPORTS[m]}"
            if key == "cost":
                v, path = ops.get("cost_usd"), "operations.cost_usd"
                note = "NIM free tier\n(not billing-confirmed)" if m == "nemotron" else \
                    f"{ops['attempt_rows']} attempts\n({ops['superseded_attempt_rows']} superseded)"
            else:
                v = (ops.get("claim_latency_s") or {}).get("p95")
                path = "operations.claim_latency_s.p95"
                note = f"{ops['llm_calls']} calls\n{ops['http_requests']} HTTP"
            vals.append(v)
            if v is None:
                ax.text(i, 0, "N/A", ha="center", va="bottom", fontsize=8, color="#555555")
            else:
                ax.bar(i, v, color=COLORS[m], edgecolor="black", linewidth=0.5)
                ax.text(i, v, fmt.format(v) + "\n" + note, ha="center", va="bottom", fontsize=7)
            prov.append({"figure": "F3", "panel": title, "model": m, "value": v, "source_file": src,
                         "source_path": path, "run_filter": reps[m].get("run_filter"),
                         "attempt_rows": ops["attempt_rows"], "superseded_attempt_rows": ops["superseded_attempt_rows"],
                         "status_counts": ops["status_counts"], "http_status_counts": ops["http_status_counts"],
                         "code_commit": reps[m]["code_commit"]})
        top = max(v for v in vals if v is not None) or 1
        ax.set_ylim(0, top * 1.45)
        ax.set_xticks(range(len(MODELS)), [NAMES[m] for m in MODELS], fontsize=8)
        ax.set_title(title, fontsize=9)
        ax.grid(axis="y", alpha=0.3)
    fig.suptitle("F3 · Cost and latency (Phase 1, 207 claim evaluations per model)", fontsize=11)
    srcs = [f"inputs/{REPORTS[m]}" for m in MODELS]
    finish(fig, caption(cmp_, srcs), cmp_, figs / "F3_cost_latency_p95.png")

    # F4: criteria coverage — what Phase 1 measured, and what it did not (never filled in)
    crit = ["Quality\n(AUROC / agreement)", "False Entailment", "Error / invalid rate",
            "Stability\n(determinism)", "Cost / latency", "Chinese /\ncross-lingual"]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    fig.subplots_adjust(left=0.15, right=0.99, top=0.80, bottom=0.30)
    ax.set_xlim(0, len(crit))
    ax.set_ylim(0, len(MODELS))
    ax.invert_yaxis()
    for r, m in enumerate(MODELS):
        o = cmp_["own_valid"][m]
        st = reps[m]["operations"]["status_counts"]
        n_inv = st.get("invalid_output", 0) + st.get("error", 0)
        cells = [(f"AUROC {na(o['auroc'])}\nagree {na(o['gold_agreement']['rate'])}", "measured"),
                 (f"{o['false_entailment']['n']}/{o['false_entailment']['of']} = {na(o['false_entailment']['rate'])}",
                  "measured"),
                 (f"invalid+error {n_inv}/{reps[m]['operations']['claim_evaluations'] - st.get('skipped_no_source', 0)}",
                  "measured"),
                 ((f"3 runs: {det['identical_scores']}/{det['claims_ok_in_every_run']} identical\n"
                   "(separate note,\nnot compared)", "note") if m == "nemotron" else (nt_label, "untested")),
                 (f"${na(reps[m]['operations'].get('cost_usd'))} · P95 "
                  f"{na((reps[m]['operations'].get('claim_latency_s') or {}).get('p95'), '.1f')}s", "measured"),
                 (nt_label, "untested")]
        for c, (text, kind) in enumerate(cells):
            face = {"measured": "#FFFFFF", "note": "#EEF4FA", "untested": "#E6E6E6"}[kind]
            ax.add_patch(plt.Rectangle((c, r), 1, 1, facecolor=face, edgecolor="#999999"))
            ax.text(c + 0.5, r + 0.5, text, ha="center", va="center", fontsize=7,
                    color="#444444" if kind == "untested" else "black",
                    style="italic" if kind == "untested" else "normal")
            prov.append({"figure": "F4", "criterion": crit[c].replace("\n", " "), "model": m, "cell": text,
                         "kind": kind})
    ax.set_xticks([i + 0.5 for i in range(len(crit))], crit, fontsize=7.5)
    ax.xaxis.tick_top()
    ax.set_yticks([i + 0.5 for i in range(len(MODELS))], [NAMES[m] for m in MODELS], fontsize=8)
    for t, m in zip(ax.get_yticklabels(), MODELS):
        t.set_color(COLORS[m])
    ax.tick_params(length=0)
    fig.suptitle("F4 · Phase 1 coverage of the selection criteria (grey = not tested, never filled in)",
                 fontsize=10, y=0.98)
    finish(fig, caption(cmp_, [src_cmp] + srcs + ["inputs/report_nemotron_3runs.json"]), cmp_,
           figs / "F4_criteria_coverage.png")

    inputs = sorted((base / "inputs").glob("*.json"))
    outputs = sorted(figs.glob("*.png"))
    provenance = {
        "generator": "tools/make_pilot_figures.py",
        "generator_sha256": sha256(Path(__file__)),
        "matplotlib": matplotlib.__version__,
        "cjk_font": font,
        "api_calls": 0,
        "rules": ["null -> N/A gap, never 0", "skipped_no_source / invalid_output excluded, never scored",
                  "own-valid and common-valid shown separately", "fixed Okabe-Ito colours",
                  "untested criteria labelled, never filled in"],
        "colors": COLORS,
        "conditions": cmp_["conditions"], "same_condition": cmp_["same_condition"],
        "threshold": cmp_["threshold"], "n_common_valid": cmp_["n_common_valid"],
        "exclusions": {m: {"own_valid_excluded": cmp_["own_valid"][m]["excluded"],
                           "dropped_by_intersection": cmp_["common_valid"][m]["dropped_by_intersection"]}
                       for m in MODELS},
        "nemotron_3run_determinism": {k: det[k] for k in ("claims_ok_in_every_run", "identical_scores")}
        | {"note": "separate note only; not compared across models (Muse / Inkling: 1 run)"},
        "inputs": {str(p.relative_to(base)): sha256(p) for p in inputs},
        "figures": {str(p.relative_to(base)): sha256(p) for p in outputs},
        "values": prov,
    }
    (figs / "figures_provenance.json").write_text(json.dumps(provenance, indent=2, ensure_ascii=False) + "\n",
                                                  encoding="utf-8")
    return provenance


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=str(BASE))
    args = ap.parse_args()
    p = make(Path(args.base))
    print(f"wrote {len(p['figures'])} figures + figures_provenance.json ({len(p['values'])} values) "
          f"to {Path(args.base) / 'figures'}")


if __name__ == "__main__":
    main()
