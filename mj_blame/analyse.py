#!/usr/bin/env python3
"""Summarise blame.py results against the pre-registered criteria. python analyse.py results/*.jsonl"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kg_repair"))
from kg_repair import wilson, mcnemar
rows = [json.loads(l) for f in sys.argv[1:] for l in open(f)]
P = ["NONE", "GRASP_ONLY", "EVIDENCE", "EVIDENCE_IMP"]
def rec(r, p): return r["recs"][P.index(p)]
out = {"episodes": len(rows)}
noflip = [r for r in rows if r["fault"] in ("G", "GP") and not r["flipped"]]
out["G_GP_not_flipped_excluded"] = len(noflip)
use = [r for r in rows if not (r["fault"] in ("G", "GP") and not r["flipped"])]
lines = []
for f in ["N", "G", "P", "GP"]:
    rs = [r for r in use if r["fault"] == f]
    d = {"n": len(rs)}
    for p in P:
        s = [rec(r, p)["success"] for r in rs]
        d[p] = {"success": wilson(sum(s), len(s)), "k": sum(s),
                "attempts_mean": round(sum(rec(r, p)["attempts"] for r in rs) / max(1, len(rs)), 2)}
    a = [rec(r, "EVIDENCE")["success"] for r in rs]; b = [rec(r, "GRASP_ONLY")["success"] for r in rs]
    d["mcnemar_EVIDENCE_vs_GRASP_ONLY"] = mcnemar(a, b)
    # first-blame accuracy
    for p in ["GRASP_ONLY", "EVIDENCE", "EVIDENCE_IMP"]:
        fb = [rec(r, p)["blames"][0]["blame"] for r in rs if rec(r, p)["blames"]]
        if f == "N": ok = None
        else:
            truth = {"G": {"grounding"}, "P": {"grasp"}, "GP": {"grounding", "grasp"}}[f]
            ok = sum(1 for x in fb if x in truth)
        d[p]["first_blame"] = {"n": len(fb), "correct": ok,
                               "acc": wilson(ok, len(fb)) if ok is not None else None,
                               "grasp": fb.count("grasp"), "grounding": fb.count("grounding")}
    d["EVIDENCE_IMP"]["true_triples_deleted_eps"] = sum(1 for r in rs if rec(r, "EVIDENCE_IMP")["true_deleted"] > 0)
    d["EVIDENCE"]["edits_mean_when_repaired"] = round(
        sum(rec(r, "EVIDENCE")["edits"] for r in rs) / max(1, sum(1 for r in rs if rec(r, "EVIDENCE")["edits"])), 2)
    out[f] = d
# physics sub-kinds
pk = {}
for k in ["offset", "yaw", "moved", "friction", "mass"]:
    rs = [r for r in use if r["fault"] == "P" and r["pkind"] == k]
    pk[k] = {"n": len(rs), "first_attempt_fail": sum(1 for r in rs if not rec(r, "NONE")["success"]),
             **{p: sum(rec(r, p)["success"] for r in rs) for p in P}}
out["P_by_kind"] = pk
# criteria
G, Pp = out["G"], out["P"]
crit = {
 "EVIDENCE first blame >=90% on G": G["EVIDENCE"]["first_blame"]["acc"],
 "EVIDENCE first blame >=90% on P": Pp["EVIDENCE"]["first_blame"]["acc"],
 "G: EVIDENCE - GRASP_ONLY success >=30 pts, p<.05": (round(100 * (G["EVIDENCE"]["k"] - G["GRASP_ONLY"]["k"]) / G["n"], 1), G["mcnemar_EVIDENCE_vs_GRASP_ONLY"]),
 "P: EVIDENCE not >2 pts below GRASP_ONLY": round(100 * (Pp["EVIDENCE"]["k"] - Pp["GRASP_ONLY"]["k"]) / Pp["n"], 1),
}
out["criteria"] = crit
print(json.dumps(out, indent=1))
