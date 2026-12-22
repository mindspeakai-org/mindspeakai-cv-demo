# Phase 9A.1: perception accuracy

Phase 9A.1 found where accuracy is lost, compared ten detectors and three learned posture
classifiers under identical conditions, and kept what measured best: **D-FINE-N** in place of
YOLOX-Tiny, **verification that counts still people** by a confident detection or their face,
**lying people's body points read turned**, **a random forest where the posture rules say
unknown**, **a walking threshold set from measured speeds**, and two fixes found on the way
(camera pans measured in full; no history carried by a track that comes back elsewhere after
vanishing beside someone).

On the fresh test, ten people the project had never seen (CAUCAFall), presence recall rose
from 0.737 to 0.827 with no false people, posture macro F1 from 0.513 to 0.572 and lying F1 from
0.460 to 0.575. On Phase 9A's held-out set, box precision rose from 0.840 to 0.965, macro F1
from 0.553 to 0.621 and lying F1 from 0.205 to 0.357. **The accuracy targets are not met**, and
the application is slower: 8.6 frames a second with two people where Phase 9A reached 14. The
remaining losses are spread over every stage, and the evidence points to too little labelled
footage of the situations that fail, more than to any one component.

## Root-cause analysis

`evaluation/attribution.py` follows every labelled second of development footage through the
pipeline and charges it to the first stage that lost it. Measured on the Phase 9A system
(`dev-a`, 515.7 labelled seconds, 98 clips; the dump reproduces Phase 9A's development totals
exactly):

| Funnel | Share of labelled time |
|---|---|
| Any person box, down to the weakest (0.1) | 0.932 |
| A box over the reporting threshold (0.35) | 0.890 |
| Followed or held by the tracker | 0.809 |
| Shown, after verification | 0.781 |
| Shown, with body points read lately | 0.755 |
| A posture given (not unknown) | 0.615 |
| The right posture | 0.458 |

| Where the rest went | All | Lying (and floor) | Sitting | Standing | Walking |
|---|---|---|---|---|---|
| Labelled seconds | 515.7 | 199.5 | 204.3 | 50.8 | 61.1 |
| 1 Detector found nobody, even weakly | 6.8% | **17%** | 0% | 0% | 0% |
| 2 Found, but under the reporting threshold | 4.2% | **10%** | 0% | 0% | 0% |
| 3 Verification held a real person back | 8.1% | **15%** | 3% | 4% | 6% |
| 4 Tracker lost them | 2.8% | 1% | 3% | 4% | 7% |
| 5 No body points | 2.6% | 6% | 1% | 0% | 1% |
| 6 Unknown, with body points | 13.9% | 7% | **21%** | 14% | 13% |
| 7 Smoothing: wrong, though the latest reading was right | 2.3% | 1% | 3% | 7% | 0% |
| 8 Wrong reading | 13.4% | 8% | 11% | 15% | **38%** |
| Right | 45.8% | 34% | 59% | 54% | 35% |

What this says:

- **Lying people are lost before any posture is read.** 42% of lying time never reaches the
  pose reader: the detector misses them outright or scores them weakly (27%), and verification
  holds back still people it does find (15%). Better posture rules can't recover that time. The
  detector and verification are where lying has to be fixed.
- **Sitting is lost to unknowns.** The rules say unknown for 21% of sitting time, mostly
  because the legs are hidden or don't agree (`legs_hidden` 36% and `legs` 29% of unknown
  time). Where the rules do answer they are right 75% of the time.
- **Walking is lost to classification.** 23.3 of the 61.1 walking seconds are called standing,
  and 10.7 standing seconds walking. Walking is told only from how fast the box moves, so this
  is most likely the movement threshold (short, slow steps in small rooms) rather than the
  pose.
- **Tracking and smoothing are small.** The tracker loses 2.8% and smoothing 2.3%: neither is
  worth an architectural change.

### After Phase 9A.1

The same attribution of the frozen system (`dev-c`, same 515.7 labelled seconds; learned
posture out of fold by person):

| Where labelled time went (Phase 9A → 9A.1) | All | Lying | Sitting | Standing | Walking |
|---|---|---|---|---|---|
| Detector found nobody, even weakly | 6.8% → 2.9% | 17% → 7% | 0% → 0% | 0% → 1% | 0% → 0% |
| Found, but under the reporting threshold | 4.2% → 3.7% | 10% → 9% | 0% → 0% | 0% → 1% | 0% → 0% |
| Verification held a real person back | 8.1% → 2.4% | 15% → 3% | 3% → 0% | 4% → 2% | 6% → 9% |
| Tracker lost them | 2.8% → 2.9% | 1% → 1% | 3% → 3% | 4% → 4% | 7% → 7% |
| No body points | 2.6% → 3.2% | 6% → 7% | 1% → 1% | 0% → 0% | 1% → 1% |
| Unknown, with body points | 13.9% → 10.1% | 7% → 6% | 21% → 12% | 14% → 13% | 13% → 15% |
| Smoothing: wrong, though the latest reading was right | 2.3% → 2.6% | 1% → 2% | 3% → 2% | 7% → 10% | 0% → 0% |
| Wrong reading | 13.4% → 12.4% | 8% → 9% | 11% → 12% | 15% → 17% | 38% → 20% |
| **Right** | 45.8% → 59.9% | 34% → 56% | 59% → 69% | 54% → 53% | 35% → 48% |

Lying time lost before any posture is read (detector, threshold, verification, tracking) fell from
43% to 20%, and the right posture is given
for 60% of labelled time instead of 46%. What remains is spread over every stage: no single
stage now loses more than an eighth of the time, so no one further change can reach the targets.

## Experiment methodology

