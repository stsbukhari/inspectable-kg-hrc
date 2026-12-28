> Public copy. The design was written on 2026-12-28 before any run; the original file has
> SHA-256 044901d8cdbedbd96a787d641c8ac73a1f5c82415d459afb6bfff307d70a4214. One internal sentence on scope was reworded here; nothing else changed.

# LLM as inspector of shown triples: design (written 2026-12-28, before any run)

## Question
The fault-injection study (kg_repair/) used an idealised inspector (recognises an inserted
triple exactly) and an imperfect one with error rates we chose (misses 0.2, false alarm 0.1).
Here an open-weight language model plays the inspector. When an injected error changes a
decision, the LLM reads the five triples of the contrastive explanation, together with the
query term and the class the robot chose, and names the triples it judges wrong. Flagged
triples are deleted and the decision recomputed, up to five rounds, exactly as in
kg_repair.repair. This measures (a) how often an LLM flags a shown inserted triple, (b) how
often it flags a shown true ConceptNet triple, (c) how often its repairs restore the decision
and how often they delete true triples, compared with the idealised and assumed inspectors.
Not measured: grounding accuracy of LLMs (not compared with the graph), people.

## Data
ConceptNet 5.7 English edge list as in kg_repair (sha256 49168e57...). Faults are replayed
with kg_repair.py's own code and seed, so they are identical to the reported run:
- F-A seed 0: all terms whose decision flipped (393).
- F-B seed 0, b = 100 and b = 400: every changed decision (31 and 176), one repair each,
  starting from the batch-faulted graph (as the "single repair" measure of kg_repair).
Triples are shown without relation type ("A -- B", as related concepts), because inserted
edges carry none; concepts are shown with underscores replaced by spaces.

## Models and prompt
Main: Qwen3.5-4B (Apache-2.0), GGUF Q4_K_M (unsloth), llama.cpp server, CPU, temperature 0,
thinking disabled, max 60 output tokens. Secondary, if time allows on the same data:
Qwen3.5-9B Q4_K_M. Prompt (fixed before the run):
  system: You check a service robot's common-sense knowledge graph. Each link says two
  concepts are related. Some links may be wrong (false or nonsensical). Answer only with the
  numbers of the wrong links separated by commas, or "none".
  user: The robot decided that "<q>" calls for something to <class verb>. It supports the
  decision with these links:
  1. <a> -- <b> ... 5. ...
  Which links are wrong?
Parsing: integers 1..k in the answer; anything else counts as "none". Unparseable answers
are counted and reported.

## Measures
Per shown triple (first round): flag rate on inserted triples (catch), on true triples
(false alarm), Wilson 95% intervals. Per decision: restored within 5 rounds; repairs that
deleted at least one true triple; number of LLM calls and edits. Reference values from the
reported run, seed 0: idealised E-con restore 99.0%; assumed imperfect inspector restore
93.9% (pooled) and 17.1% repairs deleting a true triple; F-B single repair restored 48.4%
(b=100) and 26.0% (b=400) with the idealised inspector.

## Criterion (fixed in advance)
The LLM is a usable inspector for term-local errors if it restores at least 80% of F-A
decisions while deleting a true triple in fewer than 20% of repairs. Anything else is
reported as is.

## Scope
No grounding-accuracy comparison between the graph and an LLM is made. The LLM only judges
shown triples.
