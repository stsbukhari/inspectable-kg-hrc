"""Embedding and zero-shot LLM baselines on the paper's 13 scenarios and 14 query terms (see DESIGN.md)."""
import json, sys, urllib.request, math
CLASSES = ["drink", "clean", "read", "play", "eat", "wear", "write", "call"]
SCEN = [("I want to play.", "play"), ("Give me anything to play.", "play"),
        ("I want to make a call.", "call"), ("Where is my mobile phone?", "call"),
        ("My hands are dirty.", "clean"), ("Give me something to eat.", "eat"),
        ("I am hungry.", "eat"), ("I am feeling hungry.", "eat"),
        ("I want to eat something.", "eat"), ("I am feeling thirsty.", "drink"),
        ("I want to write something.", "write"), ("Did you have something for me to read?", "read"),
        ("Can you give me the watch?", "wear")]
TERMS = [("read", "read"), ("write", "write"), ("thirst", "drink"), ("play", "play"), ("call", "call"),
         ("mobile-phone", "call"), ("mobile", "call"), ("phone", "call"), ("dirty", "clean"),
         ("eat", "eat"), ("hungry", "eat"), ("watch", "wear"), ("cellphone", "call"), ("thirsty", "drink")]

def post(port, path, body):
    r = urllib.request.Request(f"http://localhost:{port}{path}", json.dumps(body).encode(),
                               {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=600))

def emb(port, texts):
    out = post(port, "/v1/embeddings", {"input": ["classification: " + t for t in texts]})
    return [d["embedding"] for d in out["data"]]

def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))

def run_emb(port):
    cv = emb(port, [f"something to {c}" for c in CLASSES])
    res = {}
    for name, items in (("scenarios", SCEN), ("terms", [(t.replace("-", " "), c) for t, c in TERMS])):
        vs = emb(port, [t for t, _ in items]); rows = []
        for (t, gold), v in zip(items, vs):
            s = [cos(v, c) for c in cv]; order = sorted(range(8), key=lambda i: -s[i])
            rows.append({"text": t, "gold": gold, "pred": CLASSES[order[0]],
                         "margin": round(s[order[0]] - s[order[1]], 4)})
        res[name] = rows
    return res

def ask(port, text, term):
    first = (f'A person\'s request contains the word "{text}".' if term else
             f'A person says to a service robot: "{text}".')
    prompt = (first + " Which kind of object does the person need?\nAnswer with exactly one word from this list: "
              + ", ".join(CLASSES) + ".")
    out = post(port, "/v1/chat/completions", {"messages": [{"role": "user", "content": prompt}],
               "temperature": 0, "max_tokens": 5, "chat_template_kwargs": {"enable_thinking": False}})
    reply = out["choices"][0]["message"]["content"]
    low = reply.lower(); hits = [(low.find(c), c) for c in CLASSES if c in low]
    return reply, (min(hits)[1] if hits else None)

def run_llm(port):
    res = {}
    for name, items, term in (("scenarios", SCEN, False), ("terms", TERMS, True)):
        rows = []
        for t, gold in items:
            reply, pred = ask(port, t, term)
            rows.append({"text": t, "gold": gold, "pred": pred, "reply": reply})
        res[name] = rows
    return res

if __name__ == "__main__":
    kind, port, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    res = run_emb(port) if kind == "emb" else run_llm(port)
    for k, rows in res.items():
        print(kind, k, sum(r["pred"] == r["gold"] for r in rows), "/", len(rows))
        for r in rows:
            if r["pred"] != r["gold"]: print("  wrong:", r)
    json.dump(res, open(out, "w"), indent=1)
