#!/usr/bin/env python3
"""LLM as inspector of shown triples (design: DESIGN.md, sha256 in DESIGN.sha256).
Needs a llama.cpp server (llama-server -m MODEL --port 8080) and cases from capture.py.
python llm_inspect.py EDGES.tsv cases_seed0.json --model-name qwen3.5-4b --out llm_qwen4b.json"""
import argparse, json, os, random, re, sys, time, urllib.request
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "kg_repair"))
import kg_repair as K

SYSTEM = ("You check a service robot's common-sense knowledge graph. Each link says two concepts "
          "are related. Some links may be wrong (false or nonsensical). Answer only with the numbers "
          "of the wrong links separated by commas, or \"none\".")

def pretty(x):
    return x.replace("_", " ")

def prompt(q, c, shown):
    lines = "\n".join(f"{i+1}. {pretty(a)} -- {pretty(b)}" for i, (a, b) in enumerate(shown))
    return (f"The robot decided that \"{pretty(q)}\" calls for something to {c}. It supports the decision "
            f"with these links:\n{lines}\nWhich links are wrong?")

class LLM:
    def __init__(self, url, cache_path):
        self.url, self.cache_path = url, cache_path
        self.cache = json.load(open(cache_path)) if os.path.exists(cache_path) else {}
        self.calls = 0; self.secs = 0.0
    def ask(self, q, c, shown):
        u = prompt(q, c, shown)
        if u in self.cache:
            return self.cache[u]
        body = {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": u}],
                "temperature": 0, "top_k": 1, "seed": 0, "max_tokens": 60,
                "chat_template_kwargs": {"enable_thinking": False}}
        req = urllib.request.Request(self.url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        t = time.time()
        r = json.load(urllib.request.urlopen(req, timeout=600))
        self.secs += time.time() - t; self.calls += 1
        txt = r["choices"][0]["message"]["content"]
        self.cache[u] = txt
        if self.calls % 20 == 0:
            self.save()
        return txt
    def save(self):
        json.dump(self.cache, open(self.cache_path, "w"))

def parse(txt, k):
    """indices 1..k found in the answer; returns (set of 0-based, parseable)"""
    t = txt.strip().lower()
    nums = [int(x) for x in re.findall(r"\b(\d+)\b", t)]
    ok = [n - 1 for n in nums if 1 <= n <= k]
    parseable = bool(ok) or "none" in t
    return set(ok), parseable

def llm_repair(g, q, clean_c, injected, llm, rounds=K.R):
    rec = {"rounds": [], "edits": 0, "harm": 0}
    for _ in range(rounds):
        d, s = K.decide(g, q)
        if d == clean_c or d is None:
            break
        shown = K.explain(g, q, d, s, "con", None)
        txt = llm.ask(q, d, shown)
        flag, okp = parse(txt, len(shown))
        rr = {"shown": shown, "inj": [e in injected for e in shown], "flag": sorted(flag),
              "answer": txt, "parseable": okp}
        rec["rounds"].append(rr)
        if not flag:
            break
        for i in flag:
            e = shown[i]
            g.del_edge(*e); rec["edits"] += 1
            if e in injected:
                injected.discard(e)
            else:
                rec["harm"] += 1
    rec["restored"] = K.decide(g, q)[0] == clean_c
    return rec

def load(edges):
    adj = defaultdict(set)
    with open(edges, encoding="utf8") as f:
        for line in f:
            h, r, t, w = line.rstrip("\n").split("\t")
            if h != t:
                adj[h].add(t); adj[t].add(h)
    return {k: frozenset(v) for k, v in adj.items()}

def terms_seed0(base, g):
    rng = random.Random(0)  # same first draw as kg_repair.main
    pool = set()
    for c in K.CLASSES:
        pool |= {m for m in base.get(c, ()) if 5 <= len(base.get(m, ())) <= 500}
    pool -= set(K.CLASSES); pool = sorted(pool)
    sample = rng.sample(pool, min(400, len(pool)))
    terms = [t for t in K.APPENDIX if t in base] + [t for t in sample if t not in K.APPENDIX]
    clean = K.all_decisions(g, terms)
    return [t for t in terms if clean[t] is not None], clean

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edges"); ap.add_argument("cases")
    ap.add_argument("--url", default="http://127.0.0.1:8080/v1/chat/completions")
    ap.add_argument("--model-name", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0, help="timing check only: first N F-A cases")
    a = ap.parse_args()
    base = load(a.edges); g = K.G(base, 1.0)
    cases = json.load(open(a.cases))
    llm = LLM(a.url, a.out + ".cache.json")
    res = {"model": a.model_name, "design_sha256": open(os.path.join(HERE, "DESIGN.sha256")).read().split()[0],
           "fa": [], "fb": []}
    fa = cases["fa"][:a.limit] if a.limit else cases["fa"]
    for i, cs in enumerate(fa):
        g.reset()
        inj = {tuple(e) for e in cs["injected"]}
        for e in inj:
            g.add_edge(*e)
        r = llm_repair(g, cs["q"], cs["clean"], set(inj), llm)
        r["q"] = cs["q"]; res["fa"].append(r)
        if i % 25 == 0:
            print("FA", i, len(fa), llm.calls, round(llm.secs / max(1, llm.calls), 2), "s/call", flush=True)
    if not a.limit:
        g.reset(); terms, clean = terms_seed0(base, g)
        for bi, bt in enumerate(cases["fb"]):
            b = 100 if bi < 5 else 400
            inj0 = {tuple(e) for e in bt["injected"]}
            g.reset()
            for e in inj0:
                g.add_edge(*e)
            faulted = K.all_decisions(g, terms)
            broken = [t for t in terms if faulted[t] != clean[t]]
            snap = {k: set(v) for k, v in g.add.items()}
            for q in broken:
                g.add = defaultdict(set, {k: set(v) for k, v in snap.items()}); g.dele = defaultdict(set)
                if faulted[q] is None:
                    res["fb"].append({"b": b, "batch": bi, "q": q, "abstain": True}); continue
                r = llm_repair(g, q, clean[q], set(inj0), llm)
                r.update({"b": b, "batch": bi, "q": q}); res["fb"].append(r)
            print("FB", bi, b, len(broken), llm.calls, flush=True)
    llm.save()
    res["llm_calls_uncached"] = llm.calls; res["llm_seconds"] = round(llm.secs)
    json.dump(res, open(a.out, "w"), indent=1)
    print("done", llm.calls, "calls", round(llm.secs), "s")

if __name__ == "__main__":
    main()