Every question was answered on development footage first, by the cheapest measurement that
could answer it, and only then end to end:

1. **Attribution** (`evaluation/attribution.py`): where labelled time is lost, stage by stage
   (above). This chose what to work on.
2. **Detector benchmark** (`evaluation/detectors.py`): every candidate sees exactly the same
   decoded frames and keeps boxes down to 0.05, so one pass scores every threshold from 0.1 to
   0.8. Household recall is by labelled posture and scenario. Precision comes from CAVIAR's
   boxed people at IoU 0.5, plus extra boxes per 100 frames on household footage as a proxy
   (it also counts real second people in the stage 2 clips, so it overstates false boxes there).
3. **Posture classifiers** (`evaluation/posture_learning.py`): every pose read in labelled
   development frames, validated leaving one person out at a time.
4. **End to end** (`evaluation/experiments.py` running `evaluation/human.py`): each change
   alone on top of Phase 9A, then together, on the whole development set: tracking (CAVIAR),
   posture (98 clips) and identity. Each experiment is a separate process with its configuration
   recorded; `comparison.md` and `comparison.json` hold the results.

The Phase 9A system stays reproducible in today's code: every new behaviour has a switch, and
experiment `a0r-phase9a-today` turns them all off (YOLOX-Tiny at 416, `VERIFY_HELD=0`,
`LOOK_SAME=0`, `VERIFY_FACE=0`, `TURN_WIDE=0`, `POSTURE_MODEL=null`, `WALK_SPEED=0.2`,
`STILL_SPEED=0.12`). Its development numbers equal Phase 9A's to 0.001 (macro F1 over all clips
0.521 against 0.522; most likely the camera follower, which can't be switched back), which
checks the harness, and shows the new follower changes next to nothing on this footage. Phase 9A's configuration was run this way on the fresh set too.

Learned posture is always scored out of fold: each development clip with a model trained
without its person (`--posture-folds`); the fresh and held-out sets with the shipped model,
trained on development footage only.

## Models evaluated

All ONNX, all on the CPU through OpenCV's DNN module, all Apache 2.0. Hashes are pinned in
`pipeline/src/cvpipeline/models.py`.

| Model | Kind | Input | File | Clean CPU time a frame (4 threads) | Licence |
|---|---|---|---|---|---|
| YOLOX-Tiny (Phase 9A) | Anchor-free detector | 416 | 20 MB | 48 ms | Apache 2.0 |
| YOLOX-Tiny | | 640 | 20 MB | not timed | Apache 2.0 |
| YOLOX-S | Anchor-free detector | 416, 640 | 36 MB | 205 ms at 640 | Apache 2.0 |
| YOLOX-M | Anchor-free detector | 640 | 101 MB | 465 ms | Apache 2.0 |
| D-FINE-N | Real-time DETR | 320–640 | 15 MB | 33 / 43 / 54 / 80 ms at 320 / 416 / 512 / 640 | Apache 2.0 |
| D-FINE-S | Real-time DETR | 512, 640 | 42 MB | 156 / 243 ms | Apache 2.0 |
| RT-DETRv2-R18 | Real-time DETR | 640 | 81 MB | 378 ms | Apache 2.0 |
| RTMO-S | One-stage detector with body points | 640 | 40 MB | 172 ms | Apache 2.0 |

Interleaved on the same frames with all 12 threads, as the application runs, YOLOX-Tiny 416
takes 40 ms a frame and D-FINE-N 512 60 ms (median of 720 each): YOLOX gains from more threads,
D-FINE hardly does (76, 65, 59 and 56 ms at 4, 6, 8 and 12 threads).

Not usable: RTMO-T doesn't load in OpenCV 5.1; `onnx-community/dfine_n_coco-ONNX` is a faulty
conversion (it scores an obvious person 0.32 with a wrong box, identically in ONNX Runtime), so
`dfine-nano-coco-ONNX` is used. Int8 versions ran slower than float in OpenCV. The clean times
are single frames at low load; the benchmark's own timings ran three processes side by side and
only their order is meaningful.

### Detectors compared on the same frames

For each detector, the lowest threshold (of 0.1, 0.15, … 0.8) at which CAVIAR precision is at
least Phase 9A's 0.862, and what it finds in household footage there. Every frame of every
candidate is the same; household recall is of labelled frames with any box at that threshold
(`det-g1.json` … `det-g3.json`):

| Detector | Threshold | CAVIAR P / R | Household recall | Lying | Floor | Night | Stage 2 | Extra boxes /100 frames |
|---|---|---|---|---|---|---|---|---|
| YOLOX-Tiny 416 (Phase 9A) | 0.35 | 0.862 / 0.841 | 0.888 | 0.825 | 0.558 | 0.674 | 0.941 | 27.7 |
| YOLOX-Tiny 640 | 0.6 | 0.899 / 0.812 | 0.742 | 0.282 | 0.418 | 0.651 | 0.683 | 7.5 |
| YOLOX-S 416 | 0.4 | 0.869 / 0.861 | 0.827 | 0.596 | 0.497 | 0.674 | 0.851 | 7.9 |
| YOLOX-S 640 | 0.45 | 0.888 / 0.875 | 0.816 | 0.516 | 0.533 | 0.697 | 0.801 | 7.9 |
| YOLOX-M 640 | 0.4 | 0.873 / 0.889 | 0.930 | 0.830 | 0.806 | 0.871 | 0.914 | 5.8 |
| D-FINE-N 512 | 0.6 | 0.951 / 0.832 | 0.877 | 0.839 | 0.491 | 0.735 | 0.925 | 8.0 |
| D-FINE-N 640 | 0.6 | 0.897 / 0.875 | 0.878 | 0.812 | 0.533 | 0.750 | 0.912 | 5.4 |
| D-FINE-S 640 | 0.7 | 0.932 / 0.851 | 0.869 | 0.686 | 0.661 | 0.780 | 0.844 | 2.0 |
| RT-DETRv2-R18 640 | 0.7 | 0.914 / 0.870 | 0.849 | 0.700 | 0.521 | 0.629 | 0.848 | 2.1 |
| RTMO-S 640 | 0.3 | 0.899 / 0.938 | 0.986 | 0.978 | 0.958 | 0.977 | 0.986 | 66.4 |

