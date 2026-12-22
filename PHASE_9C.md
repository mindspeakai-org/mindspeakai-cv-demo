# Phase 9C: What people do with things

The Monitor page now follows bottles, cups, phones and furniture as well as people, and says who
reaches for, picks up, holds, carries, appears to drink from and puts down what, and why it thinks so.
Each action is on the picture, on the person's card, in the timeline and in the history.

**It works as a prototype. It has not been shown doing the whole demonstration on real video**, because
no footage available shows someone walking in, sitting, drinking, putting the bottle back and leaving.
That sequence passes with made-up movements. On real video, holding, drinking, reaching, using a phone
and using a laptop were recognised correctly in some clips and missed in others. Recording the
[eight short clips](ACTION_DEMO_GUIDE.md#clips-to-record) is what is needed next.

- [Start it](#start-it)
- [What works, and how that is known](#what-works-and-how-that-is-known)
- [What was built](#what-was-built)
- [What was shown on real video](#what-was-shown-on-real-video)
- [Speed and memory](#speed-and-memory)
- [Checks](#checks)
- [Limits](#limits)
- [Next](#next)

How it recognises things is in [ACTION_RECOGNITION.md](ACTION_RECOGNITION.md). How to demonstrate it,
and what to record, is in [ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md).

## Start it

```sh
./start.sh              # then http://localhost:3000/monitor
./start.sh --check      # checks this computer and plays a test pattern through it
```

Nothing new is installed. The model for hands (8 MB) is fetched with the others at the first start.

## What works, and how that is known

*Real video* means the result was compared by eye with the footage. *Synthetic* means automated tests
with made-up body points and boxes: they show that the rules do what they should, not how often they
are right in a room. Neither is a measured accuracy.

| Capability | Status | Remarks |
|---|---|---|
| Following people and things independently | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Things are lost when the detector doesn't find them |
| Posture kept beside the action | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | *Sitting* and *drinking* at the same time |
| Name kept beside the action | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | With a name given by hand on the page. Not yet tried with someone recognised by their enrolled face while they drink |
| Joining a person to a thing | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Two people, each with their own phone, were kept apart |
| Reaching | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| Picking up | **IMPLEMENTED AND VERIFIED WITH SYNTHETIC TESTS** | On real video once, told as *may have*, and missed once |
| Holding | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| Carrying | **IMPLEMENTED AND VERIFIED WITH SYNTHETIC TESTS** | No footage of it |
| Appears to be drinking | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Often missed: see below |
| Putting down, letting go | **IMPLEMENTED AND VERIFIED WITH SYNTHETIC TESTS** | No clear footage of it |
| Using a phone, using a laptop | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | One clip each |
| Phone near the ear, looking at a book, waving, hand to the mouth again and again, hand moving about the head | **IMPLEMENTED AND VERIFIED WITH SYNTHETIC TESTS** | |
| Eating | **PARTIALLY IMPLEMENTED** | Only as an empty hand going to the mouth repeatedly. Food and cutlery aren't recognised |
| Events, reasons and history | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| Boxes, hands and lines on the picture; cards | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | |
| Recorded video as input | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | Through the real page and program |
| Camera as input | **IMPLEMENTED AND VERIFIED ON REAL VIDEO** | With real footage played to the browser as if by a webcam. **No physical camera was used** |
| Combing, brushing teeth, own activities, on the Monitor page | **NOT IMPLEMENTED** | See [below](#trained-activities) |

### The ten scenarios

All ten pass as automated tests. Where real footage had something like it, that is noted.

| # | Scenario | Synthetic | Real video |
|---|---|---|---|
| 1 | Reaches without picking up | Passes | |
| 2 | Picks up a bottle | Passes | Once, as uncertain |
| 3 | Holds it without drinking | Passes | A mug before and after a drink |
| 4 | Raises it and drinks | Passes | Yes |
| 5 | Puts it down | Passes | |
| 6 | Carries it while walking | Passes | |
| 7 | Touches their face, empty-handed | Passes | See the note on phones below |
| 8 | Two people near one bottle | Passes | Two people, two phones |
| 9 | Bottle hidden for a while | Passes | A mug hidden by the hands |
| 10 | Bottle no longer visible, not picked up | Passes | |

## What was built

| Part | What it does |
|---|---|
| **Following things** (`objects.py`) | Numbers that last for a session, six states, and what was seen kept apart from what is only thought. A cup that a hand half hides, and the detector then calls a phone, stays the same cup |
| **Hands** (`hands.py`) | MediaPipe's hand model, only for a hand near something, one hand at a time, and only if the hand is joined to that person's wrist |
| **Between people and things** (`interactions.py`) | Distances in shoulder widths, 15 seconds of memory, and rules that need more than overlapping boxes. If it can't tell whose hand, it says *uncertain* |
| **Room state** (`room.py`) | People, things, relationships and actions side by side, in the message the page already received |
| **History** (`history.py`) | A new table, `monitor_actions`. Correcting a name, deleting a person or a session, and the 30 days all cover it |
| **Monitor page** | Boxes with numbers and *held by*, the action under the name, hands, lines from hand to thing, a card for each thing, reasons in the timeline, *What they did* in the history, and a switch for each |

The database gains one table when the program starts. Nothing existing in it changes.

### Decided on the way

- **Rules, not a trained model.** They work without recordings and can say why. The earlier trained
  recognisers need one person close to the camera, filling the picture.
- **Counted signs instead of percentages.** *4 of 5 signs seen*. The rules have no probability to give.
- **One body pose a frame.** With two people they take turns. It bought most of the speed back.

### Trained activities

The **Live** page recognises combing, brushing teeth and anything else you record, and whose style it
is. It needs a model trained on your clips, and this computer has none. It also looks at one person,
close to the camera, for whom it was built. So the Monitor page doesn't offer it. *Hand moving about the
head* is what can be said without it.

## What was shown on real video

All on 22 December 2026, on the development laptop. The clips are stock footage, research volunteers
(GMDCSA24 subjects 1 and 2) and short film scenes (HMDB51, development part only). **They were also used
to find faults and set the limits, so this isn't independent evidence.** Footage reserved for later
testing wasn't opened.

### Through the real page and program

| Clip | What happens | What the page said |
|---|---|---|
| Woman with a mug, 14 s, as a video | Holds it, drinks for 6 s, lowers it | *May be holding a cup*; *appears to be drinking* at 0:03; *stopped after 6s* at 0:09. Right |
| The same, named *Person A* by hand while it played | The same | *Person A appears to be drinking*, sitting, *Cup #01 held by Person A*. The history kept both actions under that name |
| The same, as if from a webcam, at double speed, over and over | The same, five times | Drinking recognised all five times. When a second box appeared on the same person for a moment, one drink was kept in two parts. It also said *reached towards a laptop*: there is none |
| Man picks a bottle off the floor and drinks, 11 s | Reaches at 2 s, drinks at 10 s | *Reached*, then *may have picked up the bottle*. Right. **Drinking missed**: the bottle is never detected in the hand |

### Fed straight to the program

| Clip | What it said | Right? |
|---|---|---|
| Two people with a phone each, 23 s | Both using a phone, never mixed up. One uncertain pick-up and release | Mostly |
| Man opens a laptop and uses it | Using a laptop; reached towards a book | Using it, yes. There is no book: the laptop's own lid was taken for one |
| Man eats pizza, takes a bottle, holds a remote control. Head out of view | Reached towards the bottle; holding a phone; hand moving about the head | Reaching yes. Taking the bottle missed. The remote was taken for a phone. The hand at the head is wrong |
| Man across the room takes a bottle and drinks | *Touched their face* | **Missed**: that bottle is never detected |
| Man on the phone | *Touched their face*, three times | **Missed**: the phone is never detected |
| Someone picks a phone off the floor, two clips | Nothing | **Missed**: never detected |
| Eating biscuits; someone asleep in bed | Nothing | Nothing wrong was said. Eating can't be recognised |

### Short film scenes

64 scenes from films, about 3 seconds each and 240 lines high, many starting when the drink is
already at the mouth. Much harder than a room with a still camera:

| | Said to be drinking |
|---|---|
| 32 scenes of drinking | 4 (2 of them as *may be*) |
| 32 scenes of eating, smoking, talking and brushing hair | 0 |

A cup, glass or bottle was followed at all in only 13 of the 32. **That is the main limit: what
the detector doesn't find can't be recognised.** Results for scenes this short vary by a clip or two
between runs.

In 3 of the 32 other scenes something was *picked up* or *held* that isn't what it was called: a hairbrush
or a cigarette, taken for a phone or a bottle.

### Faults found this way and fixed

- A mug in the hands was called *remote control #01* and followed as a second thing.
- A cup at the mouth was missed if the arm was out of the picture. It is now told, as uncertain.
- With the head out of view, the pose model draws a face on the chest or a hand, and *phone near the ear*
  was told. Such faces are ignored now, as are points outside the picture.
- The lid of an open laptop was followed as a book. Less often now, but it still happens, as the table
  above shows.
- When two people had reached to where a bottle vanished, one was credited after 2 seconds.
- A drink known only from the hand was kept as lasting 0 seconds, and so was one not seen to go on after it
  stopped being certain who someone was.

## Speed and memory

Clips at 1280 pixels, played at their own speed on the laptop (i5-1335U, no graphics card), with other
programs running:

| | Interactions off | Interactions on |
|---|---|---|
| One person | 14.9 to 17.4 frames a second, 54 to 64 ms each | **10.4 to 11.3**, 87 to 92 ms |
| Two people | 12.0 to 12.1 frames a second, 69 to 80 ms each | **9.0 to 9.7**, 103 to 105 ms |
| One person, on battery | 8.4 to 9.5 frames a second, 107 to 117 ms each | **5.5 to 6.3**, 155 to 182 ms |
| Two people, on battery | 7.1 to 9.0 frames a second, 110 to 135 ms each | **5.0 to 5.6**, 181 to 195 ms |

Times are medians. The aim of 10 is met for one person, and just missed for two. **On battery it is missed
by far**, because Windows then keeps the processor at about 1.5 GHz: plug the laptop in. (Whether it was
plugged in for the first two rows wasn't noted, but it was nearly twice as fast without interactions
too.) Most of the cost is that
the body pose is now read in nearly every frame (about 20 ms); the rules and fingers add 6 to 14 ms.

**In the browser it is slower**: 7.5 frames a second with one person, 125 ms from taking a frame to
seeing its answer. The test browser drew without a graphics card on the same laptop. A phone as the camera
takes that work off it. In the last run, with the laptop busy or already on battery, it fell to 3.7 frames a
second, and still recognised the drink.

The program uses about 760 MB of memory while monitoring. To repeat the measurement:

```sh
cd pipeline && uv run python evaluation/actions.py VIDEO --speed
```

## Checks

| Check | Result |
|---|---|
| Pipeline tests | 441 passed |
| Backend tests | 188 passed |
| Dashboard tests | 50 passed |
| Browser tests | 29 passed |
| Types, lint, formatting, production build | Clean |
| `./start.sh --check` | Passed |
| Lines of the three new pipeline files that tests run | 96 to 98%, measured before the last tests were added |
| JEV review | Pipeline, in parts because it is too long for one: low to medium risk, security 0.10 to 0.33, tests 0.40 to 0.84. Backend: medium, 0.46 and 0.55. Dashboard: medium, 0.18 and 0.55. Documents: medium, 0.34 and 0.64 |

JEV's 0.84 for tests was followed up by looking at which lines no test ran. That led to five more
tests, and to two of the faults above.

## Limits

- **Bottles, cups and phones in a hand are often not detected**, and then nothing is said, or only
  *touched their face*. Opaque, larger things close to the camera do best.
- **The detector mixes up small things**: a remote control or a dark object may be called a phone, and
  reaching for it is told with the wrong name.
- It can't tell what is in a cup, or whether anyone swallowed.
- Things in front of one another look as if they touch.
- A thing out of sight for long gets a new number.
- When it stops being sure who someone is, one action is kept in parts, so that it can't end up under
  the wrong name.
- [What else it can't do](ACTION_RECOGNITION.md#what-it-cant-do).

## Privacy

Everything runs on this computer. No picture, face or body point is saved: only what was done, with
which kind of thing, when, and the reasons in words. What people do at home is personal, so it is
deleted as everything else is: after 30 days, with the person, with the session, or all at once.

## Next

1. **Record the eight clips**, starting with `01-full.mp4`, and compare what it says with what happened.
   Without them, the main demonstration rests on synthetic tests.
2. **Keep space free on the Windows drive.** It fell below 2 GB during this work, and then the program
   refuses to store household recordings. It has 8.7 GB now.
3. Teach the detector the household's own bottles, cups and phones, from those clips. It would help more
   than any change to the rules.
4. Try it with a real camera, and with two enrolled people at one table.

Phase 9D was not begun, and nothing was committed.
