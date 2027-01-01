#!/usr/bin/env python3
"""Time scoring plus contrastive explanation per term with the graph in memory (seed-0 terms).
python timing.py ../data/en_edges.tsv   (retrieval from a graph store is not included)"""
import sys, os, time, statistics
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "llm_inspect"))
import kg_repair as K, llm_inspect as L
base = L.load(sys.argv[1]); g = K.G(base, 1.0)
terms, _ = L.terms_seed0(base, g)
ms = []
for t in terms:
    t0 = time.perf_counter(); d, s = K.decide(g, t); K.explain(g, t, d, s, "con", None)
    ms.append((time.perf_counter() - t0) * 1000)
ms.sort()
print(f"{len(ms)} terms: median {statistics.median(ms):.3f} ms, 95th {ms[int(.95*len(ms))]:.3f} ms, max {ms[-1]:.3f} ms")
