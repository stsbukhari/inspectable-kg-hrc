#!/usr/bin/env python3
"""Summarise llm_inspect results: python analyse.py llm_qwen4b.json [more.json]"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kg_repair"))
from kg_repair import wilson

def summ(recs):
    recs = [r for r in recs if not r.get("abstain")]
    inj_f = inj_n = true_f = true_n = unparse = calls = 0
    for r in recs:
        for k, rd in enumerate(r["rounds"]):
            calls += 1; unparse += not rd["parseable"]
            if k == 0:
                for i, isinj in enumerate(rd["inj"]):
                    fl = i in rd["flag"]
                    if isinj: inj_n += 1; inj_f += fl
                    else: true_n += 1; true_f += fl
    n = len(recs)
    return {"n": n, "catch_first_round": wilson(inj_f, inj_n), "shown_inserted": inj_n,
            "false_alarm_first_round": wilson(true_f, true_n), "shown_true": true_n,
            "restored": wilson(sum(r["restored"] for r in recs), n),
            "repairs_deleting_true": wilson(sum(r["harm"] > 0 for r in recs), n),
            "restored_without_harm": wilson(sum(r["restored"] and r["harm"] == 0 for r in recs), n),
            "mean_true_deleted": round(sum(r["harm"] for r in recs) / max(1, n), 2),
            "calls": calls, "unparseable": unparse}

out = {}
for p in sys.argv[1:]:
    d = json.load(open(p))
    o = {"FA": summ(d["fa"])}
    for b in (100, 400):
        o[f"FB{b}"] = summ([r for r in d["fb"] if r["b"] == b])
    o["criterion_met"] = o["FA"]["restored"][0] >= 0.8 and o["FA"]["repairs_deleting_true"][0] < 0.2
    out[d["model"]] = o
print(json.dumps(out, indent=1))