What this shows, and doesn't:

- **No affordable detector is better on everything at equal precision.** At CAVIAR precision
  0.86 or more, D-FINE-N 512 finds people at night and lying more often than YOLOX-Tiny (0.735
  and 0.839 against 0.674 and 0.825), with far fewer extra boxes (8.0 against 27.7 per 100
  frames), but fewer people on the floor (0.491 against 0.558) and slightly fewer overall.
- **The two precision measures disagree.** CAVIAR is three corridor clips of small, distant
  people; the household proxy counts boxes beyond the labelled person. At 0.5, D-FINE-N 512
  has higher household recall than YOLOX-Tiny at 0.35 (0.914 against 0.888) with about half the
  extra boxes (14.9 against 27.7), but lower CAVIAR precision (0.827 against 0.862). Which
  matters more for a home is decided end to end, on presence precision and recall, below.
- **The accurate detectors are too slow here.** YOLOX-M (recall 0.930, floor 0.806, night
  0.871) costs 465 ms a frame; RTMO-S (0.986 at CAVIAR precision 0.899) 172 ms. Either leaves
  no room for 10 frames a second with tracking and pose on this CPU. RTMO-S is the strongest
  case for better hardware: it also gives body points, which could replace the separate pose
  model.
- Larger inputs don't help YOLOX: at 640, Tiny and S find fewer lying people than Tiny at 416.

### Posture classifiers compared on the same poses

Every pose read for the labelled person in development footage with the chosen detector
(D-FINE-N; `dev-b`, 1062 poses: sitting 439, lying 326, standing 297; walking
counts as standing, since walking is told by movement). Each classifier is validated leaving one
person out at a time (20 people: GMDCSA24's two subjects and each stage 2 clip),
so frames of one recording are never split between training and validation. Unknown counts as
wrong (`learning-b7.json`):

| Classifier (threshold) | Macro F1 | Lying | Sitting | Standing | Unknown | Right when it answers |
|---|---|---|---|---|---|---|
| Rules (Phase 9A) | 0.751 | 0.715 | 0.668 | 0.869 | 23.7% | 86.1% |
| Logistic regression alone, always answering | 0.767 | 0.729 | 0.710 | 0.863 | 0.0% | 76.0% |
| Random forest (100 trees) alone, always answering | 0.830 | 0.779 | 0.768 | 0.944 | 0.0% | 81.9% |
| Gradient boosting alone, always answering | 0.849 | 0.803 | 0.797 | 0.947 | 0.0% | 84.0% |
| Rules, then logistic regression (0.9, its most cautious; never as reliable as the rules) | 0.792 | 0.735 | 0.754 | 0.887 | 10.3% | 83.3% |
| **Rules, then random forest (100 trees) (0.6)** | 0.804 | 0.776 | 0.758 | 0.876 | 12.5% | 85.6% |
| Rules, then gradient boosting (0.9, its most cautious; never as reliable as the rules) | 0.833 | 0.803 | 0.794 | 0.902 | 3.3% | 84.2% |
| Rules, then logistic regression, threshold by macro F1 alone (0.6) | 0.801 | 0.749 | 0.761 | 0.892 | 2.5% | 80.6% |
| Rules, then random forest (100 trees), threshold by macro F1 alone (0.4) | 0.814 | 0.771 | 0.776 | 0.895 | 0.4% | 81.0% |
| Rules, then gradient boosting, threshold by macro F1 alone (0.5) | 0.835 | 0.799 | 0.800 | 0.905 | 0.1% | 83.0% |

How the threshold is chosen matters more than which classifier. Since unknown counts as wrong,
the best macro F1 alone always has the model guess: every classifier, alone or after the rules,
then answers nearly always, and is right less often than the rules are when they answer (86%).
So each hybrid's threshold is the best macro F1 **among those where it is right, when it
answers, within one point of the rules**: the model answers only where it is about as reliable
as the rules, and leaves the rest unknown. That costs about 0.01–0.03 macro F1 against guessing,
and keeps unknown meaning something.

Chosen: **the rules, then the random forest at 0.6** where they say unknown: macro F1 0.751 →
0.804, unknown 23.7% → 12.5%, right when it answers 85.6%. It is the only classifier that meets
that bar at any threshold: logistic regression and gradient boosting, even answering only at 0.9
or more, are right less often (83.3%, 84.2%). Boosting would score 0.03 higher by guessing more;
with 20 people that is within what can be told apart, and on the Phase 9A system's poses (YOLOX
boxes, `dev-a`, 935 poses) the forest came out ahead of boosting instead. The forest is also simple
to run: numpy alone, from a JSON file of 0.3 MB, costs 0.3 ms a pose, and matches scikit-learn's own predictions to within
5·10⁻⁶. The hybrid keeps the rules' answers and their reasons ("legs hidden") wherever the
model isn't sure, and leaves bending, which no labelled footage shows, to the rules alone. The
shipped model (`cvpipeline/data/posture_model.json`) is trained on all development poses except
the two UP-Fall views (28 poses), whose licence for training a distributed model isn't stated
where they were downloaded; GMDCSA24 is MIT, the Mixkit and Pexels clips are free to use, and
the model holds no pictures. Every development result below uses the per-person models
instead, each trained without the person it is scored on.

