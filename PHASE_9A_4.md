# Phase 9A.4: prototype freeze and pilot readiness

The prototype can be started with one command and used in a room today: set up, record, label,
train, test, monitor and review. **It has not yet been tried with a real camera or on household
footage**, so how well it recognises people at home is unknown. No new perception models or
architectures were added, and Phase 9B was not begun. Nothing was committed.

## Readiness

| Area | Ready? | Evidence |
|---|---|---|
| Installation | **Yes**, on this computer | `./start.sh` installs, checks, builds and runs everything. Port in use, missing or damaged model, damaged database, second start and Ctrl+C all tried. A brand-new computer was not |
| First run | **Yes** | Every step from an empty start to monitoring with one's own model, in a real browser, on real footage: [`check-first-run.cjs`](check-first-run.cjs). Also with networking removed |
| Camera | **Software yes, physical camera pending** | Development footage played to the browser as a webcam; unplugging and reconnecting tested in the browser suite. No physical camera was used |
| Recording | **Yes** | A 20-second take from that webcam is kept at 1280×720, 30 frames a second, 19.97 s long. Uploads convert to the same format |
| Annotation | **Yes** | Suggestions count only once confirmed; labels survive a restart and are deleted with the recording |
| Training | **Yes, for a first model** | Trains from two people's labelled clips. A model that fails its checks can't be activated: with 10 clips it scored 0.691 against a floor of 0.70 and was refused; with 15 it passed |
| Monitoring | **Yes, with weak spots** | Walking and standing are read well, sitting fairly, **lying unevenly, bending mostly missed** ([below](#live-camera-operation)) |
| Privacy | **Yes** | Nothing leaves the computer while it runs, after two fixes. Deletion and consent tested ([below](#privacy-and-data-integrity)) |
| Stability | **Partly** | 18.5 minutes of monitoring without an error, memory level at about 760 MB. **The 60-minute run was not finished**: it was stopped when Phase 9B took priority |
| Independent evaluation | **No** | There is no household footage. The tool for it works; the evidence doesn't exist yet |

## What you must do next

1. **Free space on drive C:.** Windows has about 7.6 GB left, though the Linux side claims over 800.
   Aim for 10 GB or more free. The program stops accepting recordings below 2 GB.
2. **Place the camera** at 1.5 to 2 metres, in a corner, head to feet in view. Mark the spot.
3. **Run `./start.sh`**, open <http://localhost:3000/check> in Chrome or Edge on Windows, and allow the
   camera.
4. **Do [PILOT_TEST_CHECKLIST.md](PILOT_TEST_CHECKLIST.md)** with two people. This is the first test
   with a real camera.
5. **Record sessions 1 and 2** of [PILOT_DATA_COLLECTION_PLAN.md](PILOT_DATA_COLLECTION_PLAN.md)
   (daylight and evening), then **session 3, the test, on another day**.
6. **Label, train, and test** as in [PILOT_QUICKSTART.md](PILOT_QUICKSTART.md).
7. **Decide about saving the work.** Four repositories hold uncommitted work that exists only on this
   laptop.

## The audit

**`PHASE_9A_3.md` was not found**: not in this folder, the other project folders, or any local or
remote branch. This phase builds on the code as it stood, which matches Phase 9A.2. If 9A.3 was done
elsewhere, it is not in here.

What didn't work as described, all fixed:

| Found | Now |
|---|---|
| **Testing a model on kept-back footage didn't exist.** The overview ticked that step when there was enough data, and showed the training score as the evaluation | **Test** on the Train page scores a model through the whole program, next to the shipped one, on footage it never saw |
| **Deleting a person left every household video of them.** Names in recordings were free text | Everyone filmed is chosen from People; deleting them deletes their footage, labels and scores |
| **Two people could never be tested**: the split was by person, and needed three | Split by session: the same people on another day, and the result says that is what it is |
| Recordings kept the browser's uneven frame rate, so labels and pictures drifted apart | Converted to a steady 30 frames a second |
| With two people in view, the nearer one was learned as whatever the label said | Labels with several people need a box round the one they are about |
| A model was put to use as soon as it was trained, without being compared with the shipped one | Trained, tested, then activated by hand; compared with the active model |
| Footage deleted during training was still learned from | The model is thrown away |
| An import could overwrite a recording, or stop half done | All or nothing; never replaces what is there |
| On Windows, phones couldn't reach the program, and nothing said why | `./start.sh --phone` says what to run |
| On Windows, free disk space was read from the wrong disk (over 800 GB instead of 8) | The Windows drive decides |
| Phase 9A.2's claim of 16.2 frames a second with two people | True in a benchmark only. In the running program it gained nothing, so it stays off |

## One command

| Command | Does |
|---|---|
| `./start.sh` | Installs what is missing, checks the computer, models and saved data, builds the dashboard if it changed, runs everything, restarts a part that stops, and ends cleanly on Ctrl+C |
| `./start.sh --check` | Tries it out on throwaway data and stops |
| `./start.sh --phone` | For a phone's own browser |

Tried: a first start with empty data; a second start while running; a port in use; a model missing with
no internet; a damaged model; a damaged database; the backend killed (restarted by itself); the window
closed; Ctrl+C (stopped in 0.3 s).

**A model missing while monitoring, with no internet:** without body poses or faces, monitoring goes on
and the page says what is missing and what to do. Without the detector it stops, and says to run
`./start.sh` again, which checks the models.

**Phone mode** was started and reached over the network: a phone that isn't paired gets the empty page and
no data. No real phone was used.

**Killed without warning while monitoring**, then started again: at most about 7 seconds of history
lost, sessions closed properly, the day's totals equal to the intervals (62.7 s), database intact.

## The first run

Walked by a real browser through the real program on throwaway data. The camera was development
footage played as a webcam, and 15 more clips were uploaded. This is a check that the steps work, **not a
measure of accuracy**.

| Step | Result |
|---|---|
| Overview says what to do first; camera check; report downloaded | Works |
| Room, and two people with their agreement | Works; refused without the agreement |
| Webcam recording | 20 s at 1280×720; refused without a person or consent |
| Suggest, confirm, delete a label | Works; suggestions alone count for nothing |
| 15 uploads labelled, 4 of them kept back | Works; leakage check passes |
| Train, test, activate, roll back, activate | Works; tested on 25.8 labelled seconds of the same people |
| Monitor, stop, review the history | Works; 7.9 frames a second on a laptop also running the browser and other people's jobs |
| Delete a recording, then a person | The model is marked; all footage of the person is gone |

To repeat it: `node check-first-run.cjs PLAN.json CAMERA.mjpeg SCREENSHOTS` against a running
`./start.sh` with an empty `DEMO_DATA_DIR`.

## Live camera operation

**Validation with a physical camera is pending.** This computer has a webcam, but switching it on would
have filmed whoever was in front of it without their knowledge. What follows is development footage,
**already used while building**, so it shows that things work, not how well they will at home.

| Situation | What happened |
|---|---|
| Entering and leaving; empty room | Occupied, empty, occupied again, all right. In a minute of nobody, 1 frame of 600 showed someone |
| Standing | Right in 100% and 98% of the frames of two clips |
| Walking | 92% and 85% |
| Sitting | 53% and 80% |
| Lying down | 96% in one clip, **0% in the other** (shown as sitting) |
| Bending | **0% and 11%** |
| Hidden for 1.5 s while walking | Room stays occupied; the person gets a new number |
| Multiple people | Two people side by side both shown sitting; three people followed apart |
| Two people crossing and dancing | The name was on the wrong person in 3 of 10 frames. **After the fix below: 0 of 7** |
| Camera paused for 10 s, then lost for 5 s | The breaks aren't counted: 17.5 s of sitting without them, 17.3 s with, 16.9 s labelled |

"Empty room" and "hidden" are made-up pictures: a clip's background, with camera noise.

**Bending and lying were not tuned on these clips.** In one the detector loses the person as they bend
in a dim room; in the other bending is read for half a second, less than the page waits for. Your own
recordings of both are the remedy, which is why the plan asks for more of them.

## Reliability

**The 60-minute run was stopped after 18.5 minutes**, when the priority changed to Phase 9B. This is what
those minutes showed, with the final 9A.4 code, `./start.sh`, and a two-minute loop of development footage,
on a laptop whose load from other people's jobs rose to 21.

| Measure | Result |
|---|---|
| Pictures analysed | 10,038, 9.3 a second (13 a second while the laptop was quiet) |
| Dropped | 38% of the 15 a second the page would like |
| Time to an answer | P50 81 ms, P95 207 ms, P99 407 ms; the first took 14 s, loading the models |
| Detector | Ran on every picture |
| Processor | 6.2 of 12 threads on average |
| Memory | 860 MB at most, then 755 to 765 MB for the last 14 minutes |
| Database | 0.7 MB an hour |
| Tracks for each two-minute loop | 7 to 12, not rising |
| History | Sound: no overlapping intervals, none outside its stretch, none left open |
| Errors; connections outside this computer | None; none |

**It was not one continuous session, but 32.** This computer's Linux clock jumps back 1.5 seconds about
every 31 seconds (measured separately), and a camera whose time goes backwards is taken for a new
session. The test script timed its pictures with that clock. The dashboard doesn't: it uses the browser's
steady clock, so its sessions aren't cut. The longest run in one session is still the 30 minutes of
Phase 9A.

## Privacy and data integrity

**Two things did leave the computer, and no longer do:**

- **MediaPipe reported to Google.** The library that reads body poses sends usage reports to
  `play.googleapis.com` each time it is used. Decoded, a report held the MediaPipe and Python versions,
  the operating system, the task, and counts and timings: **no pictures, body points or names**. Google
  would also see the computer's internet address. **Earlier runs on this computer while online will have
  sent them.** MediaPipe has no switch for it, so the program now sends them nowhere
  ([`network.py`](pipeline/src/cvpipeline/network.py)); a test fails if a new version gets round that.
  Background: [MediaPipe's privacy notice](https://developers.google.com/edge/mediapipe/solutions/privacy),
  [issue 6291](https://github.com/google-ai-edge/mediapipe/issues/6291).
- `pnpm`, which installs the dashboard's packages, asked `registry.npmjs.org` once a day whether it was
  up to date. The setting meant to stop that was the wrong one.

Checked in a network of its own, with every name lookup recorded: starting normally and opening every
page now asks for nothing. The browser you open it in makes its own connections, as it always does.

| Question | Answer |
|---|---|
| Local by default? | Yes. It listens only to this computer, and works with networking removed |
| Consent | Nobody can be recorded who isn't under People with their agreement; a person's name can't be taken off footage of them |
| Deleting a recording | Its video, labels, suggestions, features and scores go. If cut short, the next start finishes it |
| Deleting a person | The same for every recording they are in, plus their face and history. If cut short, they stay listed and it can be repeated |
| Models that learned from it | Marked for retraining, no longer naming them, not activated or tested again. **One in use stays in use** until you roll back or train again |
| Test footage | Never used for training. A model is refused a test on its own footage, its session, or if any of its footage has since been deleted |
| Used-up datasets | CAUCAFall and the Phase 9A held-out set were not used as evidence. The two reserved sets were not opened |
| Names passing to someone else | Three ways this could happen were found and fixed. One can't be: someone who takes a person's place within 2 seconds (3 if the pictures stall), or their seat within 5, and never shows their face |

### What an independent review found

A second reviewer went through the data-handling code without seeing these conclusions, and found twelve
problems. Eleven were fixed, and each now has a test. The twelfth was the README promising
that deleting someone deletes household models that learned from them: the README was wrong, and now
says what happens. The most serious:

- After a crash at the wrong moment, `./start.sh` could call a healthy database damaged and advise moving
  it away, losing everything. It now repairs what the crash left, as SQLite is made to.
- Deleting a person, if interrupted, could leave their footage with no way to delete it.
- A website could have read everything by pointing its own name at this computer (DNS rebinding). Only
  `localhost` is now answered.
- A dataset import that failed could leave videos behind that nothing listed.

## Pilot package

| File | For |
|---|---|
| [PILOT_QUICKSTART.md](PILOT_QUICKSTART.md) | From starting it to reading the history |
| [PILOT_DATA_COLLECTION_PLAN.md](PILOT_DATA_COLLECTION_PLAN.md) | What to record, how often, where the camera goes, and when it is complete |
| [PILOT_TEST_CHECKLIST.md](PILOT_TEST_CHECKLIST.md) | 21 things to try with a real camera |
| **Check → Download the report** | A file to send for help: versions, settings, counts, timings and types of errors. No pictures, faces, body points, names, notes, room names or folders |

## Release candidate

[RELEASE_CANDIDATE.json](RELEASE_CANDIDATE.json) lists every uncommitted file in the four repositories
with its checksum, the commits they stand on, dependency and model versions with checksums, settings,
database version (1), hardware, and how evaluation is set up. To see whether anything changed since:

```sh
backend/.venv/bin/python release.py --check
```

This phase's code and its manifest were also saved outside the repositories, in
`/home/masa84/cv/phase9a4-work/final-9a4/`, before Phase 9B changed anything. The manifest in the
repository is regenerated as the code changes.

## Validation

On the final code:

| Check | Result |
|---|---|
| Pipeline tests | 274 passed (238 before this phase) |
| Backend tests | 172 passed (131 before) |
| Dashboard unit tests, lint and types | 37 passed (35 before); clean |
| Browser tests against the production build | 24 passed, including the camera unplugged and the backend lost and found |
| `./start.sh --check` and `./dev.sh --check`, real models on real pictures | Passed |
| Dashboard builds, for the computer and for a phone | Built |
| The first run, start to finish | Passed. **Before the last three small fixes** (below), which the suites cover |

JEV, the review these repositories ask for, gives a risk rating and two probabilities:

| Change | Risk | Security-sensitive | Needs tests |
|---|---|---|---|
| Backend, whole phase / later fixes | high / high | 0.87 / 0.95 | 0.67 / 0.54 |
| Pipeline, whole phase / later fixes | high / medium | 0.93 / 0.31 | 0.61 / 0.49 |
| Dashboard | high | 0.49 | 0.72 |
| Launchers and manifest | medium / low | 0.65 / 0.44 | 0.62 / 0.48 |
| The last three fixes | medium | 0.28 | 0.36 |

The backend and pipeline scores are high because the changes are about consent, deletion, imports and
who may connect. That is why they also had the independent review above.

**The last three fixes** came from trying a slow computer and missing models: a computer
slower than two pictures a second would have looked for faces at every one of them, and one slower than
a picture every two seconds would have taken everyone for newcomers each time. A missing model now says
what to do about it, on the page and in the log.

## Limits

- No accuracy at home is claimed. The last fresh test, in Phase 9A.1, missed its targets, and nothing
  since has measured it again on fresh footage.
- About 8 to 13 frames a second on this laptop, using over half of it. Other heavy programs slow it down.
- A test with the same two people says nothing about anyone else.
- The first build of the dashboard needs the internet, for a font.
- Confirmed suggestions are recorded as `ai_corrected` even if nothing was changed.
- The Docker setup for the internet has still never been built.
