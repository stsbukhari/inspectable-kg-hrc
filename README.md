# Inspectable knowledge-graph reasoning: fault-injection, LLM-inspector and MuJoCo blame tests

Code, pre-registered designs and per-seed results for three studies in the paper
*Inspectable Knowledge-Graph Reasoning for Human–Robot Collaboration in Assistive Tasks*
(Bukhari, Qazi and Ware; under review):

1. **Fault injection** (`kg_repair/`). A query term is grounded to one of eight affordance
   classes (drink, clean, read, play, eat, wear, write, call) by the Jaccard overlap of
   neighbour sets in ConceptNet 5.7 (English). False triples, deletions and faulty batch
   imports are injected; the test measures whether the triples the system shows reveal the
   fault, whether deleting them restores the decision, and whether the decision margin flags
   faulty decisions. 4 seeds, 1,612 terms.
2. **Stage-5 blame test in MuJoCo** (`mj_blame/`). A UR5e with a Robotiq 2F-85 gripper picks
   the object of the grounded class from eight scanned household objects and hands it over.
   Grounding faults, grasp faults or both are injected, and four recovery policies are
   compared: no recovery, blame the grasp always (as deployed in the original robot trials),
   blame by evidence (held / accepted), and the evidence policy with an imperfect person and
   inspector. 1,600 episodes.
3. **A language model as the inspector** (`llm_inspect/`). On the seed-0 faults of study 1,
   an open-weight model (Qwen3.5-4B and -9B, GGUF Q4_K_M, llama.cpp, temperature 0, thinking
   off) reads the five shown triples and names the wrong ones; they are deleted and the
   decision recomputed, up to five rounds. 600 faulted decisions per model.

The robot trials re-analysed in the paper come from the first author's doctoral thesis; no
recordings or data of those trials are in this repository.

## Layout
| Path | Content |
|---|---|
| `prepare_conceptnet.py` | builds the English edge list from the ConceptNet 5.7 assertions file |
| `kg_repair/DESIGN.md` | pre-registered design with dated deviations (public copy, see note in file) |
| `kg_repair/kg_repair.py` | grounding, explanation, repair and fault injection (F-A, F-B, F-C, Q4) |
| `kg_repair/summarise.py`, `pool.py`, `fig_hits.py`, `timing.py` | per-seed and pooled statistics, figure, per-term timing |
| `kg_repair/results_seed{0..3}.json`, `summary.json`, `pooled.txt`, `RESULTS.md` | reported run |
| `kg_repair/run1_rng_bug/` | first run, superseded (deviation 2) |
| `kg_repair/explore_2712/` | exploratory fields added later (deviation 4); pre-registered fields identical |
| `mj_blame/DESIGN_original.md`, `DESIGN.md` | design before any run, and with deviations 1–8 |
| `mj_blame/scene.py`, `robot.py`, `blame.py`, `analyse.py`, `fig_scene.py` | simulation, episodes, analysis, figure |
| `mj_blame/results/` | reported run (scanned objects, after the fix of deviation 8) |
| `mj_blame/results_scanned_run1/` | first scanned-object run (deviation 8), with the routine it used |
| `mj_blame/results_primitives/` | first run with primitive shapes (`scene_primitives.py`, `robot_v1.py`) |
| `baseline/` | embedding and zero-shot language-model baselines on the 13 scenarios and 14 query terms (design, code, results) |
| `llm_inspect/DESIGN.md` | design written before any run (public copy, see note in file) |
| `llm_inspect/capture.py`, `llm_inspect.py`, `analyse.py` | replay of the seed-0 faults, LLM inspector, statistics |
| `llm_inspect/side_effects.py` | exploratory check added after the run |
| `llm_inspect/results/` | faults (`cases_seed0.json`), per-decision records, every model answer, `summary.json` |
| `get_assets.sh` | fetches the robot and object models at pinned commits into `assets/` |