## Dataset and split integrity

Fixed on 2026-12-21 at 20:15, before any Phase 9A.1 experiment ran:

| Set | Use | Footage |
|---|---|---|
| **Development** | Diagnostics, training, model selection, thresholds. Looked at clip by clip | Phase 9A's development set, unchanged: GMDCSA24 subjects 1 and 2 (80 clips); the 18 stage 2 clips; CAVIAR `Rest_InChair`, `EnterExitCrossingPaths1front`, `EnterExitCrossingPaths2cor`; the Pexels two-person clip; the 7 stage 3 identity clips |
| **Fresh final test** | Run once, with the frozen configuration and the Phase 9A code side by side. Totals and scenario totals only | **CAUCAFall**, all 100 clips (10 people, one room, one camera; walking, hopping, kneeling, picking up, sitting down, five kinds of fall), scored against OmniFall's labels. Never run by this project: Phase 8 and 9A kept it unused as a clean test |
| **Phase 9A held out** | Run once more, with the frozen configuration. Totals only | Unchanged: GMDCSA24 subjects 3 and 4, MCFD, five CAVIAR clips |

CAUCAFall's OmniFall labels are scored as the other OmniFall sets are: `walk` → walking,
`standing`, `sitting`, and `lying` and `fallen` (on the floor after a fall) → lying. Falls,
sitting down, lying down, standing up and `other` (hopping, kneeling, picking something up) are
transitions or activities without a supported posture label, and aren't scored. CAUCAFall is
labelled by OmniFall alone, so its spans aren't cross-checked against a second annotation as
GMDCSA24's and MCFD's are.

Limits of reusing the Phase 9A held-out set: it has been run twice already, and its totals are
known, including the lying regression that this phase sets out to fix. No clip-level held-out
result was ever read, and none is read now, but knowing the totals steers the work, so the
fresh CAUCAFall result carries more weight.

Freezing. The configuration was frozen on 2026-12-21 at 23:45 and the final runs started. Before
any of their results was read, the development identity check (above) showed one mixed segment
with D-FINE; the runs were stopped, their output deleted unread, the flaw fixed and checked on
development footage (`c1-frozen`), and the code frozen again on 2026-12-22 at 00:14
(`phase9a1-work/frozen/`: the pipeline's diff and new files, with SHA-256 sums). The final runs
then ran once each, from that code. Final-test clips aren't printed by the harness (only
development and own footage are), and only totals were read: scenario totals for CAUCAFall,
overall totals for the held-out set.

Leakage: development, CAUCAFall and the held-out set have different people and rooms. Learned
models are validated by person (GMDCSA24 subject 1, subject 2, and the stage 2 clips, each clip
its own group), never by frame, so neighbouring frames of one recording are never split between
training and validation. Reserved T1 sets (`stage8-holdout`, `stage9-holdout`), the Charades
footage and personal recordings stay unused.

## Baseline versus candidate measurements

Phase 9A's configuration against the frozen one. Development numbers from `exp-dev`
(`a0r-phase9a-today`, `c1-frozen`); final tests run once each (`phase9a1-work/final/`).

### Fresh test: CAUCAFall (run once, totals only)

100 clips, 10 people, one room, one camera, 555 labelled seconds (walking 176, lying and fallen
263, sitting 65, standing 49).

| | Phase 9A configuration | Phase 9A.1 frozen |
|---|---|---|
| Presence precision / recall | 0.998 / 0.737 | **1.000 / 0.827** |
| False person-seconds | 1.0 | 0.0 |
| Posture macro F1 | 0.513 | **0.572** |
| Sitting / standing / walking / lying F1 | 0.621 / 0.352 / 0.621 / 0.460 | 0.642 / 0.411 / 0.658 / 0.575 |
| Lying precision / recall | 1.000 / 0.299 | 1.000 / 0.404 |
| Unknown / nobody shown / coverage | 9.1% / 26.3% / 64.6% | 8.1% / 17.3% / 74.6% |
| Right when a posture is given | 66.5% | 70.0% |
| Macro F1, fall clips / daily-activity clips | 0.293 / 0.582 | 0.363 / 0.612 |

### Phase 9A held-out set (run once more, totals only)

GMDCSA24 subjects 3 and 4, MCFD (postures); five CAVIAR clips (boxes). Phase 9A's numbers are
its recorded final ones (`results/phase9a/final-test.json`).

| | Phase 9A | Phase 9A.1 frozen |
|---|---|---|
| Presence precision / recall | 0.984 / 0.681 | 0.982 / **0.721** |
| False person-seconds | 177.2 | 204.0 (worse) |
| Tracked box precision / recall | 0.840 / 0.905 | **0.965** / 0.883 |
| ID switches / fragmentations / IDF1 | 0 / 2 / 0.871 | 0 / 3 / 0.922 |
| Posture macro F1 | 0.553 | **0.621** |
| Sitting / standing / walking / lying F1 | 0.754 / 0.549 / 0.703 / 0.205 | 0.791 / 0.594 / 0.743 / **0.357** |
| Unknown / nobody shown / coverage | 9.0% / 31.9% / 59.0% | 8.5% / 27.9% / 63.6% |
| Right when a posture is given | 82.1% | 85.8% |

False person-seconds rose on the held-out set while they fell to almost none on development and
fresh footage. Held-out errors may not be examined, so the cause isn't known; in this footage
(one person at a time) a second box on the same person, or on another camera's view of them in
MCFD, also counts as a false person.

### Development footage

