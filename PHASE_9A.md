# Phase 9A: reliable human perception and tracking

Phase 8 ([HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md)) follows the people in a room: a
detector finds them, a tracker follows them, MediaPipe reads their body points, rules turn those
into postures, and the backend keeps what each person did. Phase 9A measured how reliable that
is on labelled household footage, changed what the failures pointed to, measured again, and gave
the Monitor page a validation mode for testing it live. Everything still runs locally; nothing
new is sent anywhere or kept.

**In short.** On held-out footage that no change was chosen on, extra people shown fell by a
quarter (person-presence precision 0.931 → 0.984), counted-box recall rose (0.886 → 0.905) with
no identity switch before or after, and posture macro F1 rose only slightly (0.545 → 0.553), with
walking and standing better and lying worse. The proposed accuracy targets are not met: see
[Acceptance criteria](#acceptance-criteria). This is a working, measurable prototype, not yet a
dependable product.

Contents: [Data split](#data-split) · [Hardware and software](#hardware-and-software) ·
[Baseline](#baseline) · [Problems found](#problems-found) · [What changed](#what-changed) ·
[Before and after](#before-and-after) · [Validation mode](#validation-mode) ·
[Speed and continuous operation](#speed-and-continuous-operation) · [Testing](#testing) ·
[Reproduce](#reproduce) · [Limitations](#limitations) ·
[Acceptance criteria](#acceptance-criteria)

## Data split

Phase 8 scored every labelled clip it used without tuning on them. Phase 9A changes rules after
looking at failures, so the footage was split on 2026-12-21, before the first run:

| Set | Use | Footage |
|---|---|---|
| **Development** | Looked at clip by clip; changes are chosen on it | GMDCSA24 subjects 1 and 2 (80 clips); the 18 stage 2 clips; CAVIAR `Rest_InChair`, `EnterExitCrossingPaths1front`, `EnterExitCrossingPaths2cor`; the Pexels two-person clip; the 7 stage 3 identity clips |
| **Held out** | Run twice only: once for the baseline, once for the final code. Only totals and scenario-group totals were read; no clip-level result was looked at | GMDCSA24 subjects 3 and 4 (80 clips); MCFD, 3 scenarios × 8 cameras (24 clips), never run by this project before; CAVIAR `Browse_WhileWaiting1`, `LeftBag_AtChair`, `Meet_WalkTogether1`, `OneLeaveShopReenter1cor`, `OneStopEnter1cor` (in `stage3-15/caviar`), never scored by this project before |

**Supported scenarios** were fixed in advance as the household-camera groups that see the whole
body: GMDCSA24 and MCFD. The stage 2 clips (people under covers, close-ups, stock footage) and
CAVIAR (a shop corridor and lobby) are reported too, separately.

Caveats: Phase 8 published per-room sitting-time errors for GMDCSA24 subjects 3 and 4 (no
clip-level detail); the earlier research (T1) ran its own models on MCFD, and its results were not
opened here; Phase 8's speed benchmark used frames of two held-out CAVIAR clips for timing only;
and a smoke test of the new `--split test` option played the first held-out clip once, before
the baseline, without its result being read. The reserved T1 sets (`stage8-holdout`,
`stage9-holdout`), the Charades footage and personal recordings stay unused. No footage, frame or
landmark is copied into the repositories; results are small JSON files and logs in
`pipeline/evaluation/results/phase9a/`.

## Hardware and software

The project's laptop, as in Phase 8: Intel Core i5-1335U (10 cores, 12 threads), 5.8 GB of
memory, no GPU, Windows with WSL2 (Linux 6.18), Python 3.12.13, OpenCV 5.1.0, MediaPipe 1.4.0,
Node 22.23, Next.js 16.5.2, Playwright 1.66.0 with full Chromium. It has **no camera**, so live
use is exercised through Chromium's fake camera and recorded footage, never a real webcam. The
machine is shared: every run records its load average (12 threads, so 12 means fully busy).
Evaluations ran with `OMP_NUM_THREADS=4`, at 10 frames a second; the detector is YOLOX-Tiny at
416 pixels.

## Baseline

The Phase 8 code (pipeline commit `4a81e63`), run by `evaluation/human.py` on both sets before
any change (`baseline-dev.json`, `baseline-test.json`).

**Measures.** Box measures match found boxes to labelled ones at IoU 0.5 on CAVIAR, where every
person has a box. *Detector* boxes are everything YOLOX reported at 0.35 or more; *counted* boxes
are the people the room shows. *Person presence* is per second of the posture footage, which
labels whether someone is in view and what they are doing but has no boxes: a second with
someone labelled and someone shown counts towards recall; a second with someone shown and nobody
there, or a second person shown, counts against precision. Posture is scored per frame on the
largest person shown, against the labelled classes (sitting, standing, walking, lying). Unknown
and nobody shown count as wrong, and are also reported as shares; *coverage* is the share of
labelled time with a known posture shown, *accuracy when known* the share of that which is right.

| Held out, baseline | Precision | Recall | Other |
|---|---|---|---|
| Detector boxes, CAVIAR | 0.786 | 0.929 | |
| Counted boxes, CAVIAR | 0.832 | 0.886 | 0 identity switches, 2 fragmentations, IDF1 0.858, MOTA 0.707 |
| Person presence, posture footage | 0.931 | 0.657 | 235.7 s of extra people; 26 clips with one for a second or more |
| Posture, all 104 clips | | | macro F1 0.545, accuracy 0.472, unknown 8.2%, nobody shown 34.3%, coverage 57.4%, accuracy when known 0.822 |

| Development, baseline | Precision | Recall | Other |
|---|---|---|---|
| Detector boxes, CAVIAR | 0.572 | 0.847 | |
| Counted boxes, CAVIAR | 0.475 | 0.826 | 0 identity switches, 6 fragmentations, IDF1 0.603 |
| Person presence, posture footage | 0.792 | 0.865 | 261.8 s of extra people; 27 clips |
| Posture, supported (GMDCSA24 subjects 1, 2) | | | macro F1 0.516, unknown 15.5%, nobody shown 18.4%; walking recall 0.125 |
| Identity, 7 clips | | | 0 segments mixing two people |
| Sitting timer, two people on a sofa | | | 0 s found of 24.8 and 6.7 s labelled |

Speed, measured on this machine with the Phase 8 code checked out beside the new code, is under
[Speed and continuous operation](#speed-and-continuous-operation).

## Problems found

On development footage only:

1. **Things counted as people.** In GMDCSA24 subject 2's room, coats and clothes on a door are
   detected at 0.58 to 0.71 for most of every clip: 198 of the 262 extra-person seconds. The
   tracker confirms them (three hits in a row) and the room counted and kept them like anyone.
   Real people sitting perfectly still are detected at 0.83 or more.
2. **Walking read as standing.** Walking recall was 0.125. Speed was measured from the box's
   bottom centre, which barely moves for someone walking towards or away from the camera, or
   past furniture that hides their feet. Measuring the head instead made sitting down and
   standing up look like walking.
3. **Standing and walking fighting.** Someone moving at about walking pace is seen walking on
   one pose and standing on the next. The filter restarted its wait at each change, so neither
   was believed and the earlier posture stayed.
4. **Sitting at a table.** Once furniture hides the legs, every pose is "legs hidden", and the
   posture believed during the sit-down was kept because the box stopped changing. On one clip a
   pose read halfway down said standing, and 17 s of sitting were kept as standing.
5. **Bending** wasn't a posture; a tilted torso was simply unknown.
6. **No way to see why.** The page showed postures but not how sure they were, what was held
   back, the real answer rate or round-trip times.
7. **An overlap in the kept history**, found by the first 30-minute run (below), after the
   held-out run: what is still going on is saved every 10 seconds, and when a later posture
   change was dated back to the very start of a saved interval, that interval became empty and
   was no longer sent, so its saved copy stayed and overlapped the next posture by 67 ms. The
   flaw was in Phase 8's code too (room intervals as well); Phase 9A's back-dated changes made it
   likelier.

Recorded so they aren't mistaken for rule failures: the two-person sofa clip is a close-up with
both people's hips out of frame, so every pose is "torso hidden" and sitting time stays unknown
(the timer reads 0 s, before and after); and night clips lose a third of people at the detector,
which no later stage can recover.

## What changed

All in the existing components: `pipeline/src/cvpipeline/room.py` and `posture.py`, the
evaluation, and the Monitor page. No new model, service or dependency.

### Detection: candidates must show they are people

A confirmed track is now a **candidate** until it shows it is a person, by any of:

- **moving**: its box moved 0.3 of its first height, or changed height by a quarter;
- **changing**: the picture inside the box changed (mean grey difference 0.4 in a 12 × 24
  thumbnail) while no other box overlapped it and the camera stood still: a body moving inside a
  box that stays put;
- **steady, confident detection**: 0.8 on average for 0.4 s.

Until then it is followed like anyone (poses, postures, segments) but shown apart, not counted in
the room's state, and its records are **held back**; once verified they are released, dated from
when it was first seen, so no time is lost. If it ends first, they are dropped. A candidate not
verified within 10 s is taken for a thing: its records are dropped and only its evidence kept, so
a coat watched for hours costs nothing; if it later moves or changes, it is followed from then
on. Thresholds were set on development clips: coats change by at most 0.39 and are detected at
0.58 to 0.71; 0.8 over 0.4 s showed real people after 0.5 s on average and let 4 of 49 false
tracks through (0.75 over 1 s: 1.1 s and 5).

No genuine detection is thrown away: a still, weakly detected person is followed as a candidate
and counted as soon as they move. The cost is a short delay before someone appears in the live
count (history is back-dated), and people who never move and are detected weakly, such as
someone asleep under covers, are never counted.

### Tracking

The tracker (ByteTrack-style, identities never reused) is unchanged: identity switches were
already 0 on every set. What changed is attribution: nothing a candidate did is kept or assigned
until it is shown to be a person; faces are compared for candidates but naming is held back with
their records; and only verified people count as having left, so a coat dropping out of view
doesn't make the room "recently left". An uncertain identity is still never confirmed: someone is
recognised only after several agreeing looks, and a segment is split whenever someone may have
been hidden behind another person.

### Posture

- **Bending**: a tilted torso over straight legs pointing down. Sitting forward (a level thigh
  and a shin pointing down) is told apart; anything else tilted stays unknown. No labelled
  footage has bending, so it was checked by eye on development clips and is unmeasured.
- **Walking speed** now uses both sides of the box (both edges moving the same way, in heights a
  second) and a consistent change of scale (width and height growing or shrinking together:
  someone approaching or going away), and starts at 0.2 heights a second instead of 0.25. On
  development footage, labelled walking frames measured as moving went from 23% to 40%; standing
  from 10% to 12%; sitting from 5% to 6%.
- **Standing and walking are both upright**: alternating between them no longer restarts the
  wait, so time upright goes to whichever is seen last. One stray pose isn't kept to add to a
  later one.
- **Sitting with the legs hidden** (`lowered`): an upright torso with no leg in view, whose head
  is at least 0.3 of the standing height below the tallest box this person was last seen standing
  in, in the same place and not merely further away (the box at least 0.7 as wide), is sitting.
  Someone never seen standing there stays unknown.
- **Confidence and reasons**: each posture carries a confidence (the share of the last two
  seconds of poses that agree, weighted by how well each was seen: a guide, not a probability)
  and, when unknown, why: no pose, body hidden, facing the camera too squarely, leaning, legs
  hidden or unclear.

### History

An interval that a checkpoint saved while it went on is sent again when it ends, even if it ends
up lasting no time, so the saved copy is corrected (`Room._end`). Intervals that never were saved
and last no time are still kept out of the history. This changed after the held-out run; it
changes only which empty intervals are sent, not any measured accuracy (the evaluation scores the
live view and the segments kept).

### Evaluation

`evaluation/human.py` gained `--split dev|test`, MCFD and the held-out CAVIAR clips, posture
shares per scenario group, person presence for the history kept as well as the live view, and
`--frames FILE` (development only) to dump per-frame boxes and states for analysis.

## Before and after

### Held out

The final code ran once on the held-out set (`final-test.json`). All 104 posture clips there are
supported scenarios (GMDCSA24 subjects 3 and 4, MCFD), so "all" and "supported" are the same.

| | Phase 8 | Phase 9A |
|---|---|---|
| Detector boxes, CAVIAR: precision / recall (detector unchanged) | 0.786 / 0.929 | 0.786 / 0.929 |
| Counted boxes, CAVIAR: precision / recall | 0.832 / 0.886 | 0.840 / 0.905 |
| Identity switches / fragmentations | 0 / 2 | 0 / 2 |
| IDF1 / MOTA | 0.858 / 0.707 | 0.871 / 0.732 |
| Person presence, live: precision / recall | 0.931 / 0.657 | 0.984 / 0.681 |
| Extra-person seconds / clips with one for a second | 235.7 / 26 | 177.2 / 24 |
| Person presence, history kept: recall / extra seconds | not measured | 0.773 / 211.9 |
| Room's occupied or empty state right, CAVIAR (share of frames) | 0.605 | 0.638 |
| Posture macro F1 | 0.545 | 0.553 |
| Accuracy / accuracy when known | 0.472 / 0.822 | 0.485 / 0.821 |
| Unknown / nobody shown / coverage | 8.2% / 34.3% / 57.4% | 9.0% / 31.9% / 59.0% |
| Sitting F1 (precision, recall) | 0.740 (0.930, 0.615) | 0.754 (0.923, 0.637) |
| Standing F1 | 0.515 (0.402, 0.716) | 0.549 (0.436, 0.741) |
| Walking F1 | 0.663 (0.805, 0.563) | 0.703 (0.806, 0.624) |
| Lying F1 | 0.264 (0.954, 0.153) | **0.205** (0.940, 0.115) |

| Scenario group | Macro F1 | Unknown | Nobody shown | Presence precision / recall | Extra-person seconds |
|---|---|---|---|---|---|
| GMDCSA24 day | 0.539 → 0.554 | 5.3% → 8.8% | 24.8% → 19.4% | 0.880 / 0.752 → 0.973 / 0.806 | 65.9 → 10.1 |
| GMDCSA24 night | 0.370 → 0.389 | 15.9% → 14.8% | 28.2% → 25.6% | 1.000 / 0.718 → 1.000 / 0.744 | 0.0 → 0.0 |
| MCFD (ceiling cameras) | 0.370 → 0.384 | 9.3% → 7.5% | 47.5% → 48.7% | 0.999 / 0.525 → 0.998 / 0.513 | 169.8 → 167.1 |

What this says:

- **Things counted as people** fell where the problem was the one found on development footage
  (GMDCSA24 day: extra seconds 65.9 → 10.1, presence precision 0.88 → 0.97). MCFD's extra
  seconds barely moved: whatever causes them there (a second person shown while one is labelled)
  is not something the new rule catches, and clip-level detail wasn't looked at.
- **Live recall rose** slightly instead of falling as on development footage; history recall
  (0.773) is above live recall because verified people are back-dated. History also keeps
  more extra-person time (211.9 s) than the live view shows, for the same reason: a thing that
  does get verified is kept from when it was first seen.
- **Posture improved much less than on development footage** (+0.008 macro F1 against +0.076),
  which is what rules chosen on development clips are expected to do: walking and standing
  gained, as intended; **lying got worse** (recall 0.153 → 0.115). Lying didn't change on
  development footage (0.597 → 0.593), and the held-out clips weren't opened to find why; a
  plausible cause, unconfirmed, is people lying still on the floor after a fall, detected weakly,
  staying candidates.
- Identity switches stayed at 0.

### Development

| | Phase 8 | Phase 9A |
|---|---|---|
| Counted boxes, CAVIAR: precision / recall | 0.475 / 0.826 | 0.493 / 0.795 |
| Identity switches / fragmentations / IDF1 | 0 / 6 / 0.603 | 0 / 5 / 0.609 |
| Detector boxes (detector unchanged) | 0.572 / 0.847 | 0.572 / 0.847 |
| Person presence, live: precision / recall | 0.792 / 0.865 | 0.904 / 0.781 |
| Extra-person seconds / clips with one | 261.8 / 27 | 86.6 / 16 |
| Person presence, history kept: recall / extra seconds | not measured | 0.876 / 124.2 |
| Posture macro F1, all | 0.457 | 0.522 |
| Posture macro F1, supported | 0.516 | 0.592 |
| Supported: sitting / standing / walking / lying F1 | 0.746 / 0.509 / 0.212 / 0.597 | 0.744 / 0.541 / 0.488 / 0.593 |
| Supported: walking recall | 0.125 | 0.351 |
| Supported: unknown / nobody shown / accuracy when known | 15.5% / 18.4% / 0.721 | 8.9% / 22.8% / 0.757 |
| GMDCSA24 day / night / stage 2: F1 | 0.540 / 0.361 / 0.431 | 0.599 / 0.504 / 0.407 |
| Stage 2: nobody shown / presence recall | 6.8% / 0.932 | 20.7% / 0.793 |
| Identity: segments mixing two people | 0 | 0 |
| Sitting timer, two people on a sofa | 0 s | 0 s |

Extra people fell by two thirds and presence precision rose; live recall fell by 8 points, mostly
the half-second wait before someone is counted (history is back-dated, so it lost less), and on
stage 2 by people lying still under covers who are never verified. That loss is the price of the
rule, and is reported rather than tuned away.

## Validation mode

On the Monitor page (`/monitor`), with a camera or a video file:

- **On the picture**: boxes with track numbers, skeletons, the current posture with its
  duration, and (with *Confidence and diagnostics*) how sure each posture is. Candidates are drawn grey and
  dotted, "#12 not counted yet"; *Uncounted boxes* hides them.
- **Validation details**, a panel under the people: the effective answer rate over the last 5
  seconds; round trip median and 95th percentile over the last 100 answers; the backend's
  inference time; people counted and candidates; a table of each person (posture, how sure or
  why unknown, how they were verified, speed in heights a second, out of sight); the candidates,
  with how long each has been seen; and the last 200 tracker notes: followed, verified, held
  back, dropped, lost, back, ended, posture changed.
- **Download log**: those numbers and notes as JSON, with no picture or box in it, for comparing
  runs of the same scenario.

For repeatable scenarios, play the same recording through **A video file** (it runs on the
video's own clock), or use `evaluation/human.py` and `backend/scripts/monitor_scenarios.py` for
scored runs.

## Speed and continuous operation

### Frames a second and latency

`evaluation/human_speed.py --app` sends 150 frames of 640 pixels per set, one after another as
fast as each is answered, through the scene detector, the room and (row "whole app") the real
backend over its WebSocket with JPEG frames, names and history saved. Phase 8's code (checked out
from commit `4a81e63`) and Phase 9A's ran back to back, twice, in alternating order, on the same
footage, with the machine's load at 2 to 9 (mostly the benchmark's own) and nothing else heavy
running (`speed-*.json`, `speed-uptime.log`).

| Whole app: frames a second · round trip median / 95% (ms) | Nobody | One person | Two people | Seven people |
|---|---|---|---|---|
| Phase 8, run 1 | 17.3 · 49 / 71 | 17.1 · 51 / 91 | 15.8 · 51 / 105 | 13.2 · 66 / 123 |
| Phase 8, run 2 | 20.8 · 45 / 65 | 17.6 · 51 / 91 | 16.6 · 50 / 105 | 13.8 · 69 / 106 |
| Phase 9A, run 1 | 20.9 · 46 / 58 | 14.9 · 49 / 124 | 16.3 · 53 / 104 | 7.6 · 66 / 183 |
| Phase 9A, run 2 | 16.1 · 57 / 78 | 15.4 · 53 / 102 | 14.2 · 57 / 115 | 11.5 · 78 / 129 |

| Time per frame after the detector (ms, mean): tracking, room, poses, faces | Two people | Seven people |
|---|---|---|
| Phase 8, runs 1 and 2 | 19.2, 18.3 | 26.8, 26.7 |
| Phase 9A, runs 1 and 2 | 19.1, 20.2 | 29.6, 29.3 |

Everything Phase 9A adds (candidates, picture comparisons, the new posture rules) costs at most
about 3 ms a frame with seven people and nothing measurable with fewer. The differences in
frames a second between runs come from the detector, whose time swings with the machine's
load: Phase 9A's first seven-person set ran with only 3.5 cores busy (6 in the other runs), a
stall on the shared machine. Memory: the benchmark process peaked at 1.58 to 1.61 GB for both
(the detector, poses, faces, the backend and every set's frames in memory).

**Pipeline latency inside the evaluation** (10 frames a second of recorded footage, development
set): detector median 47.6 ms (95%: 91.0), tracking and room 2.5 ms (95%: 7.2), poses 48.7 ms
at the 95th percentile on the frames that read one (Phase 8: 48.4 / 87.6, 2.4 / 6.3, 48.9).

### Thirty minutes through the real server

`backend/scripts/monitor_soak.py` sent a 123-second loop of six development clips (the Pexels two
people on a sofa, three CAVIAR clips, two GMDCSA24 subject 1 clips; 640 × 360) through a real
uvicorn server and its WebSocket for 30 minutes, as the Monitor page does: JPEG frames, one in
flight, at most 15 a second, a 10-second pause every 5 minutes, the real models, its own data
folder. The Phase 8 run used a loop that was kept in a temporary folder and is gone, so the
numbers aren't directly comparable. The first run found the history overlap described under
[Problems found](#problems-found) (`soak-1-before-fix.json`); after the fix, the run was repeated
(`soak.json`):

| | First run (before the fix) | Second run (final code) |
|---|---|---|
| Frames answered | 23,448: 13.4 a second | 20,442: 11.7 a second |
| Round trip, median / 95% / slowest (ms) | 64.4 / 99.5 / 709 | 76.0 / 132.7 / 615 |
| Detector, median / 95% (ms) | 50.8 / 71.4 | 60.7 / 94.5 |
| Server memory: before the models, after 4 minutes, at 30 | 148, 652, 660 MB | 148, 655, 664 MB |
| Server CPU (median cores) | 6.9 | 7.2 |
| Load average, start → end | 3.8 → 8.0 | 1.0 → 9.2 |
| Watched / paused / gaps over 3 s | 1,745 s / 45.5 s / 0 | 1,744 s / 45.7 s / 0 |
| History kept | 430 segments, 596 intervals, 762 events, 0.59 MB | 402 segments, 531 intervals, 684 events, 0.54 MB |
| Intervals overlapping / outside their segment / during a pause | **1** / 0 / 0 | 0 / 0 / 0 |

Memory grew by 8.7 MB from minute 4 to minute 30, 3.1 MB of it in the last 10 minutes, after
loading the landmarkers for new people in the first minutes: no sign of a leak at this length.
The continuous-operation test adds a bound on every structure that could grow (people, held
records, things, recently left, saved intervals, recent readings) over 10 simulated minutes.
Frames are sent one at a time, so a slow frame lowers the rate instead of building a queue; a
camera unplugged and back, and a lost backend, are covered by browser tests.

## Testing

| Suite | Result |
|---|---|
| Pipeline (`uv run pytest`): unit; posture regression (a skeleton for every posture, the walking and upright filter, sitting at a table); room and tracking regression (coats never counted, candidates released and dropped, things that later move, identities kept through crossings, occlusion, pauses and gaps); continuous operation (10 simulated minutes: bounded state, memory growth under 1 MB from minute 3 to 10); a saved interval cut to nothing | 192 passed |
| Backend (`uv run pytest`, real models where installed) | 129 passed |
| Frontend unit (`pnpm test`) | 31 passed |
| Browser (`pnpm exec playwright test --workers=1`): the validation panel, candidates and the downloaded log, a camera unplugged and back, losing the backend, a video file, a phone screen | 22 passed |
| Builds: `pnpm build` and the phone build | both pass |
| `./dev.sh --check` (real servers, real models, Chromium playing a test pattern) | passes (corrected in Phase 9A.1: this said MediaPipe's library path had to be set by hand here, but `dev.py`'s Mesa snap fallback already finds it on this laptop) |
| Real-model accuracy: `evaluation/human.py` on both sets | above |
| Speed and 30 minutes through the server: `human_speed.py --app`, `monitor_soak.py` | above |
| JEV review of every changed and new file, per repository (pipeline, frontend, this one) | risk medium; security 0.16 to 0.25 and tests-needed 0.47 to 0.61, below the 0.70 line |

One Phase 8 browser test (a video file) failed 1 run in 3 under load: it chose the video before
the page had hydrated, and the choice was lost. It now chooses again until the choice holds.

## Reproduce

```sh
export LD_LIBRARY_PATH=...   # MediaPipe's GLES library, as in HUMAN_INTELLIGENCE.md
cd pipeline
uv run pytest && uv run ruff check . && uv run ruff format --check .
# FOOTAGE: the earlier research's folder (~/t1 on the project laptop)
OMP_NUM_THREADS=4 uv run python evaluation/human.py FOOTAGE --split dev --out dev.json
OMP_NUM_THREADS=4 uv run python evaluation/human.py FOOTAGE --split test \
  --only tracking,posture --out test.json
OMP_NUM_THREADS=4 uv run --project ../backend python evaluation/human_speed.py FOOTAGE \
  --app --out speed.json
# The same with Phase 8's code checked out at PATH (git worktree add PATH 4a81e63):
PYTHONPATH=PATH/src OMP_NUM_THREADS=4 uv run --project ../backend \
  python evaluation/human_speed.py FOOTAGE --app --out speed-phase8.json

cd ../backend
uv run pytest
DEMO_DATA_DIR=/tmp/soak .venv/bin/uvicorn demo_api.app:create_app --factory --port 8000 &
uv run python scripts/monitor_soak.py VIDEO --minutes 30 --pid $! --data /tmp/soak

cd ../frontend
pnpm lint && pnpm exec tsc --noEmit && pnpm test && pnpm exec playwright test --workers=1

cd .. && ./dev.sh --check   # with the demo stopped
```

Run the held-out set only to check a finished change, and read only its totals.

## Limitations

- **Accuracy is far from the targets** on both sets; see below. The largest losses are people
  not shown at all (night footage at the detector; candidates never verified), standing confused
  with sitting and walking, and lying recall.
- **Verification delays and can miss.** Someone is counted about half a second after they appear
  (history is back-dated). A person who never moves and is detected below 0.8 is never counted;
  a thing detected at 0.8 or more, or that sways, is. 4 of 49 false tracks on development footage
  got through.
- **Bending is unmeasured**: no labelled footage has it.
- **Confidence is not calibrated**: it is agreement among recent poses, a guide for someone
  watching, not a probability.
- **Close-ups** (hips out of frame) give unknown postures; cameras near the ceiling (MCFD) are
  harder than eye level.
- **No real webcam** was available: live use was tested with Chromium's fake camera and recorded
  footage, not a camera in a real room.
- **One shared machine** without a GPU; speeds move with its load.
- The detector is unchanged; recall at night and for small, distant people is its limit.

## Acceptance criteria

Targets from the Phase 9A brief, measured on the held-out set unless said otherwise. No threshold
was changed after the held-out run, and nothing was excluded from it.

| Criterion | Target | Measured | Status |
|---|---|---|---|
| Person detection precision | ≥ 95% | Counted boxes, CAVIAR: **0.840** (Phase 8: 0.832). Person presence per second on the posture footage: **0.984** (0.931). Detector boxes: 0.786 | **PARTIAL**: met per second of presence, not per box |
| Person detection recall | ≥ 90% | Counted boxes, CAVIAR: **0.905** (0.886). Person presence per second: **0.681** (0.657); in history kept 0.773 | **PARTIAL**: met per box on five CAVIAR clips, far from it per second of household footage (night clips and ceiling cameras lose people at the detector) |
| Posture macro F1, labelled supported scenarios | ≥ 85% | **0.553** (0.545) over sitting, standing, walking, lying; unknown 9.0%, nobody shown 31.9%, coverage 59.0%; by group: GMDCSA24 day 0.554, night 0.389, MCFD 0.384; lying 0.205 (worse); bending not measurable | **FAIL** |
| Effective processing speed on documented hardware | ≥ 10 frames a second | Whole app: 14.2 to 20.9 with nobody, one or two people in four runs; seven people 7.6 and 11.5 (Phase 8: 13.2, 13.8); 30 minutes through the server: 11.7 (and 13.4) | **PARTIAL**: met for up to two people and over 30 minutes; one of two seven-person runs fell below on the shared machine |
| P95 end-to-end latency | ≤ 300 ms | Round trip (frame sent to answer received, over the WebSocket): 95% under 58 to 183 ms in every benchmark set; 132.7 ms over 30 minutes (slowest frame 615 ms). Camera capture and drawing are not included | **PASS**, under these conditions |
| No incorrect identity or history transfers in regression scenarios | none | 0 identity switches on both sets, before and after; 0 segments mixing two people (development identity clips); room and tracking regression tests pass (crossings, hiding, coats, candidates released or dropped, things that later move); 0 overlapping or misplaced intervals after 30 minutes | **PASS** in the regression scenarios; not verified in a real home |
| Stable continuous operation | ≥ 30 minutes | 30 minutes through the real server twice, no crash, no stall over 3 s, memory flat (+8.7 MB from minute 4); the first run found a history overlap, fixed and confirmed clean by the second | **PASS** |

Unknown rates, coverage and per-scenario results are in [Before and after](#before-and-after).

**Readiness.** The prototype runs end to end, locally, at a usable speed for a household, with
its own measurements and a validation mode that shows what it is unsure about. It is not
accurate enough to rely on: a third of the time someone is in view of a household camera, no
one is shown (mostly the detector at night and from the ceiling), and postures are right about
half of the labelled time (82% of the time a posture is given). Rules tuned on development
footage improved held-out footage only slightly, so further rule tuning is unlikely to reach the
targets; better person detection and posture evidence (a stronger detector or pose model, or a
learned posture classifier on body points) is where the gap is. Nothing here has been verified
with a real camera in a real home.