## Reproduce
```bash
pip install -r requirements.txt
# 1. ConceptNet 5.7 English edge list (input file about 475 MB)
mkdir -p data
curl -L -o data/conceptnet-assertions-5.7.0.csv.gz \
  https://s3.amazonaws.com/conceptnet/downloads/2019/edges/conceptnet-assertions-5.7.0.csv.gz
python prepare_conceptnet.py data/conceptnet-assertions-5.7.0.csv.gz data/en_edges.tsv
#    SHA-256 of the input used:  accd65fe94038584295574ddc26e1500c1919c8c4532bf771811cafd0948af7e
#    SHA-256 of en_edges.tsv:     49168e573f940b5a10b8bec780d279dfcddc829db3e205c5fead54d9120438d2

# 2. Fault injection (each seed takes minutes on a laptop CPU)
cd kg_repair
for s in 0 1 2 3; do python kg_repair.py ../data/en_edges.tsv --seed $s --out results_seed$s.json; done
python summarise.py 0 1 2 3     # per-seed statistics -> summary.json
python pool.py 0 1 2 3          # pooled statistics, as in pooled.txt and the paper
cd ..

# 3. MuJoCo blame test (about one hour per seed on one CPU core; seeds can run in parallel)
./get_assets.sh
cd mj_blame
for s in 0 1 2 3; do python blame.py ../data/en_edges.tsv --seed $s --n 400 --out results/mjb_seed$s.jsonl; done
python analyse.py results/mjb_seed*.jsonl > results/summary.json
MUJOCO_GL=egl python fig_scene.py fig_mujoco.png     # optional figure (headless rendering)
```
```bash
# 4. LLM as inspector (needs a llama.cpp build; about 20 min (4B) and 45 min (9B) on 4 CPU cores)
cd llm_inspect
python capture.py ../data/en_edges.tsv results/cases_seed0.json
llama-server -m Qwen3.5-9B-Q4_K_M.gguf --port 8080 -t 4 -c 1024 --jinja --cache-ram 0 &
python llm_inspect.py ../data/en_edges.tsv results/cases_seed0.json --model-name qwen3.5-9b-q4km --out my_run.json
python analyse.py results/llm_qwen4b.json results/llm_qwen9b.json   # -> results/summary.json
```
`llm_inspect.py` reads model answers from `<out>.cache.json` when present; copying
`results/answers_qwen9b.json` there reproduces the reported records without a model.
The runs used llama.cpp commit fb64e15 and the unsloth GGUF files of Qwen3.5 (Apache-2.0).

`blame.py` appends to its output file and skips episodes already in it, so remove the
shipped `results/mjb_seed*.jsonl` first to rerun from scratch.

## Main results (from the files here)
- Fault injection, term-local false triples: the five shown triples contained the fault in
  99.7% of changed decisions; deleting them restored 99.1%. Batch errors were shown in
  32–55%; deletions can never be shown; the margin did not flag faults (AUROC about 0.5).
- MuJoCo, hand-overs completed (EVIDENCE vs deployed GRASP-ONLY): grounding faults 98.7% vs
  0%; grasp faults 97.0% vs 97.0% (no recovery: 68.8%); both 95.5% vs 0%.
- LLM as inspector, single-term faults (393): Qwen3.5-9B flagged 92.5% of shown inserted
  triples and 29.7% of shown true ones; it restored 99.0% of decisions, but 51.7% of its
  repairs deleted a true triple (4B: 68.2%, 23.9%, 80.4%, 36.9%). Neither met the
  pre-set criterion (at least 80% restored with fewer than 20% of repairs deleting a true triple).

## Third-party data and models
- ConceptNet 5.7 (Speer et al., 2017), CC BY-SA 4.0. Not redistributed here.
- UR5e and Robotiq 2F-85 models from MuJoCo Menagerie (BSD-3-Clause).
- YCB object models (Calli et al., 2015; CC BY 4.0) via the MJCF conversion in
  elpis-lab/YCB_Dataset (MIT): cup, apple, Rubik's cube, marker.
- Google Scanned Objects (Downs et al., 2022; CC BY 4.0) via kevinzakka/mujoco_scanned_objects:
  sponge pack, book, packaged activity tracker. The phone is a block of phone size on a stand,
  because neither set contains a phone.
None of these models are copied into this repository; `get_assets.sh` downloads them.

## Licence
Code: MIT (see `LICENSE`). Result files: CC BY 4.0.
