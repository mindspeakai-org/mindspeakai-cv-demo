# Demonstration: what someone does, with and without seeing the bottle

How to show Phases 9C and 9D, record clips for them, and note what happened. The main demonstration takes
about 15 minutes with one person, the one with a hidden bottle 5 more, and the other scenarios 10. How it
works is in [ACTION_RECOGNITION.md](ACTION_RECOGNITION.md) and
[MULTIMODAL_ACTION_RECOGNITION.md](MULTIMODAL_ACTION_RECOGNITION.md); what has and hasn't been shown is in
[PHASE_9C.md](PHASE_9C.md) and [PHASE_9D.md](PHASE_9D.md).

- [Start](#start)
- [The main demonstration](#the-main-demonstration)
- [Drinking from a bottle it can't see](#drinking-from-a-bottle-it-cant-see)
- [Compare the ways of recognising](#compare-the-ways-of-recognising)
- [The ten scenarios](#the-ten-scenarios)
- [Other activities](#other-activities)
- [An activity of your own](#an-activity-of-your-own)
- [Clips to record](#clips-to-record)
- [If something isn't recognised](#if-something-isnt-recognised)

## Start

```sh
./start.sh             # then open http://localhost:3000/monitor
./start.sh --phone     # to use a phone as the camera, on the same Wi-Fi
```

`./start.sh` fetches the models it needs, including those for hands (8 MB) and video (15 MB), so start it
once with internet before a demonstration. **Plug the laptop in**: on battery it analyses about half as many frames.

**Set the scene.** This matters more than anything else:

- The camera stays still, at about chest height, 1.5 to 2.5 metres away. It sees the head, both hands,
  the table and the chair all the time.
- Light comes from the front or the side, not from behind.
- Use an **opaque bottle or a mug**, plain and clearly different from the background. Clear plastic,
  clear glass and very small bottles are often not detected.
- The bottle stands by itself, with a hand's width of free table round it, for a few seconds before
  anyone touches it. *Bottle #01* must be on the picture before you begin.
- Hold it so that part of it shows beside the fingers.

To see names, enrol the person first: People → **Enrol face** → **Scan face**.

## The main demonstration

On **Monitor**, press **Start monitoring**. Do each step calmly, and wait two seconds between them.

| # | Do this | You should see |
|---|---|---|
| 1 | Walk in and face the camera for a few seconds | A box and *#1*, then the name. *… arrived* |
| 2 | Walk to the table | *Walking* |
| 3 | Sit down | *… sat down* |
| 4 | Reach for the bottle | *… reached towards a bottle*, and a line from the hand to it |
| 5 | Pick it up and hold it for 2 seconds | *… picked up the bottle*. The bottle's box says *held by …* |
| 6 | Bring it to your mouth and drink for 2 seconds or more | *… appears to be drinking*, or *possibly* or *may be*, on the picture, on their card and in the timeline |
| 7 | Lower it and put it back on the table. Take your hand right away | *… stopped what looked like drinking after 3s*, then *… placed the bottle down* |
| 8 | Stand up | *… stood up* |
| 9 | Leave the picture | *… left*, about 5 seconds later |

**Show why.** In the timeline, open **Why (Bottle #01)** under any of these. It lists the signs: seen,
not seen, or impossible to tell. On the person's card the same list is there while it happens, with the
thing (**Object**), for how long (**For**), how well it is supported (**Evidence**), and what they did
before.

**Show what is kept.** Press **Stop**, then open the session under the history. **What they did** lists
each action with its times. No picture is kept.

**Choose what is drawn** with the switches under the picture: people, objects, skeleton, hands,
relationships, actions, and confidence and diagnostics.

**With a recorded video:** set **Watch** to *A video file* and choose it. It is played at its own speed,
through the same path as a camera, so it can be repeated exactly. What was seen in videos is kept apart
from the household's days.

## Drinking from a bottle it can't see

This is what Phase 9D is for.

| # | Do this | You should see |
|---|---|---|
| 1 | Open **How activities are recognised**, under the people. Leave all four switches on | *Video model: Loads when a hand first comes up* |
| 2 | Sit with your hands on your lap for 5 seconds | *No activity recognised* |
| 3 | Take a small bottle or a glass, wrapped in your hand so that the camera sees as little of it as possible | Nothing about a bottle. **Object** says *None seen* |
| 4 | Bring it to your mouth, elbow up, and drink for 2 to 3 seconds | *Possibly drinking* or *May be drinking*, without a thing, one to two seconds after the hand came up |
| 5 | Look at your card in the panel | **Movement**: hand to the mouth. **Video model**: drinking. **Things and hands**: nothing. **Missing**: *Nothing is seen in a hand* |
| 6 | Lower your hand | It ends. The card says *Before: …* |
| 7 | Touch your face, rest your chin on your hand, scratch your head | Never *drinking*. *Touched their face*, *a hand at the mouth* or *hand moving about the head* are right |

It won't say it every time: in the measurements it recognised 49 of 120 short film scenes.

## Compare the ways of recognising

The switches under **How activities are recognised** count from the next frame and last until you stop
monitoring.

| Switches on | What it is |
|---|---|
| Only *Things and hands* | Phase 9C |
| And *Closer look* | It looks twice for things in a busy hand |
| And *Movement* | It also knows hands at the mouth, ear and hair |
| And *Video model* | All of it |

The fairest comparison is the same video twice. Set **Watch** to *A video file*, play it with only *Things and
hands* on, then with everything on, and compare the timelines. The same without the page, for every way at
once:

```sh
cd pipeline
uv run python evaluation/actions_compare.py videos ~/clips/01-full.mp4
```

## The ten scenarios

| # | Do this | It should say | It should **not** say |
|---|---|---|---|
| 1 | Reach for the bottle, stop beside it, take the hand back | Reached towards | Picked up, holding |
| 2 | Pick it up | Reached towards, picked up | |
| 3 | Hold it on your lap or before you for 10 seconds | Holding, all the time | Drinking |
| 4 | Bring it to your mouth and stay there 2 seconds | Appears to be drinking, then stopped | |
| 5 | Put it down and take the hand away | Placed down | |
| 6 | Pick it up and walk across the room | Carrying | Placed down, a second bottle |
| 7 | Touch your face with an empty hand | Touched their face | Drinking |
| 8 | Two people stand by the bottle, then one takes it | The one who took it. Or *uncertain*, never the other one | Both holding it |
| 9 | Hold a sheet of paper before the bottle for 3 seconds | Out of sight, then the same number again | Picked up |
| 10 | Hide the bottle and leave it hidden | No longer visible, after 5 to 15 seconds | Picked up |

Then try what is most likely to go wrong: the bottle held beside the face, a phone at the ear, a
bottle moved past the face, and picking it up with the other hand.

## Other activities

| Do this | It should say | Known trouble |
|---|---|---|
| Comb or brush your hair for 4 seconds, facing the camera | Possibly combing or brushing hair | The brush may also be called a phone or a remote |
| Eat something with your hand, three bites | A hand at the mouth, or a hand going to the mouth again and again. Sometimes *eating* | A bite is short, and may be called drinking |
| Hold a phone to your ear for 5 seconds | Phone near the ear. If the phone isn't found: a hand at the ear | |
| Look at a phone in your hand for 5 seconds | Using a phone | A remote control may be called a phone |
| Read a book | Looking at a book | Not told if the book isn't found, which is often |
| Wave with a raised hand, three times | Waving | |
| Two people: one drinks, the other holds a phone | Each their own | |

## An activity of your own

[ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md#teach-an-activity) has the ten steps, from recording to
switching it on. Do it an hour or more before the demonstration, and record from where the camera will be.

## Clips to record

Clips can be replayed after every change, so they are worth more than live tries. Record with a phone,
**lying sideways (landscape), 1080p, 30 frames a second, standing still**. Everyone in them must agree
to it.

| Clip | What to do | Seconds |
|---|---|---:|
| `01-full.mp4` | Walk in, sit, reach, pick up, hold 2 s, drink 3 s, put back, stand up, walk out | 40 |
| `02-no-drink.mp4` | Pick the bottle up, turn it in your hands, put it back | 20 |
| `03-face.mp4` | Scratch your cheek, rest your chin on your hand, rub an eye. The bottle stays on the table | 15 |
| `04-carry.mp4` | Pick it up, walk across the room and back, put it down | 20 |
| `05-cup.mp4` | Drink three times from a mug, putting it down each time | 25 |
| `06-phone.mp4` | Pick up a phone, look at it for 8 s, hold it to your ear for 5 s, put it down | 30 |
| `07-two.mp4` | Two people at one table. One takes the bottle and drinks, puts it down, then the other | 40 |
| `08-hidden.mp4` | Hold a book before the bottle for 3 s, take it away. Then hide the bottle and leave | 25 |
| `09-covered.mp4` | Drink three times from a small bottle that your hand covers, 5 s apart | 25 |
| `10-eat.mp4` | Eat a biscuit in four bites, then a few spoonfuls from a bowl | 30 |
| `11-head.mp4` | Scratch your head for 4 s, comb your hair for 6 s, rest your cheek on your hand for 5 s | 25 |

Before you start each clip, stand out of the picture for 2 seconds, with the bottle already in it.

**Write down what really happened**, with the second at which it began, before you look at what the
system says. Then compare. These print what it recognises:

```sh
cd pipeline
uv run python evaluation/actions_compare.py videos ~/clips/01-full.mp4 --ways E     # with everything on
uv run python evaluation/actions_compare.py videos ~/clips/01-full.mp4 --ways AE    # and beside it, Phase 9C
uv run python evaluation/actions.py ~/clips/01-full.mp4                             # Phase 9C, with the reasons
uv run python evaluation/actions_compare.py speed ~/clips/01-full.mp4 --ways AE     # frames a second
```

Lines that begin with `INFO` or `WARNING` come from MediaPipe and don't matter. `2>/dev/null` after a command
hides them, and errors too.

Copy this for each clip:

| Second | What happened | What it said | At | Right? |
|---|---|---|---|---|
| | | | | |

Keep the clips on this computer. `*.mp4` files outside the project's folder are never read by it unless
you choose them.

## If something isn't recognised

| You see | Likely because | Try |
|---|---|---|
| No box on the bottle | The detector doesn't find it | More light, a plain opaque bottle, closer to the camera. Drinking may still be recognised without it |
| *Bottle #02* where #01 was | It was gone for too long, or came back elsewhere | Nothing is wrong: it can't know that it is the same one |
| Reached, but not picked up | The bottle wasn't seen moving with the hand | Leave part of it visible; move it a hand's width or more |
| Holding, never picked up | It wasn't seen standing by itself first | Let it stand for 2 seconds before you touch it |
| No drinking | It stayed too short, or the camera saw neither the bottle nor the hand at the mouth | Turn a little so that the camera sees hand and mouth; stay 2 seconds |
| *May be drinking* | Only the pictures say so, or something speaks against it | Open the reasons: the sign not seen says which |
| *Eating* or *a hand at the mouth*, but it was a drink | They look alike when the bottle isn't found | Expected now and then |
| *Video model: Not available* | Its file isn't there | `(cd pipeline && uv run cvdoctor --download)`, then start the program again. The rest goes on without it |
| Not put down | The hand stayed on it | Take the hand right away from it |
| *Uncertain* between two people | Both hands were at it | Expected. It says so rather than choose |
| Slow, under 8 answers a second | Other programs, or the laptop is on battery | Close them; plug it in. The rate is under **Health** |
| A problem with *Fingers* under **Health** | The hand model isn't there | `(cd pipeline && uv run cvdoctor --download)`. The rest goes on without it |
