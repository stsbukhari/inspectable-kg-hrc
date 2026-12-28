#!/usr/bin/env python3
"""EXPLORATORY (added after the runs, not in DESIGN.md): how many other terms' clean decisions
change when the LLM's deletions of true triples are applied to the clean graph.
python side_effects.py EDGES.tsv llm_qwen4b.json ..."""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import llm_inspect as L, kg_repair as K
base = L.load(sys.argv[1]); g = K.G(base, 1.0)
terms, clean = L.terms_seed0(base, g)
for p in sys.argv[2:]:
    d = json.load(open(p)); out = {}
    for part, recs in (("FA", d["fa"]), ("FB", [r for r in d["fb"] if not r.get("abstain")])):
        broke = 0; tot = 0
        for r in recs:
            dels = [tuple(rd["shown"][i]) for rd in r["rounds"] for i in rd["flag"] if not rd["inj"][i]]
            if not dels:
                continue
            g.reset()
            for e in dels: g.del_edge(*e)
            n = sum(1 for t in terms if t != r["q"] and K.decide(g, t)[0] != clean[t])
            tot += n; broke += n > 0
        out[part] = {"repairs": len(recs), "repairs_changing_other_clean_decisions": broke, "other_decisions_changed": tot}
    print(d["model"], json.dumps(out))