| | Phase 9A (today's code) | Phase 9A.1 frozen |
|---|---|---|
| Presence precision / recall (supported) | 0.885 / 0.772 | **1.000 / 0.835** |
| False person-seconds (supported) | 71.2 | 0.6 |
| Posture macro F1, supported / all clips | 0.592 / 0.521 | **0.694 / 0.630** |
| Sitting / standing / walking / lying F1 (supported) | 0.744 / 0.541 / 0.488 / 0.593 | 0.754 / 0.628 / 0.629 / 0.763 |
| Unknown / nobody shown (supported) | 8.9% / 22.8% | 10.9% / 16.5% |
| Tracked box precision / recall (CAVIAR) | 0.493 / 0.795 | 0.861 / 0.785 |
| ID switches / fragmentations | 0 / 5 | 0 / 7 |
| Segments holding two people (identity clips) | 0 | 0 |

## Ablation results (development footage)

Each change alone on top of Phase 9A, then combined. Supported = GMDCSA24 (fixed household
camera, whole body visible); all = with the stage 2 clips chosen to be hard for pose. Presence,
false person-seconds and posture are of supported footage; boxes, ID switches and fragments of
CAVIAR's three development clips; mixed segments of the 7 identity clips. Every run in
`exp-dev/comparison.md`, with speed, CPU, memory, models and licences.

| # | Change | Presence P / R | False person-s | Macro F1 supported / all | Sitting | Standing | Walking | Lying | Unknown | Nobody | Boxes P / R | ID switches / fragments | Mixed segments |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a0 | Phase 9A (as recorded) | 0.885 / 0.772 | 71.2 | 0.592 / 0.522 | 0.744 | 0.541 | 0.488 | 0.593 | 0.089 | 0.228 | 0.493 / 0.795 | 0 / 5 | 0 |
| a0r | Phase 9A, in today's code | 0.885 / 0.772 | 71.2 | 0.592 / 0.521 | 0.744 | 0.541 | 0.488 | 0.593 | 0.089 | 0.228 | 0.493 / 0.795 | 0 / 5 | 0 |
| a1 | Phase 9A, D-FINE-N 512 at 0.5 | 1.000 / 0.829 | 2.9 | 0.590 / 0.502 | 0.727 | 0.513 | 0.413 | 0.707 | 0.114 | 0.171 | 0.819 / 0.790 | 0 / 7 | 2 |
| a2 | Phase 9A, D-FINE-N 512 at 0.55 | 1.000 / 0.826 | 0.6 | 0.591 / 0.506 | 0.730 | 0.500 | 0.412 | 0.720 | 0.100 | 0.174 | 0.853 / 0.790 | 0 / 7 | 1 |
| a3 | Phase 9A, a size change counts only if held | 0.919 / 0.765 | 40.6 | 0.587 / 0.485 | 0.729 | 0.539 | 0.488 | 0.593 | 0.088 | 0.235 | 0.505 / 0.785 | 0 / 4 | 0 |
| a4 | … and still people counted by their face | 0.921 / 0.793 | 41.0 | 0.590 / 0.508 | 0.740 | 0.539 | 0.488 | 0.593 | 0.111 | 0.207 | 0.505 / 0.785 | 0 / 4 | 0 |
| a5 | Phase 9A, lying body points read turned | 0.885 / 0.772 | 71.2 | 0.596 / 0.522 | 0.747 | 0.541 | 0.488 | 0.607 | 0.087 | 0.228 | 0.493 / 0.795 | 0 / 5 | 0 |
| a6 | Phase 9A, learned posture where the rules say unknown | 0.885 / 0.772 | 71.2 | 0.602 / 0.551 | 0.779 | 0.555 | 0.482 | 0.593 | 0.071 | 0.228 | 0.493 / 0.795 | 0 / 5 | 0 |
| a7 | All of a1–a6 (D-FINE at 0.5) | 1.000 / 0.837 | 0.4 | 0.640 / 0.566 | 0.780 | 0.556 | 0.446 | 0.777 | 0.099 | 0.163 | 0.904 / 0.785 | 0 / 7 | 2 |
| b0 | D-FINE 0.55, verification, face, turned | 1.000 / 0.835 | 0.6 | 0.598 / 0.524 | 0.730 | 0.521 | 0.411 | 0.731 | 0.121 | 0.165 | 0.861 / 0.785 | 0 / 7 | 1 |
| b1 | … and learned posture | 1.000 / 0.835 | 0.6 | 0.625 / 0.562 | 0.759 | 0.542 | 0.438 | 0.761 | 0.112 | 0.165 | 0.861 / 0.785 | 0 / 7 | 1 |
| b2 | … and the walking threshold | 1.000 / 0.835 | 0.6 | 0.694 / 0.630 | 0.754 | 0.628 | 0.629 | 0.763 | 0.109 | 0.165 | 0.861 / 0.785 | 0 / 7 | 1 |
| c1 | **Frozen: b2, camera follower and return rule** | 1.000 / 0.835 | 0.6 | 0.694 / 0.630 | 0.754 | 0.628 | 0.629 | 0.763 | 0.109 | 0.165 | 0.861 / 0.785 | 0 / 7 | 0 |

What each change contributed:

- **The detector is the largest gain.** D-FINE-N at 0.55, alone, takes presence precision from
  0.885 to 1.000, false person-seconds from 71.2 to 0.6, box precision from 0.493 to 0.853, and
  lying F1 from 0.593 to 0.720. Alone it also costs walking (0.488 → 0.412): its boxes are
  steadier, so people seem to move more slowly, and the walking threshold, set for YOLOX, missed
  more steps.
- **The walking threshold** (b1 → b2), set from the measured speeds of labelled walking and
  standing, takes walking from 0.438 to 0.629 and standing from 0.542 to 0.628.
- **Learned posture** (b0 → b1) adds 0.027 macro F1 and cuts unknown from 12.1% to 11.2%.
- **Reading lying people turned** adds 0.014 lying F1 alone (a5) and 0.011 with D-FINE (a2 → b0).
- **Verification**: counting a size change only if it is held removes 30 of 71 false
  person-seconds with YOLOX (a3), but held back a still person lying on a sofa; counting still
  people by their face brings recall back (a4). With D-FINE, which invents almost nothing,
  their effect is small (a2 → b0: recall 0.826 → 0.835). They are kept because they don't make
  anything worse and protect against a detector that does invent people.
- **Combining everything with D-FINE showed an identity flaw** (1–2 mixed segments in every
  D-FINE run, none with YOLOX): D-FINE merges two people crossing into one box for a few
  frames, and a track lost beside someone that came back at once kept its history wherever it
  came back. Fixed in c1, which changes no other number.

## Selected architecture and justification

```mermaid
flowchart LR
  frame[Frame, 640 px] --> det[D-FINE-N 512<br/>people from 0.55, weak boxes from 0.25]
  det --> track[ByteTrack]
  track --> verify[Verification: moved, held change,<br/>confident, or a face]
  verify --> pose[MediaPipe pose<br/>turned for wide boxes]
  pose --> rules[Posture rules]
  rules -->|unknown| forest[Random forest<br/>answers only if sure]
  rules --> filter[Temporal filter]
  forest --> filter
  filter --> history[Segments and intervals]
```

- **Detector: D-FINE-N at 512 pixels, reporting people from 0.55.** Chosen end to end, not on
  CAVIAR alone: at equal cost (54 against 48 ms a frame), it found more of the people really
  there and invented almost none. Its threshold was chosen on development footage: 0.55 against
  0.5 gave the same presence recall (0.826 against 0.829) with fewer false person-seconds (0.6
  against 2.9) and higher box precision (0.853 against 0.819). YOLOX-M and RTMO-S find more people,
  but cost 465 and 172 ms a frame here.
- **Verification keeps explicit states** (candidate, verified by moving, a held change, a
  confident detection or a face; lost; ended), back-dates a verified person's history, and drops
  a candidate's. Motion is not required: a confident detection or a face counts.
- **Pose: MediaPipe, turned 90° for boxes much wider than tall** where the upright read saw too
  little of the torso; the turned read is kept only if it sees more of the torso and belongs to
  the box.
- **Posture: the Phase 9A rules first; where they say unknown, a random forest** on 61 features
  of one pose: 13 body points' positions in the box and whether each is seen (missing points
  are features, not gaps), the torso's direction (gravity-relative, as the camera is upright) and
  length, thigh and shin directions, knee and hip angles, leg length, how much of the upper and
  lower body is seen, the box's shape, and overlap with a chair, sofa or bed. It answers only at
  0.6 or more. Movement isn't a feature: walking is told by measured speed, and the data are too
  few for a temporal model (20 people). Bending stays with the rules.
