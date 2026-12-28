#!/usr/bin/env python3
"""Build the English ConceptNet 5.7 edge list used by kg_repair and mj_blame.
Input : conceptnet-assertions-5.7.0.csv.gz
        (https://s3.amazonaws.com/conceptnet/downloads/2019/edges/conceptnet-assertions-5.7.0.csv.gz)
Output: TSV head<TAB>relation<TAB>tail<TAB>weight, both ends /c/en/, part-of-speech suffix
        dropped, ExternalURL and dbpedia/* relations and self-loops removed.
python prepare_conceptnet.py conceptnet-assertions-5.7.0.csv.gz en_edges.tsv"""
import gzip, json, re, sys

def term(uri):
    p = uri.split("/")          # ['', 'c', 'en', 'word', 'n', ...]
    return p[3] if len(p) > 3 and p[2] == "en" else None

def same(a, b):
    """Self-loop test. The list used in the paper was first built with awk, which compares
    numeric strings as numbers ("2.0" == "2"); this reproduces that file byte for byte."""
    if a == b:
        return True
    num = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?$")
    return bool(num.match(a) and num.match(b)) and float(a) == float(b)

def main(src, dst):
    n = 0
    with gzip.open(src, "rt", encoding="utf8") as f, open(dst, "w", encoding="utf8") as out:
        for line in f:
            _, rel, h, t, meta = line.rstrip("\n").split("\t")
            if not (h.startswith("/c/en/") and t.startswith("/c/en/")):
                continue
            r = rel[3:]
            if r == "ExternalURL" or r.startswith("dbpedia"):
                continue
            if same(term(h), term(t)):
                continue
            w = json.loads(meta).get("weight", 1.0)
            out.write(f"{term(h)}\t{r}\t{term(t)}\t{w}\n"); n += 1
    print(n, "edges")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
