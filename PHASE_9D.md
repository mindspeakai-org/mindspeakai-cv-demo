# Phase 9D: Recognising what people do when the thing isn't seen

**Phase 9D recognises more drinking scenes, with more false alarms.** On the same 64 development
clips, it flagged 12 of 32 drinks, up from 4, and flagged 3 of 32 other activities as drinking,
up from zero. Five of the 12 detections were uncertain. The prototype runs locally on Monitor.
Independent household accuracy remains unmeasured.

- [Start it](#start-it)
- [What was gained](#what-was-gained)
- [What works, and how that is known](#what-works-and-how-that-is-known)
- [What was built](#what-was-built)
- [The video model, and why this one](#the-video-model-and-why-this-one)
- [What was shown on real video](#what-was-shown-on-real-video)
- [Is the closer look worth it?](#is-the-closer-look-worth-it)
- [Speed and memory](#speed-and-memory)
- [Checks](#checks)
- [Limits](#limits)
- [Privacy](#privacy)
- [Next](#next)

How the evidence is put together is in
[MULTIMODAL_ACTION_RECOGNITION.md](MULTIMODAL_ACTION_RECOGNITION.md), how to teach it activities of your own
in [ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md), and how to demonstrate it in
[ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md).

## Start it

```sh
./start.sh              # then http://localhost:3000/monitor
./start.sh --check      # checks this computer and plays a test pattern through it
```

Nothing new is installed. The video model (15 MB) is fetched with the others at the first start. To fetch it
by itself, or to see what is there:

```sh
cd pipeline
uv run cvdoctor --download
uv run cvdoctor
```

**To see Phase 9C again,** open **How activities are recognised** on the Monitor page and leave only *Things
and hands* switched on.

## What was gained

In the larger development comparison, Phase 9D flagged 49 of 120 drinking scenes against 11
for Phase 9C. In 33 of the 49, it found no container in the hand. It also flagged 9 of 336
other scenes as drinking, all of them eating. None of those nine was strongly supported.

These are saved development results. The current interaction, fusion and comparison files
differ from the recorded checksums for the 64-clip run. The numbers below describe that
run, and have not been reproduced against this exact revision.

### Each way by itself, and all together

The same 64 scenes as in Phase 9C's document, the same frames for every way:

| | A. Phase 9C | B. With movement | C. With the closer look | D. With the video model | E. All of it |
|---|---|---|---|---|---|
| **Drinking** told, of 32 scenes | 4 | 5 | 5 | 12 | **12** |
| … strongly supported, possible, uncertain | 2, 0, 2 | 4, 0, 1 | 2, 0, 3 | 3, 2, 7 | 4, 3, 5 |
| … with nothing found in the hand | 0 | 0 | 0 | 7 | 7 |
| **Said to be drinking**, of the 32 others | 0 | 0 | 0 | 3 | 3: two who eat, one who smokes |
| A drink told as *eating* | 0 | 0 | 0 | 1 | 1 |
| **Combing** told, of 8 | 0 | 0 | 0 | 6, all uncertain | 5, four of them possible |
| **Smoking** told as *a hand at the mouth*, of 8 | 0 | 0 | 0 | 2 | 2 |
| **Eating** told, of 8 | 0 | 0 | 0 | 0 | 0 |
| People **talking** of whom nothing is said, of 8 | 7 | 8 | 7 | 8 | 8 |

The video model finds the drinks. Movement makes what it says surer, or keeps it from being said. No drink that
Phase 9C told is lost. Its own count, 4 of 32 and none false, came out the same as in its document.

### All the development scenes

| 456 scenes | A. Phase 9C | E. All of it |
|---|---|---|
| **Drinking** told, of 120 | 11 | **49** |
| … strongly supported, possible, uncertain | 7, 0, 4 | 14, 16, 19 |
| … nothing said at all | 83 | 65 |
| **Said to be drinking**, of the 336 others | 0 | 9, all of them eating: 7 as possible, 2 as uncertain |
| **Eating** told, of 79 | 0 | 10, and 6 more as *a hand at the mouth* |
| **Combing** told, of 73 | 0 | 36 |
| **Smoking** told as *a hand at the mouth*, of 84 | 0 | 29 |
| People **talking** of whom nothing is said, of 100 | 95 | 91 |
| Something else **taken for a phone**, and told as using it | 10 | **11** |
| Other wrong claims | 1: a closed book, told as being looked at | 3: the same, a smoker taken for eating, a smoker for combing |
| From the start of a drink until it is told, median | 0.5 s | 0.6 s, at most 1.7 s |

**What the 49 were told from:** movement and pictures 17, pictures alone 16, the thing and pictures 6, all three 5, the
thing alone 5. One drink that Phase 9C told as uncertain is told no longer: nothing in the pictures looked like it.

**The phones** were checked by looking at every scene in which one was told: cigarettes mostly, a pipe and a compass.
Only one of the 12 was a telephone. The detector made these mistakes before too, and the pictures don't
correct them: somebody on the phone looks like a smoker to the video model.

**How far to trust this.** The scenes are from films, 2 to 3 seconds long and 240 lines high (HMDB51, only the part kept for
development). Each was judged by small models that never saw its film, but the limits were set by looking at the same
scenes. So these are comparisons, **not an independent measure of accuracy**. The labels were taken as they are.
To repeat it, see [the guide](ACTIVITY_MODEL_GUIDE.md#teach-the-models-that-come-with-it-again).

## What works, and how that is known

*Real video* means the result was compared by eye with the footage. *Synthetic* means automated tests with
made-up body points, boxes and model answers: they show that the rules do what they should, not how often
they are right in a room. Neither is a measured accuracy.

| Capability | Status | Remarks |
|---|---|---|
| Drinking, with the bottle or cup in view | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Told with the thing, and up to *strongly supported* |
| Drinking, with nothing found in the hand | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | As *possible* or *uncertain*, naming no thing. More than half of the short film scenes are still missed |
| Reaching, picking up, holding, carrying, putting down | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | As in Phase 9C: only when the thing is found. Carrying and putting down with one backpack |
| A hand at the mouth, when it can't tell what for | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| A hand at the ear | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | On one phone call. Wrong in two other clips |
| Eating | **PARTIALLY IMPLEMENTED** | 10 of 79 film scenes, and never yet at home. Some of it is taken for drinking |
| Combing or brushing hair | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | In films. No home footage of it |
| Using a phone, using a laptop | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Told of two women and of one man. Other things in a hand may be taken for a phone: see [Limits](#limits) |
| Looking at a book | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | In half of the tries. A closed book in the hand can be told as looked at |
| Phone near the ear | **PARTIALLY IMPLEMENTED** | Told rightly in one film scene, with a telephone of 1949. At home the phone wasn't found, and the call was told as *a hand at the ear*. Cigarettes are often taken for one: see [Limits](#limits) |
| Waving; hand moving about the head | **IMPLEMENTED AND VERIFIED WITH SYNTHETIC TESTS** | In films, clapping and combing can look like them |
| Brushing teeth | **NOT IMPLEMENTED** | It can be [taught](ACTIVITY_MODEL_GUIDE.md) |
| Activities of your own: from recording to switching on, off and back | **PARTIALLY IMPLEMENTED** | Every step works with real clips. What was learned from them [didn't pass its checks](ACTIVITY_MODEL_GUIDE.md#teach-an-activity), and wasn't switched on. No household has recorded one yet |
| Posture and several activities at once, each with its own person | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| How sure it is, and why | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| The video model beside the frames, and doing without it | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Missing, damaged or slow, it stops nothing else |
| The closer look | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Helps with books, and with phones near the camera. It found no bottle surely |
| Cards, the panel with its switches, history | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | With footage played to the browser as if by a webcam. **No physical camera was used** |

## What was built

| Part | What it does |
|---|---|
| **Movement** (`movement.py`, `movement_model.py`) | Describes the last 0.5, 1, 2, 4 and 8 seconds of somebody's body points in numbers that don't depend on distance or frame rate, and a random forest that says what they look like |
| **Pictures** (`video_actions.py`) | Cuts out one person at a time, paints others over, and shows them to a video model in a thread of its own |
| **A closer look** (`closer.py`) | Runs the detector a second time on the square round a busy hand, at full resolution |
| **Putting it together** (`fusion.py`) | Which kinds of evidence speak for something, against it, or have nothing to say, and what follows |
| **When each is asked** (`interactions.py`) | Phase 9C's engine, with the others added. With them switched off it does exactly what it did |
| **Your own activities** (`custom.py`; backend `training.py`, `store.py`) | From clips you record to a version you switch on, off, or back |
| **Monitor page** | The activity, its object, for how long, how well supported and what came before, on each person's card. A closed panel, **How activities are recognised**, with a switch for each way and what each makes of everybody |
| **Clips and Train pages** | Which part of a clip shows the activity; the versions, what they scored, and their switches |
| **Measuring** (`evaluation/action_learning.py`, `actions_compare.py`) | Teaches the two small models again, and compares the ways on the same frames |

The table of clips gains two columns when the program starts, for which part of one is used. Nothing
existing in the database changes.

### Decided on the way

- **Evidence is counted, not averaged.** The three ways give scores that can't be compared. What agrees decides,
  and what speaks against it.
- **Not finding a bottle is not evidence against drinking.** It is what usually happens.
- **The movement forest alone never says anything.** Drinking, eating and smoking couldn't be told apart from
  body points: with everything to hand, eating was right in 0 of 73 clips.
- **A video model that sees one picture at a time**, not one that needs a whole clip again. Clips of 16
  pictures in the background slowed the detector from 44–50 to 71–92 ms a frame.
- **The closer look was measured, and then changed, twice.** Its square was too small for a book, and it took a
  fist or a brush for a remote control. And it looked in every frame at a phone that was being followed
  already. See [below](#is-the-closer-look-worth-it).
- **One glimpse isn't enough.** In one film scene food was taken for a glass in a single frame, and that made a
  false *drinking* look well supported. In another clip a hand was seen near the face in single frames, and a man with a
  newspaper was *combing his hair*. A glass takes two frames now, and combing a hand that stays.
- **A glass doesn't decide by itself.** A woman with a phone before her face, and a glass on a shelf behind her, was
  *drinking*, though the pictures found eating and smoking likelier. It counts now only if they find drinking
  the likeliest.
- **Combing asks for more than it first did.** Of 73 film scenes of it, 36 are told now, where 42 were. In
  return a man with a bottle across the room, one with a book and one with a newspaper are no longer said to comb.
- **No model for brushing teeth, reading or phones.** There were no labelled clips that may be used for
  the first. For the others the video model's own classes were wrong on ordinary home footage.
- **Taught activities are never switched on by themselves**, however well they did.

## The video model, and why this one

| Model | Accuracy as published | Cost | Licence | To be had as |
|---|---|---|---|---|
| **MoViNet-A0-Stream** | 72.1% of Kinetics-600 | 2.7 GFLOPs for 50 frames, 3.8M parameters | Apache-2.0 | **A ready ONNX file. No new library** |
| MoViNet-A1-Stream | 76.5% of Kinetics-600 | 6.0 GFLOPs for 50 frames | Apache-2.0 | TensorFlow files only |
| X3D-XS | 69.1% of Kinetics-400, 30 views | 0.9 GFLOPs a view, 3.8M parameters | Apache-2.0 | PyTorch weights: needs PyTorch to convert |
| X3D-S | 73.3% of Kinetics-400, 30 views | 3.0 GFLOPs a view, 3.8M parameters | Apache-2.0 | The same |
| YOWOv2-nano | About 12.6 mAP on AVA | 1.3 GFLOPs, 3.5M parameters | MIT | PyTorch weights, no longer maintained |

**MoViNet-A0-Stream was chosen** because it costs one short run a picture instead of a whole clip each time, its
file runs in the OpenCV that is already installed, and its licence allows use. Only this one was downloaded and
run. The other figures are from their authors:
[MoViNet](https://arxiv.org/abs/2103.11511), [X3D](https://arxiv.org/abs/2004.04730),
[X3D weights](https://pytorchvideo.readthedocs.io/en/latest/model_zoo.html),
[YOWOv2](https://arxiv.org/abs/2302.06848). Where its file comes from, step by step, is in
[ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md#the-models-that-come-with-it).

**What it knows.** Of its 600 classes, *drinking shots*, *sipping cup*, *tasting beer*, *eating …* (many),
*brushing hair*, *smoking* and *waving hand* are of use. There is no plain *drinking*, and nothing for picking
up, putting down, carrying or using a laptop. So a small layer, taught here with labelled film clips, turns its
answers into the few kinds that are claimed.

**How well its answers tell these apart**, on 1,241 development clips from 355 films, each judged by a model
that never saw its film:

| | Separation (AUROC) | Found, with 1% of other clips mistaken | With 5% |
|---|---|---|---|
| Combing hair | 0.92 | 90% | 90% |
| Smoking (not claimed) | 0.95 | 74% | 81% |
| Drinking | 0.85 | 41% | 68% |
| Eating | 0.85 | 22% | 54% |
| Waving (not used) | 0.84 | 20% | 53% |
| *Movement forest:* combing hair | 0.83 | 15% | 35% |
| *Movement forest:* hand to the mouth | 0.74 | 6% | 23% |

That is why the pictures lead and movement only supports them.

## What was shown on real video

All on 23 December 2026, on the development laptop. The clips are stock footage and research volunteers (GMDCSA24
subjects 1 and 2). **Limits were set by looking at them, so this isn't independent evidence either.** Footage
reserved for later testing wasn't opened, nor were personal recordings.

### Through the real page and program

The program was started with `./start.sh`, and the footage was played to the Monitor page in a real browser as if by a
webcam, over and over. What it said was read off the page, and the pictures of the page were looked at.

| Clip | What the page said | Right? |
|---|---|---|
| Woman with a mug | *Holding a cup*, *appears to be drinking from a cup*, both times she did | Yes |
| Man across the room, whose bottle is never found | *A hand at the face* the first time, *may be drinking* the second | **Yes. Missed before** |
| Man with a bottle from the floor | *Reaching towards a bottle*, then *may be drinking* | **Yes. Missed before** |
| Two women with a phone each | Both *appear to be using a phone*. One also *a hand at the mouth* | Yes. Nobody was said to drink |

See [Speed and memory](#speed-and-memory) for a separate browser playback measurement.

### Fed straight to the program

31 clips, 10 frames a second, the same frames for both. What is told changes a little with which frames are seen, so
the first 23 clips were tried three times, beginning with their first, second and third frame.

| Clip | Phase 9C said | Now | Right? |
|---|---|---|---|
| Man picks a bottle off the floor, holds it for 8 s and drinks | *Reached*, *may be holding a bottle*. The drink in **0 of 3** tries | The same, and the drink in **2 of 3**: once as *possibly drinking from a bottle*, once as *may be drinking* | **Yes. Missed before.** No drink is told while he only holds it |
| Man across the room takes a bottle and drinks | *Touched their face*. The drink in **0 of 3** | *May be drinking* in **3 of 3** | **Yes. Missed before.** His bottle is never found |
| Woman with a mug | *Drinking from a cup* in 3 of 3 | The same, 1.3 s sooner | Yes. Both miss her second, short sip |
| Man on the phone, which is never found | *Touched their face*, again and again | *A hand at the mouth*, then *a hand at the ear*, in 3 of 3 | True, but it doesn't say that he is on the phone |
| Two women with a phone each | Both *using a phone* in 3 of 3. In one, *may be drinking from a glass* | Both *using a phone* in 3 of 3, one also *a hand at the mouth* | Yes, and **the false drink is gone**: the glass stands behind her |
| Reading a book or a newspaper, 11 clips | *Looking at a book* in 8 of 33 tries. Once *using a laptop* instead | In **16 of 33** | See [the closer look](#is-the-closer-look-worth-it) |
| Man turns the pages of a newspaper | *Waving* in 1 of 3 | *Waving* in 3 of 3 | **Wrong**, and more often now: his arms are looked at in every frame |
| Man eats biscuits, one bite | Nothing | Nothing | **Missed** |
| A phone picked off the floor, 3 clips | Nothing, or *touched their face* | Nothing | **Missed**: never found |
| Writing; picking up a pen; moving both hands up and down | Nothing | Nothing | Nothing wrong was said |
| *Tried once:* man with a laptop | *Using a laptop*, *looking at a book* | The same | The first, yes. The book is the laptop's own lid |
| Man with a tablet | *Using a laptop* | The same | Nearly |
| Man puts a backpack down | *Holding*, *carrying*, *placed down* | The same | Yes |
| Woman, 14 s with a hand at her chin | Nothing | *A hand at the mouth*, as uncertain | Nearly: she doesn't eat, drink or smoke |
| Man eats pizza, then takes a remote control. Head out of view | *Using a phone*, *touched their face* | *Using a phone*, *a hand at the ear* | **Wrong**, both: it is a remote, and no ear is in view |
| A woman and a man sit down, 2 clips | *Reached towards* a cup, and a bottle | The same | **Wrong**, both. Her hand passes a glass, and he has nothing near him |
| Man sits on a bench, hands folded | Nothing | Nothing | Yes |

**Two people side by side.** Six pairs of these clips were joined into one picture each, one beside the other, and also tried
three times. In none of the 18 was somebody told to do what the other did. Whoever drinks was told so in **15
of 18**, and by Phase 9C in 9. The one missed is the bottle from the floor, beside somebody who reads: with two
people each is looked at half as often.

### The ten situations that were asked about

| # | Situation | Tried with | Result |
|---|---|---|---|
| 1 | Drinking, the bottle in view | 1 home clip, film scenes | Told, with the bottle |
| 2 | Drinking, the bottle partly or wholly hidden | 2 home clips, film scenes | Told in 5 of 6 tries, by Phase 9C in none. In 33 of the 49 film scenes told, nothing was found in the hand |
| 3 | Drinking from a mug | 1 home clip, film scenes | Told, with the cup |
| 4 | A hand touching the face | 5 home clips, film scenes of people talking | *Touched their face* or *a hand at the mouth*. Never drinking |
| 5 | Scratching the head | **No footage that may be used** | Automated tests only: *hand moving about the head* |
| 6 | Holding a phone | Two women | Told |
| 7 | A phone near the mouth | Man on the phone | *A hand at the mouth*, not drinking |
| 8 | Eating | 1 home clip, 79 film scenes | Mostly missed: 10 told, 6 as *a hand at the mouth*, and **9 taken for drinking** |
| 9 | Holding a bottle or cup without drinking | 3 home clips | *Holding*. No drink told |
| 10 | Several people doing different things | Two women; six pairs of clips side by side | Each their own. Nobody was told to do what the other did |

## Is the closer look worth it?

**For books, yes. For drinking, no.** It is switched on, because it costs little and it is the only one of the
additions that finds things. On a slow computer it is the first to switch off.

Frames of the labelled home clips in which somebody has the thing by a hand, and how often it is found there: surely enough
to begin following it, and at all.

| | Frames | In the whole picture | And with the closer look | Another thing surely seen instead |
|---|---:|---|---|---|
| Book, 11 clips | 77 | 13 surely, 50 at all | **26** surely, 60 at all | 2, then 2 |
| Phone, 5 clips | 66 | 8, 25 | **24**, 37. All the sure ones are the two women near the camera | 3, then 8 |
| Cup, 1 clip | 30 | 14, 16 | 17, 19 | 8, then 9 |
| Bottle, 2 clips | 34 | 0, 0 | 0, 3 | 0 |
| Remote control, 1 clip | 12 | 0, 0 | 0, 0. It is left out: a fist or a phone was called one | 7, then 7 |

And what it does to what is told:

| | Phase 9C | All but the closer look | All of it |
|---|---|---|---|
| Reading, in 11 clips tried three times each | 8 of 33 | 9 of 33 | **16 of 33** |
| Drinks, in 120 film scenes | 11 | 48 | 49 |
| Others taken for drinking, in 336 film scenes | 0 | 10 | 9 |

The film scenes are only 240 lines high, so cutting a part out of them shows nothing new, and they can't be a
fair test of it. The home clips are, at 720 lines, and there no bottle was ever found surely: the two men's
shoulders are about 90 pixels wide, which leaves about 15 for a bottle, half of it behind their fingers.

**It was changed twice after being measured**, on these same clips:

- **Its size.** The square was 2.6 body scales wide and cut most books off. At 3.6 it sees them whole. At 5.0 it would
  have found more books, and taken more things for something else.
- **How often.** In the clip of the two women it looked in every frame at a phone that was already being followed,
  because the phone lies a little beside where the body points put the hand. It now waits longer after each look
  that shows nothing new: 106 looks instead of 202 in that clip's three tries, and 1,336 instead of 1,530 in all 87
  tries of home clips. As many drinks, readings and phones are told as before. Something small differs in 4 of the 87:
  in one, a drink is told without naming the bottle. Waiting after an *unsure* find too would have saved more,
  but then reading was told in 12 of 33 tries instead of 16, so that was dropped.

## Speed and memory

Clips at 1280 pixels, played at their own speed on the laptop (i5-1335U, no graphics card), with nothing else of the
project running. Frames per second and median processing time per frame. The plugged-in rows use one complete
run (speed1.txt), and the battery rows use speed_battery.txt. A separate plugged-in run
(speed3.txt) reached 8.6 FPS with all paths on for two people.

| | One person | Two people |
|---|---|---|
| **Plugged in:** A. Phase 9C | 12.0, 82 ms | 10.3, 96 ms |
| B. With movement | 11.3, 86 ms | 10.5, 97 ms |
| C. With the closer look | 11.4, 82 ms | 8.9, 108 ms |
| D. With the video model | 11.3, 86 ms | 10.1, 102 ms |
| **E. All of it** | **11.0**, 86 ms | **7.6**, 132 ms |
| F. All but the closer look | 11.5, 84 ms | 9.5, 102 ms |
| **On battery:** A. Phase 9C | 7.1, 135 ms | 5.5, 176 ms |
| **E. All of it** | **6.8**, 144 ms | **4.7**, 196 ms |
| F. All but the closer look | 6.9, 144 ms | 4.9, 197 ms |

- **The video model runs beside the frames.** It looks at about 5 pictures a second of one person and 9 of two, at 11 to
  12 ms each. Its answers were 0.2 seconds old, and no picture had to be left out.
- **Movement** costs less than a millisecond a frame.
- **The closer look** costs as much as another detection, when it looks. That is seldom with one person, and often with two
  who both have busy hands.
- **On battery** everything is nearly half as fast, as before: plug the laptop in.
- **Memory**, each way run by itself: about 800 MB for Phase 9C's, and 890 to 930 MB with the video model.

**In the browser**, the built Monitor received 64 observations during one playback of the
24.84-second two-person clip `pexels_4008311.mp4` using the video file input and default settings.
After discarding the first five seconds, 56 observations spanned 18.74 seconds, or **2.93 updates/s**
(55 intervals). This measures WebSocket arrivals in headless Chromium. It excludes camera capture
and does not measure display refresh. Power mode was not recorded. The earlier simulated-webcam
demonstrations have no retained timing log.

To repeat the measurement:

```sh
cd pipeline
uv run python evaluation/actions_compare.py speed VIDEO --ways ABCDEF 2>/dev/null
uv run python evaluation/actions_compare.py speed VIDEO --ways A 2>/dev/null        # one alone, for its memory
```

## Checks

The following full-suite results come from the implementation run.

| Check | Result |
|---|---|
| Pipeline tests | 584 passed. There were 441 before |
| Backend tests | 213 passed. There were 188 |
| Dashboard tests | 54 passed. There were 50 |
| Browser tests | 34 passed. There were 29 |
| Types, lint, formatting, production build | Clean |
| `./start.sh --check` | Passed |
| Lines added to the pipeline that tests run | 99% of 1,579, counted before the last cases were added |
| JEV review | Pipeline, in parts because it is too long for one: medium risk, security 0.14 to 0.39, tests 0.38 to 0.84. Backend: high, 0.59 and 0.58. Dashboard: medium, 0.25 and 0.53. Tests: low. Documents: see the pre-publication review below |

The parts of the pipeline that JEV gave 0.80 and more for tests, and 0.90 in one of the reviews, were followed up by looking
at which added lines no test ran. That led to six more cases, each shown to fail without the line it is about.
Its *high* for the backend was followed up by going through that change line by line: two deletions
now happen in the order that leaves nothing behind if they are cut short.

### Pre-publication review

The documentation review returned medium risk (security 0.51, tests 0.63). JEV flagged the
pipeline registry and backend changes as high risk. Review covered owner-only model management,
rollback, deletion and interrupted operations. Previously, if the filesystem refused deletion,
the registry could forget a model while its files remained. The registry now preserves the entry
for a retry and propagates the error. Five focused deletion tests and the posture registry test
passed, including a new permission failure case. A retry also handles an already removed folder.

## Limits

- **More than half of the drinks in short film scenes are still missed**: 71 of 120. In 25 of them the video
  model never saw the five pictures it needs: in 8 no person was found, and in 17 a person but hardly any body
  points. In the other 46 it looked, and wasn't sure enough.
- **Some eating is said to be drinking**, about 1 scene of it in 9, as *possible* or *uncertain*. A
  spoon, a sweet and a small glass look much alike from a few metres away.
- **Eating itself is recognised seldom**, and slow, separate bites at home not at all.
- **Other small things are taken for phones**: a cigarette, a remote control, a pipe, a compass. Then *using a phone*
  or *phone near the ear* is wrong: in 11 film scenes, nearly all of smokers, and in 10 for Phase 9C. Nothing
  in the pictures or the movement corrects it.
- **Sitting down beside a table can be told as reaching** for something on it, as in Phase 9C.
- **Turning the pages of a newspaper is told as waving**, more often than before.
- **Phones, books, laptops, picking up, putting down and carrying still need the thing to be found.** Neither movement
  nor the video model can tell them. A phone that isn't found is told as *a hand at the ear* or *at the
  mouth*, which is true and says less.
- The face, both shoulders and the hand have to be in view, and the person near enough: their shoulders at least about
  20 pixels wide in the picture.
- The video model watches two people at once, whoever's hands came up first. A third waits.
- What it learned comes from films and web video. No physical camera and nobody's own home were used to test it.
- **A taught activity isn't proven to work on real people.** Taught with 8 clips of reading it recognised none of
  them, with 31 of hair brushing 4. No household has recorded one yet.
- What was already so in Phase 9C still is: [what else it can't do](ACTION_RECOGNITION.md#what-it-cant-do).

## Privacy

Everything runs on this computer, and nothing about anyone is sent anywhere. The pictures the video model sees
are 172 pixels wide, are held in memory for a second or so, and are never stored. The history keeps what it did
before, and which kinds of evidence each action came from. A version of taught activities is made of how somebody moved, so
it is deleted with that person.

## Next

1. Look through the changes, commit them if they are wanted, and settle the open pull requests of Phases 9A to 9C first:
   this branch builds on them.
2. With a real camera, record the scenes in [ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md) at home: drinking with the bottle in view
   and hidden by the hand, eating, a phone at the ear, and touching the face. Measure on those.
3. Teach one activity at home. Brushing teeth is a good first one: nothing that comes with it knows it.
4. Teach the detector the household's own bottles, cups and phones. It is still what most things depend on.

Phase 9E was not begun, and nothing was committed.