- **Walking from 0.12 body heights a second, standing again under 0.08**, with the camera's own
  movement measured by optical flow on the background and taken away.
- **History**: a track that comes back at once, but not where it vanished beside someone,
  starts a new segment.

## Performance and resource consumption

Intel Core i5-1335U (10 cores, 12 threads), 5.8 GB, WSL2, no GPU. Frames 640 pixels on the
longer side, sent one after another as fast as each is answered, through the whole application
(JPEG over the WebSocket, history saved) in one process (`human_speed.py --app`). Load average
at the start 2.6; the laptop's turbo makes repeated runs differ by up to a quarter.

| People in view | Phase 9A: frames/s, round trip median / p95 | Phase 9A.1 | CPU cores busy |
|---|---|---|---|
| Nobody | 16.1–20.9, 46–57 / 58–78 ms | 9.8, 78 / 114 ms | 7.3 |
| One | 14.9–15.4, 49–53 / 102–124 ms | 9.1, 102 / 145 ms | 7.8 |
| Two | 14.2–16.3, 53–57 / 104–115 ms | **8.6**, 111 / 168 ms | 7.4 |
| Seven | 7.6–11.5, 65–78 / 129–183 ms | 7.6, 125 / 174 ms | 6.8 |

The detector accounts for about 20 ms a frame of the difference (60 against 40 ms, interleaved on
the same frames, above). The rest wasn't separated: timing the parts of both configurations
one after the other on today's code gave differences that changed sign between people counts
(`speed-parts-*.json`; load average 2.8 to 10.5 during those runs), so part of it may be the
machine's state rather than the code. Fewer threads made it slower (6.6–8.8 frames a second at
4, `speed-t4.json`). Memory: 1.2 GB after
loading, 1.7 GB peak after four footage sets in one process (Phase 9A: 1.6 GB); 15 MB of
detector, 9 MB of pose model, 0.3 MB of posture model.

### 30 minutes through the server

`monitor_soak.py` sent Phase 9A's 123-second loop of six development clips to a real uvicorn
server for 30 minutes, as the Monitor page does (JPEG frames over the WebSocket, at most 15 a
second, five pauses, history saved), on the frozen code (`results/phase9a1/soak.json`; load
average 1.5 at the start, 9.5 at the end).

| | Phase 9A | Phase 9A.1 |
|---|---|---|
| Frames processed / per second | (11.7 a second) | 16,779 / **9.6** |
| Round trip median / p95 / slowest | 76 / 133 / 615 ms | 96 / **163** / 1,376 ms |
| Detector median / p95 | | 80 / 130 ms |
| Server memory, minute 5.5 → 30 | +8.7 MB from minute 4 | 809 → 822 MB (+12.4 MB) |
| Server CPU, median cores busy | | 7.7 |
| Crashes, errors in the server log | 0 | 0 |
| History: overlapping intervals, intervals outside their segment or during a pause | 0 | 0, 0, 0 (345 intervals, 163 segments, 0.42 MB database) |

