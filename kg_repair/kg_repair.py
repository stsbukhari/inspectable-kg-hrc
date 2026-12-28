#!/usr/bin/env python3
"""Fault injection and repair of Jaccard affordance grounding (design: DESIGN.md).
python kg_repair.py EDGES.tsv --seed 0 --out results_seed0.json"""
import argparse, json, random, statistics, sys, time, zlib
from collections import defaultdict

CLASSES = ["drink", "clean", "read", "play", "eat", "wear", "write", "call"]
APPENDIX = ["write", "thirst", "play", "call", "mobile_phone", "mobile", "read", "dirty",
            "game", "hungry", "watch", "cellphone", "thirsty", "eat"]
K, R = 5, 5

class G:
    def __init__(self, base, wmed):
        self.base, self.add, self.dele, self.wmed = base, defaultdict(set), defaultdict(set), wmed
    def N(self, x):
        s = self.base.get(x, frozenset())
        a, d = self.add.get(x), self.dele.get(x)
        if a or d:
            s = (s | (a or set())) - (d or set())
        return s
    def add_edge(self, a, b):
        if b in self.dele[a]:
            self.dele[a].discard(b); self.dele[b].discard(a)
        else:
            self.add[a].add(b); self.add[b].add(a)
    def del_edge(self, a, b):
        if b in self.add[a]:
            self.add[a].discard(b); self.add[b].discard(a)
        else:
            self.dele[a].add(b); self.dele[b].add(a)
    def reset(self):
        self.add.clear(); self.dele.clear()

def scores(g, q):
    nq = g.N(q)
    out = []
    for c in CLASSES:
        nc = g.N(c)
        i = len(nq & nc)
        u = len(nq) + len(nc) - i
        out.append(i / u if u else 0.0)
    return out

def decide(g, q):
    s = scores(g, q)
    best = max(range(8), key=lambda i: (s[i], -i))
    if s[best] == 0:
        return None, s
    return CLASSES[best], s

def runner_up(s, c):
    i = CLASSES.index(c)
    rest = [j for j in range(8) if j != i]
    return CLASSES[max(rest, key=lambda j: (s[j], -j))]

def margin(s):
    a = sorted(s, reverse=True)
    return (a[0] - a[1]) / a[0] if a[0] > 0 else 0.0

def norm(e):
    return tuple(sorted(e))

def explain(g, q, c, s, kind, rng, k=None):
    K_ = K if k is None else k
    shared = g.N(q) & g.N(c)
    if kind == "nbr":
        nb = sorted(g.N(q)); rng.shuffle(nb)
        return [norm((q, m)) for m in nb[:K_]]
    if kind == "rand":
        edges = [norm((q, m)) for m in shared] + [norm((m, c)) for m in shared]
        edges.sort(); rng.shuffle(edges)
        return edges[:K_]
    if kind == "con":
        c2 = runner_up(s, c)
        cand = shared - g.N(c2)
        if not cand:
            cand = shared
    else:  # shared
        cand = shared
    ms = sorted(cand, key=lambda m: (len(g.N(m)), m))
    out = []
    for m in ms:
        for e in (norm((q, m)), norm((m, c))):
            if len(out) < K_:
                out.append(e)
        if len(out) >= K_:
            break
    return out

def all_decisions(g, terms):
    return {t: decide(g, t)[0] for t in terms}

def repair(g, q, clean_c, injected, kind, rng, miss=0.0, false_alarm=0.0, rounds=R):
    """Oracle-style inspector deletes shown injected edges. Returns (restored, edits, harmful_edits)."""
    edits, harm = 0, 0
    for _ in range(rounds):
        d, s = decide(g, q)
        if d == clean_c:
            return True, edits, harm
        if d is None:
            break
        shown = explain(g, q, d, s, kind, rng)
        acted = False
        for e in shown:
            if e in injected:
                if rng.random() >= miss:
                    g.del_edge(*e); injected.discard(e); edits += 1; acted = True
            elif false_alarm and rng.random() < false_alarm:
                g.del_edge(*e); edits += 1; harm += 1; acted = True
        if not acted:
            break
    return decide(g, q)[0] == clean_c, edits, harm

