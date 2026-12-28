# Stage-5 blame test in MuJoCo — design (written 2026-12-27, before any run)

> **Public copy.** This is the pre-registered design as written, with only the authors'
> internal project notes removed (who asked for the test, working-folder names, and notes on
> how this study differs from the authors' other unpublished manuscripts). Questions, faults,
> measures, criteria and deviations are unchanged. The authors can provide the original file,
> whose SHA-256 is given below, on request.

> SHA-256 of the original file (original, before any run): `c15d9d18116ee06b2ecc3ecae0a53ea13981ac86fc3640a1906694f2367c5035`


The question here is *which part of the decision is blamed*, grounding knowledge vs grasp, and
the recovery for a grounding fault is an edit of the knowledge graph.

## Question
When a hand-over fails, does the cycle blame the right component, and does the recovery that
follows from the blame restore the hand-over?
- Q1 Blame accuracy per fault type, per stage-5 policy.
- Q2 Final task success (the intended-class object ends up held at the hand-over point).
- Q3 Cost: extra grasp attempts, graph edits, wrongly deleted true triples.
Not measured: language understanding, Bloom classification, people's behaviour.

## Setup
- MuJoCo (pip `mujoco`), UR5e arm with Robotiq 2F-85 gripper from MuJoCo Menagerie (BSD-3),
  joined with MjSpec. Fallback if the joined model cannot be made to grasp reliably in a
  clean scene (clean success < 90% over 40 trials): a floating parallel gripper moved by
  mocap; the paper must then say the arm was not simulated.
- Table with one object per affordance class (8 objects: phone, sponge, cup, apple, toy
  block, book, pen, watch strap) as simple primitives with plausible size and mass. Object
  positions are drawn per episode from 8 table positions.
- Grasp: top-down approach to the *perceived* pose, close, lift 15 cm, move to hand-over
  point, hold 1 s. Held = object within 3 cm of the gripper centre and 10 cm above table at
  the end (sensor read from the simulator state = the robot's own check).
- Grounding: Jaccard over ConceptNet 5.7 English neighbour sets (same graph and code path as
  kg_repair), for query terms = the 14 original terms + 400 sampled terms per seed (kg_repair
  sampling), mapped to the 8 objects by class.

## Faults (one per episode, plus none and compound)
- N: none.
- G (grounding): F-A false triples on the query term until the decision flips (kg_repair
  procedure). Physics unchanged.
- P (grasp): one of three, equally often: perception offset of the object pose, uniform
  15–35 mm in a random direction; friction x0.2; mass x4. Grounding unchanged.
- GP (compound): both.
Episodes: 4 seeds x 400 episodes; fault type cycles N, G, P, GP (100 each per seed).

## Stage-5 policies (the cycle runs stages 4–6 after a failed hand-over; up to 3 recoveries)
- NONE: stop after the first attempt (conventional cycle).
- GRASP-ONLY (as deployed, Algorithm 1): every failure is blamed on the grasp; retry with the
  adjusted plan on the same object.
- EVIDENCE: stage 4 reads two signals. (a) Physical: object held or not (simulator state).
  (b) Mapping: the person's response at hand-over. If the object was not held -> blame grasp
  -> adjusted plan. If held but rejected -> blame grounding -> show the contrastive
  explanation (Algorithm 2), the inspector deletes triples it judges wrong, re-ground, grasp
  the newly chosen object.
- Adjusted plan (stage 6) for grasp blame: re-perceive the pose from the simulator
  (removes perception offset), slow lift (half speed), grip force at maximum. It does not
  change friction or mass, so physics decides whether it helps.
- Person: idealised (rejects iff the held object is not of the clean-graph class). Variant:
  imperfect person, misses a wrong object with p=0.1, rejects a right one with p=0.05.
  Inspector: idealised and the kg_repair imperfect variant (miss 0.2, false alarm 0.1).
  These probabilities are chosen, not measured, and are labelled so.

## Measures and analysis
Blame accuracy = share of recoveries whose blame matches the injected fault (for GP, the
first blame is scored correct if it names either injected fault and the episode is scored on
final success). Wilson 95% CIs; exact McNemar EVIDENCE vs GRASP-ONLY on final success, paired
episodes. Report per fault type and per physics fault (offset / friction / mass).

## Criteria fixed before running
- EVIDENCE blames correctly in >= 90% of first recoveries for G and for P.
- On G episodes, EVIDENCE final success exceeds GRASP-ONLY by >= 30 points (p < 0.05).
- On P episodes, EVIDENCE final success is not more than 2 points below GRASP-ONLY.
- What is true by construction is stated: with the idealised person, a held wrong object is
  always rejected, so G blame accuracy mostly tests the held-sensor; the physics-dependent
  results are P/GP recovery and the sensor's errors (held object counted as dropped, etc.).
