# Results (4 seeds, ConceptNet 5.7 English, 2026-12-25) — see DESIGN.md
Reported run = after deviation 2 (per-term seeds). Pooled over seeds 0-3 (1,612 terms).

Clean graph: with correct sets, all 14 terms of the 2020 appendix get the intended class.

F-A term-local false triples (1,586 of 1,612 flipped; median 3 false edges flip a decision)
  hit@5  E-con 99.7% [99.4, 99.9]  E-shared 99.9%  E-rand 94.9% [93.7, 95.9]  E-nbr 49.2% [46.8, 51.7]
  E-con vs E-rand McNemar 80/3, p<1e-19; vs E-shared 0/2, p=0.5 (contrastive filter adds nothing)
  restore (oracle, <=5 rounds) E-con 99.1% (mean 2.3 edits); E-nbr 46.0%; random deletion 22.0%
  imperfect inspector (miss 0.2, false alarm 0.1): restore 93.9%; 17.1% of repairs deleted >=1 true edge
F-C missing knowledge: every decision flipped after a median of 2 deletions (73-77% of the shared
  support); 255 went to abstain. Deleted edges cannot appear in an explanation.
F-B batch errors (decisions changed: 174 of 8,060 at b=100; 713 of 8,060 at b=400)
  hit@5 E-con 55.2% [47.8, 62.4] (b=100), 32.3% [28.9, 35.8] (b=400); E-rand 51.1%, 29.7%; E-nbr ~0-1%
  single repair restored 49.7% / 30.5%; other broken decisions fixed by the same repair: 0.08 / 0.12 per repair
  repairs that broke a previously correct decision: 3/155, 14/200 (Jaccard's union term)
  sequential repair (<=50 reports): 75/174 and 522/713 decisions still wrong
Q4 margin as fault flag (F-B): AUROC mean 0.46 (b=100), 0.57 (b=400), range 0.20-0.79 -> not useful

Against the pre-registered criteria:
  Q1 reveals: MET for term-local errors; NOT met for batch errors (32-55% < 50% at b=400).
  Q2 repair works: MET for term-local errors (99%, no decision harm by construction); NOT for batch errors.
  Q3 propagation: essentially none (about 0.1 extra decisions fixed per repair); small harm.
  Q4 margin flag: NOT useful (AUROC < 0.7).
