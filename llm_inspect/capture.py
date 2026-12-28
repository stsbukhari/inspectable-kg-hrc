"""Replay kg_repair.py (seed 0) with its own code and capture the faulted graphs for the
LLM-inspector test: for F-A, each flipped term's injected edges; for F-B, each batch's
injected edges. python capture.py EDGES.tsv cases_seed0.json"""
import sys, os, json, copy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kg_repair"))
import kg_repair as K

state = {"phase": "FA", "g": None, "fa": [], "fb": [], "seen": set()}
_init = K.G.__init__
def init(self, *a, **k):
    _init(self, *a, **k); state["g"] = self
K.G.__init__ = init

_repair = K.repair
def repair(g, q, clean_c, injected, kind, rng, miss=0.0, false_alarm=0.0, rounds=K.R):
    if state["phase"] == "FA" and kind == "con" and miss == 0.0 and q not in state["seen"]:
        state["seen"].add(q)
        state["fa"].append({"q": q, "clean": clean_c, "injected": sorted(map(list, injected))})
    return _repair(g, q, clean_c, injected, kind, rng, miss, false_alarm, rounds)
K.repair = repair

_summ = K.summarise_local
def summ(*a, **k):
    state["phase"] = "FC"; return _summ(*a, **k)
K.summarise_local = summ

_auroc = K.auroc
def auroc(pos, neg):
    g = state["g"]
    # injected edges of this batch = all added edges (F-B adds only), stored as (m, class)
    inj = sorted({tuple(sorted((a, b))) for a, s in g.add.items() for b in s})
    state["fb"].append({"injected": [list(e) for e in inj]})
    return _auroc(pos, neg)
K.auroc = auroc

out = sys.argv.pop(2)
sys.argv = [sys.argv[0], sys.argv[1], "--seed", "0"]
K.main()
json.dump({"fa": state["fa"], "fb": state["fb"]}, open(out, "w"))
print("captured", len(state["fa"]), "F-A cases,", len(state["fb"]), "F-B batches")
