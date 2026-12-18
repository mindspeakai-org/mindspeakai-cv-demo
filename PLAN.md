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
- [ ] Follow each person and object from frame to frame (tracking), then remember them
- [ ] Body points for everyone in view, from the people already found
- [ ] Who is holding or using what, and where things are in the room
- [ ] Measure on the chosen hardware and on our own rooms, with a real camera
- [ ] More than one camera

*Done when it reliably reports who and what is in a room, live, on the hardware.*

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
