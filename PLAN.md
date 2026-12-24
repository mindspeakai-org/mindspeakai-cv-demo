# Home activity and style recognition: demo plan

Record a person doing an activity 10-25 times, train on those clips, then recognise live
**who** is there, **what** they are doing, **whose style** it is, and whether someone is
mimicking someone else.

## Core idea: three questions, not one model

| Question | Signal | Approach |
|---|---|---|
| **Who** is it? | Face | Pretrained face embedding, enrolled from a few seconds of video |
| **What** are they doing? | Body and hand motion, plus the object held | Classifier trained on our clips |
| **Whose style** is it? | Motion only | Style model per activity, trained on our clips |

Mimicry is a comparison of the answers: face says Sam, activity is combing, style matches
Pritam, so "Sam, you're combing like Pritam."

**The style model must never see the face, clothes or room.** Otherwise it learns
"Pritam's shirt" instead of Pritam's style, and mimic detection fails.

## Pipeline

```
Webcam -> pose + hand landmarks -> normalize -> 2-4s windows
                                                 |-> activity
                                                 `-> style --.
Webcam -> face embedding -> identity -------------------------+-> decision
```

- Pretrained models do the heavy lifting; only small classifiers are trained on our clips.
- Normalize for body size, position and camera distance.
- Style features: tempo, stroke length and direction, hand used, starting side, smoothness, pauses.
- Never augment by mirroring: which hand is used is part of the style.
- "Unknown" is a valid answer for people, activities and styles.

## Repositories

| Repo | Role | Stack |
|---|---|---|
| `frontend/` | Dashboard: record, review, later train and live view | Next.js |
| `backend/` | API, storage, background processing | FastAPI, SQLite, local disk |
| `pipeline/` | Computer vision: landmarks, quality checks, later training | MediaPipe, OpenCV |

`backend` imports `pipeline` as a Python package from the sibling folder. `pipeline` knows
nothing about the API or database, so it can move to the hardware later.

## Phases

### Phase 1: Record and extract
- [x] Add people (consent required) and activities
- [x] Record N reps with a countdown
- [x] Extract pose and hand landmarks, flag bad takes
- [x] Replay clips with a skeleton overlay
- [x] Delete a person and all their data

- [ ] Record real people combing and check that the landmarks hold up

*Done when real clips replay with clean landmarks.* Built and tested with a sample photo as the
camera; the last item needs real people.

### Phase 2: Activity recognition
Combing, brushing teeth, plus "nothing" and lookalike clips.

- [x] Describe movement relative to the body (distance, position and frame rate don't matter)
- [x] Train from the dashboard, with accuracy measured on held-out sessions
- [x] Live view that stays quiet when unsure
- [ ] Record combing, brushing teeth and background clips of our own people, over 2 sessions each
- [ ] Works live on those people with few false triggers

*Done when it works live with few false triggers.* Built, but not yet proven on our own recordings.
On public clips of strangers it recognised 10 of 42 hair brushing clips and misreported 2 of 120
background clips; see `pipeline/README.md`. Filming from the front matters most.

### Phase 3: Identity and style
- [x] Enrol faces and recognise people live, keeping the name while their face is hidden
- [x] Learn each person's style per activity from movement alone, without using their build
- [x] Show who it is and whose style it looks like, separately
- [ ] Record 3 people doing the same activities over 2 sessions each
- [ ] Style names the right person on a session the model never saw

On public data (8 people, 27 actions, one session each) movement named the right person 80% of
the time and the wrong one 4%. That is encouraging, but not a test across days. Someone who isn't
enrolled was matched to somebody's style 42% of the time, so phase 4 must not treat a style match
alone as copying; see `pipeline/README.md`.

*Done when style identifies the person with the face ignored.*

This is the real test of the idea: if motion alone can't separate people, mimic detection
won't work. Get here quickly.

### Phase 4: Mimic detection
- [x] Say when a recognised person moves like someone else and unlike themselves, and what changed
- [x] Record deliberate copies, used only to test how well copying is noticed
- [x] Report copies noticed and false accusations after training
- [ ] Record people deliberately copying each other
- [ ] Copies trigger it and normal behaviour doesn't, on our own people

On public data, natural movement was never called copying (0 of 630 clips), and 45% of perfect
copies were noticed with 3 people and 3 recordings each. No data of real imitation has been tested
yet, and real copies are imperfect; see `pipeline/README.md`.

*Done when copies trigger it and normal behaviour doesn't.*

### Phase 5: Later
Mobile app, then an on-device version for the hardware.

- [x] Use the dashboard from a phone: installable, HTTPS, paired with a one-time code
- [x] Upright video, switching cameras, keeping the screen on
- [x] Pack trained models and faces as plain numbers for a device
- [x] Recognise from a camera with no server, and measure speed
- [ ] Try it on real iPhones and Android phones
- [ ] Choose the hardware and run `cvdevice benchmark` on it
- [ ] Native app, only if the installed web app isn't enough

On an Apple M4: 28 ms a frame and about 470 MB of memory. The aim is 15 frames a second, at least 8.

*Done when a phone can record and recognise, and the chosen hardware runs fast enough by itself.*

### Phase 6: Record over the internet
Invited people record themselves; only the owner sees everyone's clips, trains and uses Live.

- [x] One-time invite links, with consent, and no access to anyone else's data
- [x] Limits on uploads, clips, video length and disk use
- [x] Docker setup for the server (not yet built or run)
- [ ] Check the consent wording and decide how long recordings are kept
- [ ] Deploy: dashboard on Vercel, API on a server, both under one domain
- [ ] Measure Live and clip processing on that server

*Done when someone elsewhere can record usable clips from their own phone.*

### Phase 7: See the whole room
The base for understanding a home: who is there, what is around them, and later what they do with
it. Details, measurements and decisions are in [PERCEPTION.md](PERCEPTION.md).

- [x] Find every person, household object and pet in a frame, with one pretrained detector and
  no training
- [x] One observation format, shared by Python and TypeScript, that later steps can read instead
  of looking at the frame again
- [x] Monitor page: live boxes and counts from a camera or a video file, start, pause and stop,
  camera health and speed. Owner only
- [x] Measured on public household footage and on this computer
- [x] Follow each person from frame to frame (Phase 8)
- [x] Body points for everyone in view, from the people already found (Phase 8)
- [x] Follow objects within a session, and who is holding or using what (Phase 9C)
- [ ] Remember objects between sessions, and where things are in the room
- [ ] Measure on the chosen hardware and on our own rooms, with a real camera
- [ ] More than one camera

*Done when it reliably reports who and what is in a room, live, on the hardware.*

### Phase 8: Follow the people in a room
Each person followed, named when their face or the owner says so, with their posture and how long
they have held it, and a history the owner can correct. Details, measurements and decisions are in
[HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md).

- [x] Track people from frame to frame (ByteTrack-style, on the boxes already found, with the
  detector's weaker person boxes), with tentative, confirmed, lost and ended tracks
- [x] The room's state: occupied, empty, uncertain, paused or unavailable, with coverage gaps
- [x] Body points for each person on their own box, scheduled so it stays fast
- [x] Sitting, standing, walking, lying or unknown, for each person, smoothed over time
- [x] Enrolled faces name people, cautiously; the owner can assign, correct and clear
- [x] Segments: a track is split wherever continuity is uncertain, so a mix-up never moves
  anyone's history to someone else
- [x] Durations from timed intervals: nothing counted while paused or not watching
- [x] History: sessions, segments, posture and room intervals and events, kept 30 days, deleted
  with the person; recorded videos kept apart
- [x] Monitor page: people, timeline, history and today's totals
- [x] Repeatable evaluation of tracking, postures, timers and identity on labelled footage
- [ ] Doorway arrivals on real footage (built, experimental, tested only in simulation)
- [ ] Walking that is a step or two, and people standing with hidden legs (improved in Phase 9A)
- [ ] Postures for waist-up views, people at tables, bending forward, and lying under covers
  (people at tables and bending added in Phase 9A; waist-up and under covers still unknown)
- [ ] Faces in monitoring evaluated with enrolled people (Phase 9B: two research volunteers so far)
- [x] False tracks on things that look like people (clothes on a door): Phase 9A, mostly
- [x] Recognising someone again after they leave: by face, in Phase 9B
- [ ] The same across cameras
- [ ] Measure on our own rooms with a real camera, and on the hardware

*Done when it follows a household's people through a day with correct totals, on the hardware.*

### Phase 9A: Reliable human perception and tracking
Measure how reliable following people is, fix what the failures point to, and make it testable
live. Measurements, decisions and the acceptance status are in [PHASE_9A.md](PHASE_9A.md).

- [x] Development and held-out footage split before any change; baseline on both
- [x] Detection, counted boxes, person presence, identity switches, fragmentation, posture
  (with unknown and nobody-shown shares and coverage), speed, CPU and memory measured
- [x] Things that look like people are candidates until they move, change or are detected
  confidently; their history is held back, then kept or dropped
- [x] Walking measured from both sides of the box and changes of scale; standing and walking
  treated as one upright posture while they alternate
- [x] Bending; sitting with the legs hidden at a table; a confidence and a reason for each posture
- [x] Validation mode on the Monitor page: uncounted boxes, how sure each posture is, answer
  rate, round-trip times, tracker notes, a downloadable log
- [x] Continuous-operation test and 30 minutes through the real server
- [ ] Meet the accuracy targets (precision 95%, recall 90%, posture macro F1 85%): not met
- [ ] Bending measured on labelled footage
- [ ] Measure with a real camera in our own rooms, and on the device

*Done when the targets in PHASE_9A.md are met on held-out footage and a real room. Phase 9B
comes after.*

### Phase 9A.1: Perception accuracy
Find where accuracy is lost, compare better detectors and learned posture, and keep what measures
best. Results, experiments and the acceptance status are in [PHASE_9A_1.md](PHASE_9A_1.md).

- [x] Attribution: every labelled second charged to the stage that lost it (detector,
  threshold, verification, tracker, pose, unknown, smoothing, classification)
- [x] Ten detectors benchmarked on identical frames; D-FINE-N at 512 replaces YOLOX-Tiny
- [x] Still people counted by their face; a size change counts only if held; lying people's
  body points read turned
- [x] Learned posture (random forest, validated by person) where the rules say unknown
- [x] Walking threshold set from measured walking speeds; camera pans measured in full
- [x] A track back at once but elsewhere after vanishing beside someone starts a new segment
- [x] Experiment harness with ablations; fresh final test (CAUCAFall); frozen before testing
- [x] MediaPipe's library found without any path set; `cvdoctor` for missing dependencies
- [x] Scoring of labelled footage of our own (`--split own`), bending included
- [ ] Meet the accuracy targets (recall 90%, posture macro F1 85%, lying F1 80%): not met. On
  the fresh test, recall 0.737 → 0.827, macro F1 0.513 → 0.572, lying F1 0.460 → 0.575
- [ ] 10 frames a second with two people: 8.6 on the development laptop (Phase 9A: 14), as
  D-FINE-N costs 20 ms a frame more; try detecting on every other frame, or measure on the device
- [ ] Record and label our own rooms, as listed in PHASE_9A_1.md, and retrain on them
- [ ] Bending measured on labelled footage
- [ ] Measure with a real camera in our own rooms, and on the device

*Done when the targets are met on footage of our own rooms, held out by person. Phase 9B comes
after.*

### Phase 9A.2: Real-world data collection, household adaptation and performance
Practical local-first collection, annotation, dataset integrity, versioned posture training and
scheduling optimisations. Results and acceptance status are in [PHASE_9A_2.md](PHASE_9A_2.md);
non-technical recording steps are in [HOUSEHOLD_RECORDING_GUIDE.md](HOUSEHOLD_RECORDING_GUIDE.md).

- [x] Guided 20-scenario data collection studio (`/collect`), video upload, quality checks,
  rooms setup, and coverage/readiness dashboard
- [x] Human-in-the-loop video annotation studio (`/annotate`) with frame stepping, playback
  speed, keyboard shortcuts, bbox drawing, split/merge, provenance separation and SQLite persistence
- [x] Versioned dataset manifest, SHA-256 duplicate detection, reproducible participant/session
  splitting with locked `test_sealed`, leakage checks, local zip export/import and deletion impact
- [x] Enhanced v2 posture features, grouped-CV comparison (`rf_v1`, `rf_v2`, `extratrees_v2`,
  `hgb_v2`), temperature calibration, regression gates, versioned registry and rollback
- [x] Detector scheduling (`always`, `every_2`, `every_3`, `motion`, `uncertainty`, `adaptive`)
  with fresh-only observation integrity; `uncertainty` reached 16.18 FPS with two people in the
  benchmark against 8.38, but no faster in the running program (10.74 against 10.65), so it stays off
- [x] 7-step Household Workflow readiness card on Overview (`/`)
- [ ] Collect and label real household recordings using the guided studio
- [ ] Meet recognition targets on a sealed household final evaluation split (NOT EVALUATED yet)

### Phase 9A.4: Prototype freeze and pilot readiness
One command to start it, the whole first run made to work, and what was found on the way. Evidence
and what is still unproven are in [PHASE_9A_4.md](PHASE_9A_4.md).

- [x] `./start.sh`: installs, checks, builds, runs, restarts what stops, and stops cleanly
- [x] The first run, from an empty computer to monitoring with one's own model, walked in a real browser
- [x] Testing a model on kept-back footage; deleting someone deletes their household footage
- [x] Nothing leaves the computer: MediaPipe's reports to Google are blocked
- [x] Names no longer pass to whoever comes next, except where nothing seen could tell
- [x] Restart after a kill, and failing clearly when parts are missing
- [ ] A 60-minute run in one session (stopped after 18.5 minutes, when 9B took priority)
- [x] Pilot documents, a report to send for help, and a release candidate manifest
- [ ] Try it with a real camera in a real room ([PILOT_TEST_CHECKLIST.md](PILOT_TEST_CHECKLIST.md))

### Phase 9A.5: Household data and validation
- [ ] Record and label the pilot ([PILOT_DATA_COLLECTION_PLAN.md](PILOT_DATA_COLLECTION_PLAN.md))
- [ ] Train on it, and test on another day's footage
- [ ] Bending, and lying under a blanket: the weakest postures so far

### Phase 9B: Recognising people and remembering them
Names across a room, arrivals and departures, and a history for each person. How to demonstrate it,
what was shown and what is unproven are in [PHASE_9B.md](PHASE_9B.md).

- [x] Enrolling from several angles, from the camera, photos or a video; adding to it; removing it
- [x] Faces compared from 24 pixels wide, several looks together; before, faces across a room were ignored
- [x] Names withdrawn when people cross; clothes only ever say *probably*, and are never saved
- [x] Who is present, how sure, time in the room, arrivals and departures, on the Monitor page
- [x] A history for each person: first and last seen, visits, time in each posture, sessions
- [x] The scenario from start to finish in the real program, with recorded footage of two people
- [ ] Two enrolled people together, crossing, with a real camera
- [ ] People who look alike, and more than two people enrolled

*Done when the demonstration in PHASE_9B.md works in a real room with no name on the wrong person.*

### Phase 9C: What people do with things
Who reaches for, picks up, holds, carries, appears to drink from and puts down what, live and with
reasons. What was shown is in [PHASE_9C.md](PHASE_9C.md), how it works in
[ACTION_RECOGNITION.md](ACTION_RECOGNITION.md), and how to demonstrate it in
[ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md).

- [x] Things followed with a number for the session, and what was seen kept apart from what is only thought
- [x] Fingers read only when a hand is near something, and only for the person whose hand it is
- [x] Reaching, picking up, holding, carrying, drinking-like movement, putting down, letting go
- [x] Phones, books, laptops, waving, hand to the face, mouth or head
- [x] Actions and their reasons on the picture, on cards, in the timeline and in the history
- [x] Holding, drinking and reaching recognised on real video, through the real page
- [ ] Record the eight clips in ACTION_DEMO_GUIDE.md, and the whole demonstration on real video
- [ ] Picking up, carrying and putting down shown clearly on real video
- [ ] A detector taught the household's bottles, cups and phones: not finding them is the main limit
- [ ] 10 frames a second with two people (9 to 9.7 now, 5 to 5.6 on battery)
- [x] Combing and own activities on the Monitor page (Phase 9D). Brushing teeth has to be taught

*Done when the demonstration in ACTION_DEMO_GUIDE.md works in a real room, from walking in to leaving.*

### Phase 9D: What people do when the thing isn't seen
Drinking, eating and combing told from movement and pictures when no bottle or brush is found, and activities
taught at home, on the Monitor page. What was gained is in [PHASE_9D.md](PHASE_9D.md), how it works in
[MULTIMODAL_ACTION_RECOGNITION.md](MULTIMODAL_ACTION_RECOGNITION.md), and how to teach it in
[ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md).

- [x] The last 0.5 to 8 seconds of each person's movement in numbers, and a random forest that reads them
- [x] A pretrained video model (MoViNet-A0-Stream) on one person at a time, beside the frames, while a hand is up
- [x] The detector's second, closer look at busy hands: measured, then made larger and limited to what it gets right
- [x] Evidence counted for and against: strong, possible, uncertain, or nothing said
- [x] Drinking recognised in 12 of 32 development scenes against 4 for Phase 9C, and in 49 of 120 against 11
- [x] The activity, its object, for how long, how well supported and what came before, on each person's card
- [x] Each way of recognising switched on and off, and what each makes of somebody, on the Monitor page
- [x] Own activities: recorded, the right part chosen, taught, checked, switched on, off, and back
- [ ] Record drinking, eating and phones at home, with a real camera, and measure on that
- [ ] An activity taught by the people who live there; brushing teeth first
- [ ] Eating: most of it is still missed, and some is taken for drinking
- [ ] A phone at the ear is only *a hand at the ear* when the phone isn't found

*Done when, in a real room, somebody who drinks from a bottle the detector misses is more often than not said to
be possibly drinking, and an activity recorded one day is recognised the next.*

### Phase 9D.1: Recognising objects
A mouse, a keyboard, a clock and a bag held up to the camera, and not only a phone; and a page that shows why
something was or wasn't recognised. What was gained is in [PHASE_9D_1.md](PHASE_9D_1.md), how it works in
[OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md), and how to use the page in
[OBJECT_INSPECTOR_GUIDE.md](OBJECT_INSPECTOR_GUIDE.md).

- [x] One list of kinds, 22 of them followed, each with its own limit; people's limits as they were
- [x] What the detector only suspects is looked at from nearer, and shown once it is believed
- [x] Names that follow from all recent evidence, can be corrected, and are left open when in doubt
- [x] Object Inspector: candidates and reasons, crops, speed, ways compared, a guided test, judgements with export
- [x] The camera's picture chosen, and what is asked, given and sent shown
- [x] D-FINE-N and D-FINE-S compared on the same photos and clips
- [ ] The six objects with a real camera: the guided test
- [ ] A mouse under a hand, and bags: both are still weak
- [ ] The detector taught this household's things, if the test shows that it is needed

*Done when, in the guided test, each of the six objects held up to the camera is shown and kept, or is said to be
unknown if it is a pouch, and nothing is shown with empty hands or at the window.*

## Recording rules

- 25 reps per person per activity over **2-3 sessions**, with different clothes, lighting and angles.
- Test on a session the model never trained on; otherwise accuracy is misleadingly high.
- Record background clips: doing nothing, scratching your head, adjusting glasses.
- First scope: 3 people, 2 activities (combing, brushing teeth).

## Risks

- **Similar styles:** some activities may not vary enough between people.
- **Combing vs touching hair:** landmarks can't see the comb; may need an object or image signal.
- **Hidden hands:** hands go behind the head when combing, so camera placement matters.
- **Privacy:** faces and movement patterns can be biometric data. Local processing, consent and
  real deletion from day one. Phase 6 gives up local processing for invited contributors, so they
  must be told and agree first.
- **Licences:** check before shipping. InsightFace pretrained models are non-commercial;
  Ultralytics YOLO is AGPL unless licensed, which is why the room detector is YOLOX (Apache-2.0).
  COCO, which it learned from, has its own image terms; see PERCEPTION.md.
