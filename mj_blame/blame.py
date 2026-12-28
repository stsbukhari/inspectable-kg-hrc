#!/usr/bin/env python3
"""Stage-5 blame test in MuJoCo (design: DESIGN.md).
python blame.py EDGES.tsv --seed 0 --n 400 --out results_seed0.jsonl"""
import argparse, json, random, sys, os, time, zlib, copy
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "kg_repair"))
import kg_repair as K
import scene
from robot import Robot

FAULTS = ["N", "G", "P", "GP"]
PKINDS = ["offset", "yaw", "moved", "friction", "mass"]
POLICIES = ["NONE", "GRASP_ONLY", "EVIDENCE", "EVIDENCE_IMP"]
MAX_REC = 3

def load(edges):
    adj = defaultdict(set)
    with open(edges, encoding="utf8") as f:
        for line in f:
            h, r, t, w = line.rstrip("\n").split("\t")
            if h != t:
                adj[h].add(t); adj[t].add(h)
    return {k: frozenset(v) for k, v in adj.items()}

def terms_for_seed(base, seed, nterms=400):
    g = K.G(base, 1.0); rng = random.Random(seed)
    pool = set()
    for c in K.CLASSES:
        pool |= {m for m in base.get(c, ()) if 5 <= len(base.get(m, ())) <= 500}
    pool -= set(K.CLASSES); pool = sorted(pool)
    sample = rng.sample(pool, min(nterms, len(pool)))
    terms = [t for t in K.APPENDIX if t in base] + [t for t in sample if t not in K.APPENDIX]
    clean = K.all_decisions(g, terms)
    return g, [t for t in terms if clean[t] is not None], clean

def inject_fa(g, q, c, rng):
    cp = rng.choice([x for x in K.CLASSES if x != c])
    cand = sorted(g.N(cp) - g.N(q) - set(K.CLASSES) - {q}); rng.shuffle(cand)
    inj = set()
    for m in cand[:50]:
        g.add_edge(q, m); inj.add(K.norm((q, m)))
        if K.decide(g, q)[0] == cp:
            return inj, True
    return inj, False

