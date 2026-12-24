# Phase 9D.1: Recognising objects

**More kinds of things are followed, a page shows why each one was or wasn't recognised, and what the detector
only suspects is no longer shown as fact.** On 40 video clips it had never seen, it told **about half as many wrong
names** as before (15 instead of 29). It did **not** find more: 41 of 46 things were shown, where 44 had been, some
of those for a single picture. **The computer mouse is no better.** Nobody has yet held the six objects up to a real
camera with this version: that is the next step, and
[the guided test](OBJECT_INSPECTOR_GUIDE.md#the-test-with-six-objects) is made for it.

- [Start it](#start-it)
- [What went wrong before](#what-went-wrong-before)
- [What was gained](#what-was-gained)
- [The larger detector](#the-larger-detector)
- [Does a larger picture help?](#does-a-larger-picture-help)
- [What people do](#what-people-do)
- [Speed and memory](#speed-and-memory)
- [What was built](#what-was-built)
- [Decided on the way](#decided-on-the-way)
- [Checks](#checks)
- [Limits](#limits)
- [Which other models would be justified](#which-other-models-would-be-justified)
- [Privacy](#privacy)
- [Next](#next)

How it works is in [OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md), and how to use the page in
[OBJECT_INSPECTOR_GUIDE.md](OBJECT_INSPECTOR_GUIDE.md).

## Start it

```sh
./start.sh                              # as always
MONITOR_DETECTOR=dfine_s ./start.sh     # with the larger, slower detector
```

| Page | Address |
|---|---|
| Object Inspector | http://localhost:3000/objects |
| Monitor | http://localhost:3000/monitor |

Nothing new is installed or fetched, except D-FINE-S the first time it is asked for.

## What went wrong before

Six objects were shown to a webcam, and only the phone was recognised steadily. Confidence was one cause of six:

| Cause | What it did |
|---|---|
| **Not followed** | Mouse, keyboard, clock and handbag were reported only for the single picture they were found in, with no memory. A phone was followed |
| **One limit for everything** | 0.55 had been chosen for counting people. On labelled photos only 71% of mice, 61% of keyboards, 57% of clocks, 37% of cups and 10% of handbags are found with it |
| **The detector's square** | 1280 × 720 is squeezed into 512 × 512. A mouse a metre away is 24 pixels wide by then. Of things that small, one in ten was found at 0.55 |
| **The closer look was narrow** | It accepted a few kinds, always cut the same size, and wasn't told of the new ones |
| **The first name stuck** | Once something was called a remote it stayed one, whatever was seen later |
| **The detector's word was shown as it came** | Monitor drew and counted every box over 0.55, also of kinds that were being followed and not yet believed. So a window called a phone in one picture was a phone on the screen |

And what was seen that day:

| Seen | Cause | Now |
|---|---|---|
| A window called a phone | The last row above | It has to be seen three times, under one name, with a closer look agreeing or not possible, and be surer if it is large. **A window called a phone at 0.75 or more, three times, still gets through** |
| Wrong remote controls | A fist, a phone or a mouse at 0.55 | 0.60 is needed, and a closer look by itself isn't enough |
| Reaching for things nobody wanted | Rules of Phase 9C, for anything followed | **Those rules are the same.** The new kinds have no actions at all, so they add none. Fewer things are wrongly there to be reached for |
| Adjusting hair told as combing | Movement and the video model, not objects | **Not changed** |
| Phone at the ear when only held | A hand near the face with something called a phone | **The rule is the same.** What a thing is called while it is up at a face no longer counts |
| 0.7 to 4.8 pictures a second | A busy laptop, on battery perhaps | Closer looks take at most half the time. **It is a little slower than before:** see [Speed](#speed-and-memory) |

## What was gained

### On video

111 short clips of people handling things, from a free library of stock footage (Mixkit), 8 seconds of each at 4
pictures a second. What is in each was written down by eye. Then the old program and the new were given the very
same pictures.

- **71 clips for development.** The rules were adjusted on these, so their figures flatter the new version.
- **40 unseen clips.** Tried once the rules were fixed. **These are the ones to believe.**

*Found*: shown at least once. *Shown*: the share of pictures it was shown in. *Wrong names*: kinds shown in a clip
that aren't in it, and the share of pictures with one. Every wrong name was looked at again, without knowing which
version had said it, and left out where it could fairly be called that.

| **40 unseen clips** | Found | Shown | Wrong names | Changed name | Closer looks a second |
|---|---:|---:|---:|---:|---:|
| Phase 9D, as Monitor showed it | 44 of 46 | 80% | 29, in 23% | 0 | 0.2 |
| Phase 9D, only what it followed | 41 | 73% | 20, in 19% | 0 | 0.2 |
| New kinds followed | 40 | 73% | 19, in 20% | 4 | 0 |
| … and a limit for each kind | 40 | 73% | 25, in 23% | 5 | 0 |
| New kinds and the new closer looks | 41 | 74% | 9, in 10% | 4 | 0.7 |
| **All of it: Phase 9D.1** | **41** | **75%** | **15, in 14%** | 6 | 0.7 |

| 71 development clips | Found | Shown | Wrong names | Changed name | Closer looks a second |
|---|---:|---:|---:|---:|---:|
| Phase 9D, as Monitor showed it | 52 of 59 | 69% | 53, in 22% | 0 | 0.4 |
| Phase 9D, only what it followed | 48 | 61% | 38, in 19% | 0 | 0.3 |
| New kinds followed | 49 | 66% | 25, in 15% | 6 | 0 |
| … and a limit for each kind | 50 | 68% | 34, in 17% | 6 | 0 |
| New kinds and the new closer looks | 50 | 66% | 23, in 12% | 5 | 0.8 |
| **All of it: Phase 9D.1** | **52** | **68%** | **26, in 13%** | 5 | 0.8 |

In every way the first sight of a thing took half a second, as a median.

What this says, and doesn't:

- **Fewer things are shown that aren't there.** Most of it comes from the closer look, and from no longer showing the
  detector's word as it comes. False remote controls went from 16 clips to 1, false phones from 13 to 5.
- **The price is a few things that used to flash up.** Shown in three pictures or more were 42 of 46 before, and 41 now.
  A thing also appears a little later, once it is believed: phones were shown 83% of the time instead of 91%. What is
  suspected and not shown can be seen in the Object Inspector.
- **The lower limits are in doubt.** Together with the closer look they found two things more on the development
  clips. On the unseen ones they found nothing more, and told six more wrong names. They were kept, for the reason
  [below](#decided-on-the-way), and are the first thing to look at again with a real camera.
- **It flickers as much as before** on the unseen clips: 82 times something came or went, and 80 before. On the
  development clips it was 81 instead of 114.
- **These are few clips.** One thing more or less found means nothing; half the wrong names probably does.

**By kind**, all 111 clips together: found of there, share of the time shown, clips where it was wrongly told.

| | Phase 9D | 9D.1 |
|---|---:|---:|
| Phone | 18 of 18, 91%, 13 clips | 18 of 18, 83%, **5** |
| **Mouse** | 7 of 9, 41%, 3 | **5 of 9**, 42%, 5 |
| Keyboard | 14 of 14, 82%, 1 | 14 of 14, 80%, 1 |
| Clock | 13 of 15, 68%, 0 | 13 of 15, **75%**, 2 |
| Cup | 16 of 19, 77%, 8 | 16 of 19, 72%, **3** |
| Handbag | 2 of 2, 43%, 2 | 2 of 2, 65%, 2 |
| Laptop | 8 of 8, 84%, 12 | 8 of 8, 69%, **6** |
| Bottle | 6 of 7, 50%, 6 | 5 of 7, 46%, 3 |
| Book | 4 of 5, 72%, 3 | 5 of 5, 80%, 3 |
| Bowl | 4 of 4, 69%, 4 | 4 of 4, 73%, 2 |
| Backpack | 1 of 1, 88%, 2 | 1 of 1, 81%, 0 |
| Remote control | 1 of 1, 68%, **16** | 0 of 1, 0%, **1** |
| Glass | 1 of 1, 100%, 2 | 1 of 1, 94%, 1 |
| Spoon | 1 of 1, 100%, 2 | 1 of 1, 88%, 1 |
| Toothbrush | none there, 4 | none there, 2 |
| Scissors | none there, 2 | none there, 4 |
| Suitcase | none there, 2 | none there, 0 |

No fork was in any clip, and only one remote, spoon and glass each: **nothing is known of those.** Toothbrush,
scissors and suitcase were in none, so only their false alarms could be counted.

### On photos

How much the detector itself finds of each kind, at which limit, was measured on 1,568 labelled photos and is in
[OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md#what-the-detector-knows). The limits come from there. A second look
from nearer, on 2,771 boxes: with both views averaging 0.5 it was right as often (75%) as the whole picture alone
at 0.55 (76%), and kept 72% of the things instead of 62%.

## The larger detector

D-FINE-S was tried in the same way on the same clips.

| 40 unseen clips, all of Phase 9D.1 | Found | Shown | Wrong names | Changed name | Came or went |
|---|---:|---:|---:|---:|---:|
| D-FINE-N | 41 of 46 | 75% | 15, in 14% | 6 | 82 times |
| D-FINE-S | 41 of 46 | 75% | 18, in 17% | 2 | 63 times |

**On these clips it is steadier, and no better at names.** Things are large in them. It was not run on the
development clips, on which the rules had been adjusted with D-FINE-N.

On photos it finds nearly three times as many of the small things (29% against 10% at 0.55). It takes about four
times as long, which on this laptop means one to two pictures a second. **D-FINE-N stays the default.**

## Does a larger picture help?

Not on these clips. 21 development clips with enough pixels, sent in three ways:

| Longest side, and JPEG quality | Found | Shown | Wrong names |
|---|---:|---:|---:|
| 853, quality 80 | 24 of 28 | 64% | 7, in 13% |
| **1280, quality 80 (as sent)** | 25 of 28 | 65% | 9, in 12% |
| 1280, not compressed | 25 of 28 | 64% | 8, in 12% |

The whole picture is shrunk to 512 × 512 anyway, so more pixels can only help the closer look, and only when
the thing is small. The things in these clips aren't. **1080p couldn't be tried:** the clips are 1280 × 720.
The page can ask the camera for 1080p, and still sends at most 1280, so it costs little to try.

## What people do

The 64 film scenes of Phase 9D again, old program and new:

| | Phase 9D | 9D.1 |
|---|---:|---:|
| Drinking told, of 32 | 12 | 11 |
| Brushing hair told, of 8 | 5 | 5 |
| Smoking told broadly right, of 8 | 2 | 3 |
| Eating told, of 8 | 0 | 0 |
| Told as something else, of 64 | 4 | 4 |
| Talking told as doing something, of 8 | 0 | 0 |
| Brushing told as *holding a remote* as well | 2 | **0** |

**Recognising actions is neither better nor worse.** With the closer look alone, without movement and pictures, it
told 3 drinks and not 5: a cup or glass now has to be seen under that name three times, and these scenes last two or
three seconds.

Tests hold that a mouse, a clock and a keyboard start no action, nor does a cup or a remote that lies there.

## Speed and memory

The old program and the new by turns, three times each, on mains power, with other people's programs taking most of
the processor (load 7 to 12 on 12 threads). Without the browser, and as fast as it goes:

| | Phase 9D | 9D.1 | 9D.1 with D-FINE-S |
|---|---:|---:|---:|
| A desk with a cup and a phone | 11.6 a second | 10.3 | 1.7 |
| A hand at a computer, filmed upright | 6.6 | 5.5 | 1.6 |
| Slowest one in twenty | 88 to 231 ms | 123 to 317 ms | 0.9 to 1.0 s |
| Most memory | 536 to 583 MB | 539 to 588 MB | 697 to 741 MB |

**It is 11 to 17% slower than before,** for the closer looks and for keeping more candidates apart. The load
changes the rate more than the version does: the same clip ran at 15 and at 7 pictures a second within minutes.

**The whole program, with the browser on the same laptop,** given three of the clips in place of a camera, answered
**4.2 times a second on mains**, and about twice on battery. The first webcam test had between 0.7 and 4.8.

## What was built

| Part | What it does |
|---|---|
| **One list of kinds** (`kinds.py`) | 22 kinds: what the detector calls each, what it is called here, how sure it must be, what else holds of it. It replaces lists in four places |
| **One thing, one number** (`objects.py`) | A clock and its face, or a cup found whole and in part, are one thing, whichever box is surer |
| **Evidence** (`objects.py`) | What a thing is called follows from all recent sightings, may be corrected, and is left open when two names are as likely |
| **The closer look** (`closer.py`, `interactions.py`) | Several sizes, both hands in one, also at whatever the whole picture is unsure of; left out when the picture is dark or smeared, or shows nothing larger |
| **Only what is believed** (`room.py`, Monitor page) | Monitor draws and counts what is followed and confirmed. Kinds that aren't followed are shown as before |
| **Object Inspector** (`/objects`) | Every candidate with its reason, the squares looked at, the speed, three ways of detecting, a guided test, and your own judgements with counts and export |
| **Camera** | Automatic, 720p or 1080p, on both pages, with less where the camera has less. What was asked for, given, and sent is shown |
| **`MONITOR_DETECTOR`** | Starts the program with D-FINE-S |

## Decided on the way

- **No actions for the new kinds.** A hand lies on a mouse all day. The rules for holding were made for bottles.
- **Weak boxes are looked at again, not shown.** At 0.25 three boxes in four are wrong.
- **The closer look stays in line with the pictures.** On its own thread it was no faster and took 110 MB more:
  both want the same processor.
- **The Inspector never ends Monitor by itself.** Only one camera is watched at a time, so it asks first.
- **It shows the detector's own names only.** When it gave a box one name, there is no second.
- **The limits weren't changed after the unseen clips.** There, closer looks without the lower limits had fewer wrong
  names than with them. Choosing by that would have used up the only clips that weren't tuned on. It is worth
  looking at with a real camera: see [Next](#next).

## Checks

All on the final code, on 23 December 2026:

| | Passed |
|---|---|
| Pipeline tests | 672, 85 of them new |
| Backend tests | 249, 36 of them new |
| Dashboard unit tests | 70, 16 of them new |
| Browser tests | 48, 12 of them for the Inspector |
| Lint, types, production build, `./start.sh --check` | Clean |
| The real program, real clips as its camera | Phone, cup, keyboard, mouse and clock on both pages, no browser errors |
| JEV, on every change and new file | Low or medium risk throughout, nothing named to be mended |

**A mistake in measuring, found and mended.** The first run on the unseen clips gave the new program
detections that had been stored by the old one, which leaves out weak mice, keyboards and clocks. It
made the new version look a little worse at finding things. Everything on this page was measured again with nothing
shared, and no rule was changed because of it. One was added afterwards, because of a development clip: a clock whose
face was found more surely than the whole was counted as two. All clips were run again with it.

## Limits

- **Nothing here was measured with a physical camera.** Stock footage is well lit and in focus; a webcam isn't.
- **A mouse under a hand is often called a phone,** or nothing. It is the weakest of the six.
- **A pouch has no name.** The detector knows handbags, backpacks and suitcases. At best it says *Unknown*.
- **Handbags are weak:** of those the detector sees large and clear, it names 29 of 53 rightly.
- **What is close to the lens** may be called a phone, a cup most of all.
- **Lookalikes stay lookalikes:** a flowerpot is a cup, a white box a laptop, a pen in a hand a phone.
- **A false name the detector is very sure of is believed.** Nothing else checks it.
- **Boxes trail behind what moves,** by as long as one picture takes.
- **It is slower, by 11 to 17%.** On battery or beside other programs, expect 1 to 3 pictures a second.
- Combing, reaching and *phone near the ear* go by the same rules as in Phase 9D.

## Which other models would be justified

None was added. What the measurements speak for, in this order:

1. **The same detector, taught this household's things.** What fails is one thing taken for another by a detector
   that is otherwise sure (mouse and phone, flowerpot and cup), and things it has no name for. Some hundred
   pictures of the real mouse, clock and pouch, from the real camera, would address both, at no cost in speed.
   The Inspector's judgements say which kinds need it. It keeps no pictures: those would have to be taken on purpose.
2. **D-FINE-S on the closer looks only.** It is much better at small things. In every picture it is too slow here; a
   few times a second it may not be. This needs no new model, only a trial.
3. **A small image-and-text model (MobileCLIP or SigLIP) as a second opinion on one crop.** It is a different kind of
   witness, where a second look by the same detector repeats its own mistakes. Worth trying for phone or mouse,
   and for naming a pouch. It should run only when names conflict.
4. **An open-vocabulary detector (YOLO-World, Grounding DINO)** would name anything, and is far too slow for this
   laptop. Nothing measured asks for it yet.

## Privacy

Everything runs on this computer. Pictures are analysed in memory and never stored, by the Inspector neither. What
you judge there is kept as words and numbers in the program's own database until you delete it. Closer looks are
cut out in the browser from the picture it already has.

## Next

1. **The six objects, with a real camera:** [the guided test](OBJECT_INSPECTOR_GUIDE.md#the-test-with-six-objects),
   10 minutes for the short one. Then export the results. Nothing else tells as much.
2. If things are shown that aren't there, try the new kinds at 0.55 again (`start` in `kinds.py`); if things are missed,
   compare *Whole picture only* with *Both*, and D-FINE-S.
3. Decide on the first of the models above from what was most often confused.

Phase 9E was not begun, and nothing was committed.
