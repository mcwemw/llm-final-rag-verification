"""tools/make_pilot_figures.py: read-only, null never drawn as 0, provenance traceable to the inputs."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

pytest.importorskip("matplotlib")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import make_pilot_figures as F  # noqa: E402

BASE = Path(__file__).resolve().parent.parent / "results" / "pilot_phase1"


def _copy(tmp_path):
    shutil.copytree(BASE / "inputs", tmp_path / "inputs")
    return tmp_path


def _get(doc, dotted):
    for k in dotted.split("."):
        doc = doc[k]
    return doc


def test_inputs_untouched_and_provenance_matches_every_value(tmp_path):
    base = _copy(tmp_path)
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (base / "inputs").iterdir()}
    prov = F.make(base)
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (base / "inputs").iterdir()}
    assert before == after                                              # read-only
    assert prov["api_calls"] == 0 and set(prov["inputs"]) == {f"inputs/{n}" for n in before}
    for v in prov["values"]:
        if v["figure"] in ("F1", "F2"):
            src = json.loads((base / v["source_file"]).read_text())
            view, model = v["source_path"].split(".")
            key = {"AUROC": "auroc", "Gold": "gold_agreement", "False Entailment": "false_entailment",
                   "False Unfaithful": "false_unfaithful"}
            k = next(val for name, val in key.items() if v["panel"].startswith(name))
            want = src[view][model][k]
            assert v["value"] == (want["rate"] if isinstance(want, dict) else want), v
            assert v["n_valid"] == src[view][model]["n_valid"]
        if v["figure"] == "F3":
            src = json.loads((base / v["source_file"]).read_text())[0]
            assert v["value"] == _get(src, v["source_path"]), v
    assert len({v["model"] for v in prov["values"]}) == 3


def test_null_is_na_gap_not_zero(tmp_path, monkeypatch):
    base = _copy(tmp_path)
    p = base / "inputs" / "phase1_compare_cited_span.json"
    c = json.loads(p.read_text())
    c["own_valid"]["muse"]["auroc"] = None
    p.write_text(json.dumps(c))
    bars = []
    real_bar = F.plt.Axes.bar
    monkeypatch.setattr(F.plt.Axes, "bar", lambda self, x, h, *a, **k: bars.append(h) or real_bar(self, x, h, *a, **k))
    prov = F.make(base)
    rec = [v for v in prov["values"] if v["figure"] == "F1" and v["panel"].startswith("AUROC")
           and v["view"] == "own_valid" and v["model"] == "muse"]
    assert rec[0]["value"] is None
    assert None not in bars and len([h for h in bars if h == 0]) == 1   # only Nemotron's real $0 cost


def test_colors_fixed_and_independent_of_input_order(tmp_path):
    base = _copy(tmp_path)
    p = base / "inputs" / "phase1_compare_cited_span.json"
    c = json.loads(p.read_text())
    for view in ("own_valid", "common_valid", "conditions"):
        c[view] = dict(reversed(list(c[view].items())))
    p.write_text(json.dumps(c))
    prov = F.make(base)
    assert prov["colors"] == {"nemotron": "#0072B2", "inkling": "#E69F00", "muse": "#009E73"}
    assert [v["model"] for v in prov["values"] if v["figure"] == "F1"][:3] == ["nemotron", "inkling", "muse"]


def test_rerun_is_byte_identical(tmp_path):
    base = _copy(tmp_path)
    a = F.make(base)["figures"]
    b = F.make(base)["figures"]
    assert a == b


def test_committed_figures_match_committed_provenance():
    prov = json.loads((BASE / "figures" / "figures_provenance.json").read_text())
    for rel, digest in {**prov["inputs"], **prov["figures"]}.items():
        assert hashlib.sha256((BASE / rel).read_bytes()).hexdigest() == digest, rel