def wilson(k, n, z=1.96):
    if n == 0:
        return (None, None, None)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return (round(p, 3), round(c - h, 3), round(c + h, 3))

def mcnemar(a, b):
    """exact two-sided on paired booleans"""
    from math import comb
    n01 = sum(1 for x, y in zip(a, b) if x and not y)
    n10 = sum(1 for x, y in zip(a, b) if y and not x)
    n = n01 + n10
    if n == 0:
        return n01, n10, 1.0
    k = min(n01, n10)
    p = sum(comb(n, i) for i in range(0, k + 1)) / 2 ** n * 2
    return n01, n10, min(1.0, p)

def auroc(pos, neg):
    if not pos or not neg:
        return None
    w = 0.0
    for p in pos:
        for n in neg:
            w += 1.0 if p > n else 0.5 if p == n else 0.0
    return w / (len(pos) * len(neg))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edges"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--nterms", type=int, default=400); ap.add_argument("--out")
    ap.add_argument("--batches", type=int, default=5)
    a = ap.parse_args()
    t0 = time.time()
    adj = defaultdict(set)
    with open(a.edges, encoding="utf8") as f:
        for line in f:
            h, r, t, w = line.rstrip("\n").split("\t")
            if h != t:
                adj[h].add(t); adj[t].add(h)
    base = {k: frozenset(v) for k, v in adj.items()}
    del adj
    print("graph", len(base), "nodes", round(time.time() - t0), "s", flush=True)
    g = G(base, 1.0)
    rng = random.Random(a.seed)
    pool = set()
    for c in CLASSES:
        pool |= {m for m in base.get(c, ()) if 5 <= len(base.get(m, ())) <= 500}
    pool -= set(CLASSES)
    pool = sorted(pool)
    sample = rng.sample(pool, min(a.nterms, len(pool)))
    terms = [t for t in APPENDIX if t in base] + [t for t in sample if t not in APPENDIX]
    clean = all_decisions(g, terms)
    terms = [t for t in terms if clean[t] is not None]
    clean_s = {t: decide(g, t)[1] for t in terms}
    res = {"seed": a.seed, "n_terms": len(terms), "pool": len(pool),
           "clean_class_counts": {c: sum(1 for t in terms if clean[t] == c) for c in CLASSES},
           "appendix_clean": {t: clean[t] for t in APPENDIX if t in clean}}
    print("terms", len(terms), res["clean_class_counts"], flush=True)
    KINDS = ["con", "shared", "rand", "nbr"]

    # ---------- F-A ----------
    fa = []
    for q in terms:
        c = clean[q]
        cp = rng.choice([x for x in CLASSES if x != c])
        g.reset()
        cand = sorted(g.N(cp) - g.N(q) - set(CLASSES) - {q}); rng.shuffle(cand)
        injected = set(); flipped = False
        for m in cand[:50]:
            g.add_edge(q, m); injected.add(norm((q, m)))
            if decide(g, q)[0] == cp:
                flipped = True; break
        rec = {"q": q, "c": c, "cp": cp, "n_inj": len(injected), "flipped": flipped}
        if flipped:
            d, s = decide(g, q)
            for kind in KINDS:
                shown = explain(g, q, d, s, kind, random.Random(a.seed * 7919 + zlib.crc32(q.encode()) % 1000))
                rec["hit_" + kind] = any(e in injected for e in shown)
            # exploratory (added 27 Dec, not pre-registered): share of shared neighbours that are injected
            shared_now = g.N(q) & g.N(d)
            rec["inj_share"] = len({m for m in shared_now if norm((q, m)) in injected}) / max(1, len(shared_now))
            rec["hit10_con"] = any(e in injected for e in explain(g, q, d, s, "con", None, k=10))
            snap_add = {k: set(v) for k, v in g.add.items()}; snap_del = {k: set(v) for k, v in g.dele.items()}
            before = all_decisions(g, terms) if False else None
            for kind in ["con", "nbr"]:
                g.add = defaultdict(set, {k: set(v) for k, v in snap_add.items()}); g.dele = defaultdict(set, {k: set(v) for k, v in snap_del.items()})
                ok, ed, _ = repair(g, q, c, set(injected), kind, random.Random(a.seed * 1000003 + zlib.crc32(q.encode()) + 1))
                rec["restore_" + kind] = ok; rec["edits_" + kind] = ed
            g.add = defaultdict(set, {k: set(v) for k, v in snap_add.items()}); g.dele = defaultdict(set, {k: set(v) for k, v in snap_del.items()})
            ok, ed, hm = repair(g, q, c, set(injected), "con", random.Random(a.seed * 1000003 + zlib.crc32(q.encode()) + 2), miss=0.2, false_alarm=0.1)
            rec["restore_con_imperfect"] = ok; rec["harm_con_imperfect"] = hm
            # R-rand: delete as many random edges of q as the oracle (con) used, at least 1
            g.add = defaultdict(set, {k: set(v) for k, v in snap_add.items()}); g.dele = defaultdict(set, {k: set(v) for k, v in snap_del.items()})
            nb = sorted(g.N(q)); rr = random.Random(a.seed * 1000003 + zlib.crc32(q.encode()) + 3); rr.shuffle(nb)
            for m in nb[:max(1, rec["edits_con"])]:
                g.del_edge(q, m)
            rec["restore_randdel"] = decide(g, q)[0] == c
        fa.append(rec)
    g.reset()
    res["FA"] = summarise_local(fa, KINDS)
    print("FA", json.dumps(res["FA"]), flush=True)

    # ---------- F-C ----------
    fc = []
    for q in terms:
        c = clean[q]
        g.reset()
        sh = sorted(g.N(q) & g.N(c)); rng.shuffle(sh)
        n = 0; flipped = False
        for m in sh:
            g.del_edge(q, m); n += 1
            if decide(g, q)[0] != c:
                flipped = True; break
        rec = {"q": q, "n_del": n, "flipped": flipped, "frac_support_removed": n / max(1, len(sh))}
        if flipped:
            d, s = decide(g, q)
            rec["new"] = d
        fc.append(rec)
    g.reset()
    fl = [r for r in fc if r["flipped"]]
    res["FC"] = {"n": len(fc), "flipped": len(fl),
                 "median_deletions_to_flip": statistics.median([r["n_del"] for r in fl]) if fl else None,
                 "median_frac_support_removed": round(statistics.median([r["frac_support_removed"] for r in fl]), 3) if fl else None,
                 "to_abstain": sum(1 for r in fl if r.get("new") is None),
                 "note": "deleted edges cannot appear in any explanation; only the margin can flag them (not scored, see design)"}
    print("FC", json.dumps(res["FC"]), flush=True)

    # ---------- F-B ----------
    fb = []
    for b in (100, 400):
        for bi in range(a.batches):
            g.reset()
            cp = CLASSES[(bi + (0 if b == 100 else 3)) % 8]
            others = [t for t in terms if clean[t] != cp]
            u = set()
            for t in others:
                u |= g.N(t)
            u -= set(CLASSES); u -= g.N(cp)
            u = sorted(u); rng.shuffle(u)
            injected = set()
            for m in u[:b]:
                g.add_edge(cp, m); injected.add(norm((m, cp)))
            faulted = all_decisions(g, terms)
            broken = [t for t in terms if faulted[t] != clean[t]]
            rec = {"b": b, "cp": cp, "broken": len(broken), "n_terms": len(terms)}
            # Q4 margin AUROC: broken (faulted margins) vs same terms clean margins
            pos = [1 - margin(decide(g, t)[1]) for t in broken]
            neg = [1 - margin(clean_s[t]) for t in broken]
            rec["auroc_margin"] = auroc(pos, neg)
            # Q1 hit for each broken term
            hits = {k: 0 for k in KINDS}
            hits10 = 0  # exploratory (27 Dec): E-con with 10 triples
            for t in broken:
                d, s = decide(g, t)
                if d is None:
                    continue
                for kind in KINDS:
                    shown = explain(g, t, d, s, kind, random.Random(a.seed * 31 + zlib.crc32(t.encode()) % 1000))
                    hits[kind] += any(e in injected for e in shown)
                hits10 += any(e in injected for e in explain(g, t, d, s, "con", None, k=10))
            rec["hits"] = hits
            rec["hits10_con"] = hits10
            # Q2/Q3: repair the first reported broken term (random order) with con oracle, then
            # count how many other broken terms were fixed too (propagation) and harm.
            order = broken[:]; rng.shuffle(order)
            reps = []
            snap_add = {k: set(v) for k, v in g.add.items()}; snap_del = {k: set(v) for k, v in g.dele.items()}
            for q in order[:10]:
                g.add = defaultdict(set, {k: set(v) for k, v in snap_add.items()}); g.dele = defaultdict(set, {k: set(v) for k, v in snap_del.items()})
                inj = set(injected)
                ok, ed, _ = repair(g, q, clean[q], inj, "con", random.Random(a.seed * 1000003 + zlib.crc32(q.encode()) + 5))
                after = all_decisions(g, terms)
                prop = sum(1 for t in broken if t != q and after[t] == clean[t])
                harm = sum(1 for t in terms if faulted[t] == clean[t] and after[t] != clean[t])
                reps.append({"q": q, "restored": ok, "edits": ed, "propagated": prop, "harm": harm})
            rec["repairs"] = reps
            # sequential: keep repairing reported terms until none broken or 50 reports
            g.add = defaultdict(set, {k: set(v) for k, v in snap_add.items()}); g.dele = defaultdict(set, {k: set(v) for k, v in snap_del.items()})
            inj = set(injected); reports = 0; edits = 0
            cur = all_decisions(g, terms)
            while reports < 50:
                br = [t for t in terms if cur[t] != clean[t]]
                if not br:
                    break
                q = rng.choice(br); reports += 1
                _, ed, _ = repair(g, q, clean[q], inj, "con", random.Random(a.seed + 6 + reports))
                edits += ed
                cur = all_decisions(g, terms)
            rec["sequential"] = {"reports": reports, "edits": edits,
                                 "still_broken": sum(1 for t in terms if cur[t] != clean[t]),
                                 "override_reports_needed": len(broken)}
            fb.append(rec)
            print("FB", b, cp, rec["broken"], rec["hits"], rec["sequential"], flush=True)
    g.reset()
    res["FB"] = fb
    res["runtime_s"] = round(time.time() - t0)
    res["fa_records"] = fa
    if a.out:
        json.dump(res, open(a.out, "w"), indent=1)
    print("done", res["runtime_s"], "s")

def summarise_local(fa, kinds):
    fl = [r for r in fa if r["flipped"]]
    out = {"n": len(fa), "flipped": len(fl),
           "median_inj_to_flip": statistics.median([r["n_inj"] for r in fl]) if fl else None}
    for k in kinds:
        out["hit@5_" + k] = wilson(sum(r["hit_" + k] for r in fl), len(fl))
    for k in kinds[1:]:
        out["mcnemar_con_vs_" + k] = mcnemar([r["hit_con"] for r in fl], [r["hit_" + k] for r in fl])
    for k in ["con", "nbr"]:
        out["restore_" + k] = wilson(sum(r["restore_" + k] for r in fl), len(fl))
        out["mean_edits_" + k] = round(statistics.mean([r["edits_" + k] for r in fl]), 2) if fl else None
    out["restore_con_imperfect"] = wilson(sum(r["restore_con_imperfect"] for r in fl), len(fl))
    out["repairs_with_harm_imperfect"] = wilson(sum(1 for r in fl if r["harm_con_imperfect"] > 0), len(fl))
    out["restore_randdel"] = wilson(sum(r["restore_randdel"] for r in fl), len(fl))
    return out

if __name__ == "__main__":
    main()
