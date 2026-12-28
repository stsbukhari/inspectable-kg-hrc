# Stage-5 blame test in MuJoCo — design (written 2026-12-27, before any run)

> **Public copy.** This is the pre-registered design as written, with only the authors'
> internal project notes removed (who asked for the test, working-folder names, and notes on
> how this study differs from the authors' other unpublished manuscripts). Questions, faults,
> measures, criteria and deviations are unchanged. The authors can provide the original file,
> whose SHA-256 is given below, on request.

> SHA-256 of the original file (with deviations): `2709a9ca10a01bb4d1d4d03351836c41253977c3ec1eb912b7046d9af26444e1`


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

## Deviations (recorded before the main run)
1. Pilot (2026-12-27, about 100 grasps, not part of the results): with the Menagerie 2F-85 at
   full grip force, friction x0.2 and mass x4 never made a grasp fail (24 and 24 pilot grasps);
   even friction x0.1 and mass x32 failed at most 2 of 8. Two implementation faults were fixed
   first: object geoms need priority=1 so their friction is used in contacts (MuJoCo otherwise
   takes the larger of the two frictions), and mj_setConst must be called after changing mass
   (without it the simulation went unstable). The pre-registered friction and mass faults are
   kept as specified and reported, but because they cause no failures, two further pose faults
   are added to the P cycle so that P episodes contain grasp failures: yaw error of the
   perceived pose (30-60 degrees, random sign) and object moved after perception (40-60 mm,
   random direction). P now cycles offset, yaw, moved, friction, mass. Criteria unchanged.
2. The held check reads the simulator state, so the robot's own check has no sensor error in
   this simulation; the design's mention of sensor errors does not apply.
3. The imperfect person and imperfect inspector are run together as one extra condition,
   EVIDENCE-imperfect.
4. When the grounding is blamed, the inspector repeats show-and-delete (up to 5 rounds) until
   the decision changes back, as in kg_repair (oracle stopping rule); then the robot places
   the rejected object back and grasps the newly chosen one.

## Second run with scanned objects (2026-12-27, recorded before the run)
5. On request ("use realistic objects in mujoco") the eight primitive objects were replaced by
   scanned household objects: YCB cup (c_cups), apple, Rubik's cube and large marker (MJCF from
   elpis-lab/YCB_Dataset, MIT; YCB models CC-BY 4.0), and from Google Scanned Objects (MJCF from
   kevinzakka/mujoco_scanned_objects, CC-BY 4.0) a sponge pack, a book standing upright and a
   packaged wristband activity tracker. No openly licensed scanned phone exists in either set,
   so the phone is a phone-sized block (71 x 147 x 8 mm, 170 g) on a charging stand narrower
   than the phone. The YCB sponge (79 mm wide) was dropped because it leaves under 3 mm per side
   in the 85 mm gripper. Collision uses the sets' convex decompositions; masses are the sets'
   values (sponge pack, book, tracker and phone: estimated). The first run, with primitives, is
   kept in results_primitives/ (scene_primitives.py, robot_v1.py) and reported as a first run.
6. The grasp is now planned from the perceived pose and the object's known geometry (closing
   across the smallest horizontal width, 25 mm below the top, at most mid-height, pads clear of
   the table). Perception faults (offset, yaw) therefore act on this plan, as before.
7. Clean-grasp gate before the run (40 grasps, 5 per object). First gate: 34 of 40 (thin objects
   slid out because the position servos lag below the target; the tall book was knocked over by
   the arm on approach). Fixes, made before any episode was run: approach and lift at 0.30 m or
   higher, a short hold and two corrections of the servo tracking error before closing. Second
   gate (new random placements): 40 of 40. Design, faults, policies, criteria unchanged.
8. Found AFTER the first scanned-object run (kept in results_scanned_run1/, with robot_run1.py):
   after putting a rejected object back, the arm rose only 15 cm before its joint-space move
   home and knocked over the upright book (21 cm tall) at a neighbouring position (replayed:
   seed 0, episode 253). This hits only recoveries that put an object back, i.e. grounding
   repairs, and is an implementation error of the same kind as deviation 7. Fix: rise to at
   least 0.30 m before going home. All 1,600 episodes were rerun with the fix; the paper reports
   the rerun and states this. First scanned run, for the record (EVIDENCE completion): N 99.8%,
   G 96.5%, P 97.0%, GP 92.9%; GRASP-ONLY G 0%, P 97.0%; NONE P 68.8%.