def run_policy(r, policy, ep, g, q, clean_c, injected, rng):
    """One episode under one stage-5 policy. Returns a record."""
    imp = policy == "EVIDENCE_IMP"
    r.reset(ep["placement"], ep["physics"])
    if ep["moved"] is not None:            # object moved after perception
        o, dx, dy = ep["moved"]; r.shift(o, dx, dy)
    d = K.decide(g, q)[0]
    rec = {"policy": policy, "attempts": 0, "blames": [], "edits": 0, "true_deleted": 0,
           "success": False, "abstain": False}
    if d is None:
        rec["abstain"] = True; return rec
    obj = scene.CLASS2OBJ[d]; first_obj = obj
    # perceived pose of the first target carries the perception fault
    p_true, yaw_true = ep["true_pose"][obj]
    perceived = (p_true + ep["p_off"], yaw_true + ep["yaw_off"]) if ep["perc_fault"] else (p_true, yaw_true)
    slow = False; rec_n = 0
    while True:
        held = r.pick(obj, perceived[0], perceived[1], slow=slow); rec["attempts"] += 1
        right = scene.OBJECTS[obj][0] == clean_c
        if held:
            accept = (right and not (imp and rng.random() < 0.05)) or ((not right) and imp and rng.random() < 0.1)
        else:
            accept = False
        if held and accept:
            rec["success"] = right; rec["final_obj"] = obj; return rec
        if policy == "NONE" or rec_n >= MAX_REC:
            rec["final_obj"] = obj if held else None; return rec
        rec_n += 1
        blame = "grasp" if (policy == "GRASP_ONLY" or not held) else "grounding"
        rec["blames"].append({"blame": blame, "held": held, "obj": obj})
        if held:
            home_xy = ep["placement"][obj][:2]
            r.place_back(obj, home_xy)
        else:
            r.release_home()
        if blame == "grounding":
            miss, fa = (0.2, 0.1) if imp else (0.0, 0.0)
            ok, ed, harm = K.repair(g, q, clean_c, injected, "con", rng, miss=miss, false_alarm=fa)
            rec["edits"] += ed; rec["true_deleted"] += harm
            d = K.decide(g, q)[0]
            if d is None:
                rec["abstain"] = True; return rec
            obj = scene.CLASS2OBJ[d]
            p, y = r.obj_pose(obj); perceived = (p, y); slow = False
        else:  # stage 6 adjusted plan: re-perceive, slow
            p, y = r.obj_pose(obj); perceived = (p, y); slow = True

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edges"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--n", type=int, default=400); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    t0 = time.time(); base = load(a.edges)
    g, terms, clean = terms_for_seed(base, a.seed)
    print("graph+terms", len(terms), round(time.time() - t0), "s", flush=True)
    r = Robot()
    done = set()
    if os.path.exists(a.out):
        for line in open(a.out):
            done.add(json.loads(line)["i"])
    out = open(a.out, "a")
    for i in range(a.n):
        if i in done: continue
        er = np.random.default_rng([a.seed, i]); pr = random.Random(a.seed * 100003 + i)
        fault = FAULTS[i % 4]; q = terms[i % len(terms)]; c = clean[q]
        names = list(scene.OBJECTS); pos = list(scene.POSITIONS); er.shuffle(pos)
        placement = {n: (pos[k][0], pos[k][1], float(er.uniform(-0.3, 0.3))) for k, n in enumerate(names)}
        # grounding fault
        g.reset(); injected, flipped = set(), None
        if fault in ("G", "GP"):
            injected, flipped = inject_fa(g, q, c, pr)
        d0 = K.decide(g, q)[0]
        target = scene.CLASS2OBJ[d0] if d0 else None
        pk = PKINDS[(i // 4) % 5] if fault in ("P", "GP") else None
        ep = {"placement": placement, "physics": None, "moved": None, "perc_fault": False,
              "p_off": np.zeros(3), "yaw_off": 0.0}
        if pk == "offset":
            ang = er.uniform(0, 2 * np.pi); dd = er.uniform(0.015, 0.035)
            ep["perc_fault"] = True; ep["p_off"] = np.array([dd * np.cos(ang), dd * np.sin(ang), 0])
        elif pk == "yaw":
            ep["perc_fault"] = True; ep["yaw_off"] = float(er.choice([-1, 1]) * er.uniform(np.pi / 6, np.pi / 3))
        elif pk == "moved" and target:
            ang = er.uniform(0, 2 * np.pi); dd = er.uniform(0.04, 0.06)
            ep["moved"] = (target, dd * np.cos(ang), dd * np.sin(ang))
        elif pk in ("friction", "mass") and target:
            ep["physics"] = (target, pk, 0.2 if pk == "friction" else 4.0)
        r.reset(placement, ep["physics"])
        ep["true_pose"] = {n: r.obj_pose(n) for n in names}   # perception before any move
        snap = ({k: set(v) for k, v in g.add.items()}, {k: set(v) for k, v in g.dele.items()})
        recs = []
        for pol in POLICIES:
            g.add = defaultdict(set, {k: set(v) for k, v in snap[0].items()})
            g.dele = defaultdict(set, {k: set(v) for k, v in snap[1].items()})
            rr = random.Random(a.seed * 7919 + i * 31 + POLICIES.index(pol))
            recs.append(run_policy(r, pol, ep, g, q, c, set(injected), rr))
        row = {"i": i, "seed": a.seed, "fault": fault, "pkind": pk, "q": q, "clean": c,
               "faulted_decision": d0, "flipped": flipped, "n_inj": len(injected), "recs": recs}
        out.write(json.dumps(row) + "\n"); out.flush()
        if i % 20 == 0:
            print(i, round(time.time() - t0), "s", flush=True)

if __name__ == "__main__":
    main()