Memory rises in the first minutes as the pose and face models load and the follower's state
fills, then grows by about 0.6 MB a minute; at that rate a day would add under 1 GB, so a
longer run on the device is needed before it can be called free of leaks.


## Remaining failure scenarios

From the development attribution above, the fresh test's totals and its scenario totals:

- **People on the floor after a fall** (lying recall 0.40 on CAUCAFall, fall clips' macro F1
  0.363): still detected weakly or not at all (16% of development lying time lost at the
  detector and its threshold), and when found, often read as sitting or unknown.
- **Standing** (F1 0.41–0.63): confused with walking (smoothing holds the previous state for
  10% of standing time) and with sitting when the legs are hidden.
- **Walking**: 9% of walking time is held back by verification (someone who walks in counts
  only after they are confirmed), 7% lost by the tracker, and 20% still misread.
- **Unknown with body points** (10% of all time), mostly sitting and standing with hidden legs.
- **Night and low light** improved on development footage (night macro F1 0.504 → 0.698) but
  aren't tested on held-out night footage beyond GMDCSA24's.
- **Bending** isn't measured at all, and the learned model never answers it.
- **Speed**: under 10 frames a second on this laptop.
- **A camera in our own rooms** has not been used once: nothing here was recorded with the
  device's camera, height or lens.

## Data collection requirements

The development set has 20 people with posture labels (two GMDCSA24 subjects and one person or
pair in each of 18 stage 2 clips): 204 s of sitting, 200 s of lying (most of it on the floor
after a fall), 61 s of walking, 51 s of standing, and **no bending at all**. With 20 groups, a
difference of 0.02–0.03 macro F1 between two classifiers can't be told from chance, and a
classifier can't learn lying in a bed or under a blanket from a handful of clips. More, and
more varied, labelled footage now matters more than any change to the code.

What to record, with the camera where the device will be (height, angle and lens):

| Need | Why (from the attribution above) | Enough to learn and measure |
|---|---|---|
| **People**: at least 10, varied in height, build, age and clothing | Validation is by person; 20 groups is too few to choose between models | 10 people now, 20 later |
| **Rooms**: at least 5 (living room, bedroom, kitchen, hall, a dim room) | Furniture, light and viewpoint change what is hidden | Every person in at least 2 rooms |
| **Lying**: in bed, on a sofa, on the floor; on the back, side and front; partly and fully under a blanket | Lying loses most time before posture is read (missed or weak boxes, still people) | 2 minutes a person, in at least 3 places |
| **Bending**: picking something up, tying a shoe, loading a low cupboard | No labelled bending exists, so it can't be measured or learned | 1 minute a person, 10 or more bends |
| **Sitting**: chair, sofa, at a table (legs hidden), on a bed edge, on the floor | Sitting is lost to unknown when legs are hidden | 2 minutes a person, 3 kinds of seat |
| **Walking**: short steps in a small room, across the picture, towards and away from the camera | Walking is told from movement; slow short steps were read as standing | 1 minute a person, both directions |
| **Standing still**, including at a counter (legs hidden) | Standing is confused with walking and sitting | 1 minute a person |
| **Light**: daylight, evening lamps, night (infrared if the device has it) | Night footage loses the most people at the detector | Every activity in at least two lights |
| **Two people at once**, crossing and sitting together | Identity and history attribution | 10 minutes in all |
| **Nobody there**: clothes on doors and chairs, coats, pets, a TV showing people | Presence precision; things that look like people | 30 minutes of empty rooms |

Labelling: one row per span in `labels.csv` (`video,start,end,posture,person,room`; see
`evaluation/human.py --split own`). Label only time that is clearly one posture, and leave
transitions and doubtful moments out. A second person should label a fifth of the footage
independently, so agreement can be measured; spans where the two disagree aren't scored.
Labelling takes about three times the footage's length.

Keep a final test apart **by person**: put about a third of the people (all of their footage)
in a separate folder, run it only with frozen code, and never write its frames.


## Reproduce

No library path needs setting (`uv run cvdoctor` checks everything). FOOTAGE is the earlier
research's folder (`~/t1` on the project laptop); WORK is any folder outside the repositories,
since frame dumps hold body points.

