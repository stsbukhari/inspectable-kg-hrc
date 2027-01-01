# Embedding and language-model baselines on the paper's own scenarios (written 2027-01-01, before any run)

## Question
How do a sentence-embedding model and a small language model, used without the graph, do on
this paper's own data? This is a baseline on the same 13 scenarios and 14 query terms, not a
new benchmark. It is reported whatever it shows.

## Data (fixed)
- 13 scenario requests: the first human turn of each dialogue in the paper's scenario table,
  with the intended class of that table (scenario 4, "Where is my mobile phone?", = call).
- 14 query terms of the selection table with their intended classes.
Classes: drink, clean, read, play, eat, wear, write, call (the class verbs).

## Baselines
B-EMB: nomic-embed-text-v1.5 (Apache-2.0), GGUF Q8_0 from nomic-ai/nomic-embed-text-v1.5-GGUF,
llama.cpp embedding server, mean pooling as configured in the GGUF. Text of each class:
"something to <verb>". Both sides get the prefix "classification: ". Decision = class with
the highest cosine similarity.
B-LLM: Qwen3.5-9B Q4_K_M (the model of the inspector test), llama.cpp, temperature 0, thinking
off, max 5 tokens. Prompt (user turn only):
  A person says to a service robot: "<request>". Which kind of object does the person need?
  Answer with exactly one word from this list: drink, clean, read, play, eat, wear, write, call.
For a query term the first line reads: A person's request contains the word "<term>".
Answer = first listed word found in the reply (none = wrong).

## Measures
Correct / 13 and correct / 14 for each baseline, next to the graph's Jaccard (13/13, 14/14).
For each baseline, what it can show a person as the reason for a choice, and whether a
wrong association could be located and removed (described, not scored).

## Expectation
Both baselines are expected to get all or nearly all right, because the requests are
lexically easy; the point of the comparison is what can be inspected, not accuracy.


Note: public copy. The Question section is shortened from the original, whose SHA-256 is in DESIGN.sha256; everything else is unchanged.
