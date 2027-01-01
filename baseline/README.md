# Baselines without the graph

A sentence-embedding model (nomic-embed-text v1.5, GGUF Q8_0) and Qwen3.5-9B (GGUF Q4_K_M,
zero-shot, temperature 0, thinking off) choose among the eight class verbs for the paper's
13 scenario requests and 14 query terms. The design (DESIGN.md) was fixed before the run.

| | 13 scenarios | 14 query terms |
|---|---|---|
| Embedding (cosine to "something to *verb*") | 13/13 | 13/14 (*watch* -> play) |
| Qwen3.5-9B zero-shot | 13/13 | 14/14 |
| Graph, Jaccard over neighbour sets | 13/13 | 14/14 |

Run with a llama.cpp server (`llama-server --embedding` for the embedding model):

    python baseline.py emb 8091 results_emb.json
    python baseline.py llm 8092 results_llm.json