```sh
cd pipeline
uv run pytest && uv run ruff check . && uv run ruff format --check .

# 1. Where development time is lost (attribution), for any configuration
uv run python evaluation/human.py FOOTAGE --split dev --only posture --threads 4 \
  --frames WORK/dev-frames.jsonl.gz --out WORK/dev.json
uv run python evaluation/attribution.py WORK/dev-frames.jsonl.gz --out WORK/attribution.json

# 2. Detectors on identical frames (det-g*.json)
uv run python evaluation/detectors.py FOOTAGE --threads 4 --out WORK/det-g1.json \
  --candidates yolox_tiny@416,dfine_n@512,dfine_n@640   # and the others in the table

# 3. Posture classifiers, out of fold by person; the per-person models and the shipped one
uv run python evaluation/posture_learning.py WORK/dev-frames.jsonl.gz --out WORK/learning.json \
  --save-folds WORK/posture-folds --save src/cvpipeline/data/posture_model.json

# 4. Every experiment end to end, and the comparison table (edit posture_folds in the plan)
uv run python evaluation/experiments.py FOOTAGE --plan evaluation/plans/phase9a1-dev.json \
  --out-dir WORK/exp-dev --parallel 2
uv run python evaluation/experiments.py --table WORK/exp-dev

# 5. Final tests: frozen code only, totals only
uv run python evaluation/human.py FOOTAGE --split fresh --threads 4 --out WORK/fresh.json
uv run python evaluation/human.py FOOTAGE --split test --only tracking,posture --threads 4 \
  --out WORK/test.json
# Phase 9A's configuration on the fresh set: the a0r-phase9a-today overrides in the plan
uv run python evaluation/human.py FOOTAGE --split fresh --threads 4 --detector yolox_tiny@416 \
  --override cvpipeline.room.VERIFY_HELD=0 --override cvpipeline.room.LOOK_SAME=0 \
  --override cvpipeline.room.VERIFY_FACE=0 --override cvpipeline.pose.TURN_WIDE=0 \
  --override cvpipeline.room.POSTURE_MODEL=null --override cvpipeline.posture.WALK_SPEED=0.2 \
  --override cvpipeline.posture.STILL_SPEED=0.12 --out WORK/fresh-phase9a.json

# 6. Speed, parts and the whole application
uv run --project ../backend python evaluation/human_speed.py FOOTAGE --app --out WORK/speed.json

# 7. Your own footage (see Data collection requirements): score it, and dump it for training
uv run python evaluation/human.py OWN --split own --frames WORK/own-frames.jsonl.gz --out WORK/own.json

cd ../backend
uv run pytest
DEMO_DATA_DIR=/tmp/soak .venv/bin/uvicorn demo_api.app:create_app --factory --port 8000 &
uv run python scripts/monitor_soak.py VIDEO --minutes 30 --pid $! --data /tmp/soak

cd ../frontend
pnpm lint && pnpm exec tsc --noEmit && pnpm test && pnpm exec playwright test --workers=1 && pnpm build

cd .. && ./dev.sh --check   # with the demo stopped
```

## Acceptance targets

Final tests: CAUCAFall (fresh, never seen) and Phase 9A's held-out set (seen once before, by
Phase 9A's final run). Each run once on the frozen code.

| Target | Goal | Phase 9A | Phase 9A.1 | Status |
|---|---|---|---|---|
| Presence precision | ≥ 95% | 0.984 (held-out) | fresh **1.000**, held-out **0.982** | **PASS** |
| Presence recall | ≥ 90% | 0.681 (held-out) | fresh 0.827 (9A config 0.737), held-out 0.721 | **FAIL**, improved by 0.04–0.09 |
| Tracked box precision | ≥ 95% | 0.840 | held-out **0.965**; development 0.861 | **PARTIAL**: met on the held-out clips, not on development; corridor footage only, no household boxes labelled |
| Tracked box recall | ≥ 90% | 0.905 | held-out 0.883; development 0.785 | **FAIL**, slightly worse than Phase 9A |
| Posture macro F1 | ≥ 85% | 0.553 | fresh 0.572 (9A config 0.513), held-out 0.621 | **FAIL**, improved by 0.06–0.07; bending unmeasured |
| Lying F1 | ≥ 80% | 0.205 | fresh 0.575 (9A config 0.460), held-out 0.357 | **FAIL**, improved by 0.12–0.15 |
| Identity and history integrity | no regression | 0 switches, 0 mixed segments | 0 switches on both sets; 0 mixed segments on the identity clips (after the fix); room and tracking regression tests pass; 0 overlapping or misplaced intervals after 30 minutes | **PASS** in the regression scenarios; not verified in a real home |
| Speed with two people | ≥ 10 frames/s | 14.2–16.3 | 8.6 (whole app, two people); 9.6 over 30 minutes | **FAIL** on this laptop |
| P95 round-trip latency | ≤ 300 ms | 104–133 ms | 168 ms (two people), 163 ms over 30 minutes | **PASS**, camera capture and drawing excluded |
| Stable operation | ≥ 30 minutes | passed | 30 minutes, no crash or error, history intact, memory +12.4 MB after minute 5.5 | **PASS** |

Unknown posture: 8.1% (fresh), 8.5% (held-out). Nobody shown while a person was labelled:
17.3% and 27.9%. Coverage: 74.6% and 63.6%.

## What limits accuracy now

- **Detection of people lying or on the floor** is the largest single loss for lying: 16% of
  development lying time is found weakly or not at all, and lying recall on CAUCAFall is 0.40
  with perfect precision. Larger detectors find more (YOLOX-M, RTMO-S), but cost 3 to 8 times
  as much on this CPU.
- **Classification and unknown** together are 22% of development time: sitting and standing
  with hidden legs, standing against walking. The learned model helps where the rules say
  unknown, but 20 people's poses are too few for it to replace the rules, or for a temporal
  model.
- **Training data** is the root of both: no footage from our own rooms or camera, little
  lying on beds and sofas, almost none under blankets, no bending at all.
- **Tracking** loses about 3% of time; verification 2%; pose 3%. None is now the bottleneck.
- **Hardware**: the better detector costs 20 ms a frame more, which drops the application below
  10 frames a second here. Running the detector on every other frame, or a device with a
  neural accelerator, would be needed; neither was measured in this phase.

## Recommendation

**Not ready for Phase 9B.** Persistent identity needs people to be found and followed; the
system now invents almost no one, keeps every identity apart and runs for 30 minutes, but it
still misses a fifth to a quarter of the time people are present, and gives the right posture
for only 52–60% of it (development, fresh and held-out), worst for people lying down. More tuning of rules on public footage won't close that
gap: the evidence points to footage of our own setting. Record and label the footage in
[Data collection requirements](#data-collection-requirements), score it with
`human.py --split own`, retrain the posture model with it, and decide the speed question
(every-other-frame detection, or the target device) before 9B.
