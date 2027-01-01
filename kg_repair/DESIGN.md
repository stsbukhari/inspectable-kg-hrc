# Can the grounding knowledge be inspected and repaired? Pre-registered design

> **Public copy.** This is the pre-registered design as written, with only the authors'
> internal project notes removed (who asked for the test, working-folder names, the name of a
> journal the work was once sent to, and notes on
> how this study differs from the authors' other unpublished manuscripts). Questions, faults,
> measures, criteria and deviations are unchanged. The authors can provide the original file,
> whose SHA-256 is given below, on request.

> SHA-256 of the original file (with deviations appended): `362a328380056375783b2281317d17e477a1414e4304b5a2764cfa155f70109a`

Written 2026-12-25 ~16:35 UTC, BEFORE any fault-injection run. Do not edit after the
first run except to append a dated "Deviations" section.

## Question
The paper's grounding maps a query term q to one of eight affordance classes by the
Jaccard overlap of neighbour sets in a ConceptNet graph (the procedure of Bukhari & Qazi
2021, with correct set semantics). The paper claims the knowledge is
inspectable and correctable. We test that claim mechanically, without participants:
when the graph contains an error that changes a decision,
 Q1 does the explanation the system shows (a few triples) reveal the faulty triple?
 Q2 does deleting the shown faulty triple(s) restore the decision?
 Q3 what else does the repair change (collateral), and does one repair also fix other
    decisions broken by the same error (propagation), compared with a per-term override?
 Q4 does the decision margin flag faulty decisions (useful when no triple can be shown,
    e.g. missing knowledge)?
Not tested: accuracy against human labels, Bloom-level classification, robot execution.

## Graph
ConceptNet 5.7 English assertions (both ends /c/en/, POS suffix dropped, no ExternalURL or
dbpedia relations), undirected. Differs from the 2020 Neo4j graph (ConceptNet+WordNet,
1.47M nodes); stated as a limitation. Classes are the verbs drink, clean, read, play, eat,
wear, write, call. N(x) = neighbour set of x. score(q,c) = |N(q)∩N(c)| / |N(q)∪N(c)|.
Decision d(q) = argmax_c score; ties broken by class order above; score 0 for all = abstain.

## Terms
T = the 14 query terms of the 2020 appendix plus 400 terms sampled (seed 0 for the small
run) from concepts with degree 5..500 that are neighbours of at least one class verb,
excluding the class verbs themselves. Reference decision = decision on the clean graph
(the experiment measures the mechanism, so no human gold labels are needed or claimed).
Terms whose clean decision is abstain are dropped.

## Faults (each injected into a fresh copy of the clean graph)
 F-A term-local false triples: for term q (clean decision c) and a random wrong class c',
     add edges q–m for m drawn at random from N(c') \ N(q) (class verbs excluded),
     one at a time until d(q)=c' or 50 edges (then discarded as "not flippable").
 F-B batch import error at a class: add b false edges c'–m, m drawn at random from the
     union of N(q) over terms whose clean decision != c'. b in {100, 400}. Record every
     term whose decision changes.
 F-C missing knowledge: delete true edges q–m, m in N(q)∩N(c), at random until d(q)!=c
     or all removed.
Inserted edges are untyped (relation "RelatedTo") and carry the median weight of q's
edges, so weight cannot reveal them.

## Explanations shown for a decision d(q)=c* (k = 5 triples)
 E-con (system, contrastive): shared neighbours m in N(q)∩N(c*) \ N(c2) (c2 = runner-up),
     ranked by ascending degree of m; each m is shown as its two triples q–m and m–c*.
     A "triple shown" = one edge; k counts edges, so up to 5 edges.
 E-shared: same but without the contrastive filter.
 E-rand: k edges drawn at random from the edges q–m and m–c* for m in N(q)∩N(c*).
 E-nbr: k random edges of q (what browsing the term's node would show).

## Simulated inspector (upper bound on a person)
Recognises a shown edge as wrong iff it is an injected edge (oracle); deletes it;
recomputes; repeats up to R=5 rounds. This bounds what a person could do with the shown
triples; it does not claim a person would recognise them. A participant study is later work.
Repair baselines: R-rand (delete as many random edges of q as the oracle deleted),
R-override (store q -> clean decision as an exception; fixes only q).

## Measures and analysis
 Q1 hit@5 = share of flipped decisions whose first explanation contains >=1 injected edge;
    Wilson 95% CI; E-con vs each baseline by exact McNemar on the same faults.
 Q2 restore rate within R rounds; edits used.
 Q3 collateral: over all terms in T, decisions that differ after repair from before repair,
    split into "back to clean" (propagated fix) and "changed away from clean" (harm).
    F-B: propagated fixes per repair vs R-override (always 0 propagated). Mean, bootstrap CI.
 Q4 AUROC of (1 - margin) for flipped decisions vs the same terms' clean decisions, on F-B
    only (F-A and F-C stop at the first flip, which makes margins small by construction),
    margin = (score1 - score2) / score1.
 Secondary (imperfect inspector): misses a shown injected edge with p=0.2 and deletes a
    shown true edge with p=0.1; report restore and harm for E-con.
Criteria fixed now: the explanation "reveals" faults if E-con hit@5 >= 0.5 AND exceeds
E-nbr by >= 10 points (McNemar p<0.05). Repair "works" if restore >= 0.8 with harm in
<= 5% of repairs. Q4 useful if AUROC >= 0.7. Anything below is reported as a weak result.

## Runs
Small run: seed 0, F-A on all terms (one c' each), F-B 5 batches per b, F-C on all terms.
Full run later: seeds 1-3, same code, no changes after the small run except crash fixes.

## Deviations (appended 2026-12-25 ~17:05 UTC)
1. Before the first run: per-term explanation seeds use zlib.crc32 instead of Python's
   salted hash(), so runs are reproducible (smoke test only before this).
2. After the first run of seeds 0-3 (kept in run1_rng_bug/): the repair, imperfect-inspector
   and random-deletion random generators were seeded identically for every term, so their
   draws were the same across terms (seed 0 showed 84% of imperfect repairs deleting a true
   edge, seeds 1-3 showed 1-8%). Fixed by seeding per term (crc32 of the term). The oracle
   E-con results, F-B hits, F-C and Q4 do not use these generators. All seeds rerun; the
   rerun is the reported result. No other change to design, thresholds or code.
3. Seeds 1-3 were run straight after seed 0 on the same machine, not later on another computer.
4. 2026-12-27, exploratory (not pre-registered), added during a review read: F-A records the
   share of injected nodes among N(q)∩N(d) (inj_share) and E-con detection with 10 triples
   (hit10_con); F-B records hits10_con. Rerun into explore_2712/; every pre-registered field
   is identical to the reported run (checked). Reported in the paper as exploratory.
