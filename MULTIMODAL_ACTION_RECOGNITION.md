# Recognising what people do from several kinds of evidence

Someone drinks, and the camera never finds the bottle: a hand hides it, or it is ten pixels wide. Until
Phase 9D nothing was said then. Now the **Monitor** page also looks at how the person moves and at what
the pictures of them look like, and says *possibly drinking* when enough of that agrees.

This explains how. What was measured is in [PHASE_9D.md](PHASE_9D.md), how to try it in
[ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md), and how to teach it activities of your own in
[ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md). The rules over things and hands are those of Phase 9C
and are explained in [ACTION_RECOGNITION.md](ACTION_RECOGNITION.md).

- [Three ways of looking](#three-ways-of-looking)
- [When each is used](#when-each-is-used)
- [Movement](#movement)
- [Pictures](#pictures)
- [A closer look for small things](#a-closer-look-for-small-things)
- [Putting it together](#putting-it-together)
- [How sure it is](#how-sure-it-is)
- [What each activity rests on](#what-each-activity-rests-on)
- [Whose action it is](#whose-action-it-is)
- [When something fails or is slow](#when-something-fails-or-is-slow)
- [What is sent, and what is kept](#what-is-sent-and-what-is-kept)
- [What it can't do](#what-it-cant-do)

## Three ways of looking

```mermaid
flowchart LR
  frame[Camera frame] --> detector[People and things]
  detector --> body[Body points of each person]
  detector --> rules
  body -. "a busy hand with nothing seen in it" .-> closer[A closer look round the hand]
  closer -.-> rules
  body --> rules[Things and hands: rules]
  body --> movement[Movement: 0.5 to 8 s of body points]
  body -. "a hand is up" .-> pictures[Pictures: 3 s of the upper body]
  rules --> together[What agrees, what speaks against it]
  movement --> together
  pictures --> together
  together --> page[Monitor page]
  together --> history[(History)]
```

| | Sees | Is good at | Fails when |
|---|---|---|---|
| **Things and hands** | A bottle in a hand, at the mouth | Saying what is held, picked up and drunk from | The thing isn't found. That is most of the time, for small things |
| **Movement** | Where the hands go, however little else is seen | Hands brought to the mouth, the ear, the hair | It has to say what for: people who eat, smoke, laugh and drink all move alike |
| **Pictures** | The whole of it, bottle or not | Drinking, eating, combing hair | It was taught with films, and sees what it knows wherever it looks |

No way needs the others. Each can be switched off on the Monitor page, under **How activities are
recognised**, and with only the first on the program does what it did in Phase 9C.

| File in `pipeline/src/cvpipeline/` | What it owns |
|---|---|
| `movement.py`, `movement_model.py` | The numbers that describe a movement, and the forest that reads them |
| `video_actions.py` | Pictures of one person, the video model, and the thread it runs in |
| `closer.py` | A second look for small things round a hand |
| `fusion.py` | What the evidence comes to |
| `interactions.py` | When each is asked, every action, and its signs |
| `custom.py` | Activities taught at home: a layer of the home's own over the video model's answers |
| `data/video_head.json`, `data/movement_model.json` | What was learned from labelled clips |
| `data/activity_library.npz` | Film clips of other activities, as numbers, that taught activities are told from |

## When each is used

The detector runs once a frame and body points are read once a frame, as before. The rest is used only
when there is something to see:

| | When | How often |
|---|---|---|
| Movement | A person's body points are fresh | Twice a second for each person |
| Pictures | A hand is up near the head, and for 2 seconds after. Or a hand is out of view: then for 4 seconds in every 10, one person at a time. While an activity taught at home is switched on: whoever is in view, hands up or not, in turns of 4 seconds if there are more than 2. A look lasts 6.4 seconds, then begins anew with the last three pictures: what the model makes of a longer one drifts | Five pictures a second for each of at most 2 people |
| A closer look | A hand is up or has just moved by itself, and nothing is seen in it | One hand at a time. Again at once while it shows something that isn't followed yet. Otherwise after 0.6 seconds, and each time twice as long, up to 4 seconds |
| Fingers | A hand is near something, as before | About three looks a second for everyone together |

With both hands in view and down, the video model isn't shown anybody.

## Movement

From the last 8 seconds of each person's body points, at an even ten times a second:

- **For each hand**: the distance to the mouth, the nearer ear, the head and its own shoulder; the
  angle at the elbow; how high and how far out it is; its speed, acceleration and direction.
- **For the body**: how wide the shoulders look and how they tilt (turned to the side they look
  narrow), where the head is turned and whether it is lowered, how far the back leans, and how fast
  the whole body moves.

These are summed up over the last **0.5, 1, 2, 4 and 8 seconds** as an average, least and most. Over the
longer ones it also counts how often a hand came to the face and went to and fro, how far it travelled and
how straight. And it counts how much of the time each hand was seen at all.

- **Distances are in body scales**, about a shoulder width, so near and far mean the same.
- **A point that isn't visible is missing**, never at zero. A gap of up to 0.6 seconds is
  bridged.
- **Only the past is used**, and times are seconds, so a slow or uneven frame rate changes how much is
  known, not what it means.
- **Left and right are kept apart.** The hand that came nearer the face comes first, and which one
  that was is kept with it.

**The forest.** A random forest learned from labelled film clips to tell *hand to the mouth*, *combing
hair*, *waving* and everything else apart. It uses the windows up to 2 seconds: longer ones would have
taught it how long the clips were. Its word alone is weak, so **nothing is ever said because of it alone**.
It can back up what the pictures say, or speak against combing.

**The rules.** Hands waving, going to the mouth again and again, moving about the head, or staying at the
ear are told from where the hand is. They need no model.

## Pictures

**The model** is Google's MoViNet-A0-Stream, trained on 600 kinds of short web video. It is shown one
small picture at a time and remembers what it needs of the earlier ones, so watching somebody costs one short
run a picture. Why this one was chosen is in
[PHASE_9D.md](PHASE_9D.md#the-video-model-and-why-this-one).

**What it is shown.** A square round one person's shoulders, 4.5 shoulder widths wide, at 172 by 172
pixels. That leaves room round them for a raised elbow and for what is in their hands. Whatever is in
somebody else's box, and not in theirs, is painted over in grey. If more than half of what would show them
is in somebody else's box too, there is no picture, and so no answer.

**What it answers.** Its 600 classes include *drinking shots* and *sipping cup*, but not drinking, and in
a living room its likeliest class is often absurd. So a small layer of our own (a multinomial logistic
regression, taught with labelled clips) turns the 600 answers into the few kinds it was taught:
drinking, eating, combing hair, smoking, pouring, waving, and *other*. Smoking and pouring were taught so
that they aren't taken for drinking, and are never told. Waving is left to the rules: clapping
looks the same to the model.

**Over what time.** An answer is about the latest 16 pictures at most, which is 3.2 seconds. The model's
own layers reach back a few pictures more, with little weight. The first comes after 5 pictures, which is
one second.

**Beginning again.** A sip takes a second. After a quiet while with a hand up, 3 seconds of nothing would
drown it. So when a hand comes up again, and what was seen until then pointed to nothing at all, the model
begins afresh with the last three pictures.

## A closer look for small things

*Phase 9D.1 changed this: other sizes, both hands in one, and looks at whatever is unsure. How it works now is in
[OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md#the-closer-look). What follows is Phase 9D's.*

The detector sees the whole picture shrunk to 512 pixels, and in that a bottle across the room is a dozen
pixels high. So for a busy hand with nothing seen in it, the square round the hand is cut out of the frame at
its own full resolution and looked at by the same detector, several times larger. What is found is placed back
in the frame, merged with what is already there, and followed under the same number.

Only a detection counts, with the same limits as anywhere else. **A hand's movement says where to look, never
that anything is there.** Three things are left out, because they were usually wrong:

- what the edge of the square cuts off, as half a thing is easily taken for another;
- laptops and backpacks, which the whole picture shows better: an open book from near by was called a laptop;
- remote controls: a fist, a brush and a phone were all called one, and nothing that was one ever was.

**Each look costs as much as the whole picture does**, so none is spent on what is known. A thing that is being
followed is nothing new, and one that was in the hand is looked for again only when it hasn't been seen for
0.4 seconds.

It isn't used on somebody so near that the square would be almost the whole picture. What it finds, and what
it costs, is in [PHASE_9D.md](PHASE_9D.md#is-the-closer-look-worth-it).

## Putting it together

Everything about one stay of a hand at the mouth or the hair is gathered in one place: a *visit*. It begins
when the hand comes within one shoulder width of the mouth and ends when it has been clearly further away for
0.6 seconds. Each visit is told once, as one thing.

**Scores are never averaged.** They come from different models, each with its own scale. Instead, each
of the three ways is one line of evidence, and it can do three things: speak **for** something, speak
**against** it, or have **nothing to say**.

| | For drinking | Against it | Nothing to say |
|---|---|---|---|
| **Things** | A bottle, cup or glass seen at the mouth, in the hand, in two frames or more | Something else in the hand, such as a phone | Nothing found. **A hand hides a bottle, so this is never evidence against** |
| **Movement** | The forest gives *hand to the mouth* 0.35 or more | | Less than that, or the arm wasn't seen |
| **Pictures** | Drinking scores 0.4 or more, twice running, in pictures of the time the hand was there | Five answers about this visit and drinking never reached 0.1 | Anything between, or no answer |

Then they are counted:

| Speak for it | Against it | It is told as |
|---|---|---|
| Three | None | **Strongly supported** |
| Two | None | **Possible** |
| Two | One | **Uncertain** |
| The pictures alone | None | **Uncertain** |
| Anything less | | Nothing |

When the rules over things have already recognised a drink by themselves, that stands as in Phase 9C. The
pictures then make it one step more or less certain, and a drink that was uncertain is dropped if the pictures
speak against it.

Signs read from the same body points, such as a bent elbow and a hand at the mouth, are **one** line of
evidence however many there are. They are listed, but not counted twice.

**Two examples.**

| | Hidden bottle | Visible bottle |
|---|---|---|
| Things | Nothing found: nothing to say | Bottle in the hand, at the mouth: for |
| Movement | Hand to the mouth, elbow bent: for | The same: for |
| Pictures | Look like drinking: for | The same: for |
| **Told as** | ***Possibly drinking***, no object named | ***Appears to be drinking from a bottle*** |

**When it can't tell which.** If eating, drinking and smoking together score 0.6 or more, but none is clear by
itself 1.5 seconds later, it says what can be seen: *a hand at the mouth*. If the hand comes to the mouth three
times or more, it is *hand going to the mouth again and again*.

A cup seen at the mouth settles it only if drinking is the likeliest of the three in the pictures. If they find
eating or smoking likelier, the two disagree, and it stays *a hand at the mouth*. That is what keeps a glass on
a shelf behind somebody from becoming a drink.

**Combing asks for more**, because a hand is near the head for so many reasons. The pictures have to score it 0.6
or more, twice running. The hand has to have been there for 0.4 seconds and be there still, near the head or
somewhat below it, as long hair is. And the forest has to give *combing hair* 0.3 or more: with less, the
movement speaks against it.

**Where the hands are has the last word.** With both hands in view and away from the head, nobody is
drinking, whatever the pictures say. If the hands can't be seen, the pictures may be right, but that is
told as uncertain.

**Old answers aren't used.** The video model works beside the frames, so what it says is about a moment ago,
and says when that was. An answer older than 1.5 seconds says nothing about now. One that comes more than 2.5
seconds after the hand has left isn't used for that visit. The signs, times and thresholds are in
`fusion.py`, with the measurements they come from.

**It becomes better known.** An activity may be told as uncertain at first and get more certain, or get its
object, as more is seen. It stays the same activity, in the timeline and in the history, and keeps
the best evidence it had.

## How sure it is

| Word | Means | How it is put |
|---|---|---|
| **Strongly supported** | All three kinds agree. Or at least three signs of the rules were seen, none is missing, and the pictures don't speak against it | *Appears to be drinking from a bottle* |
| **Possible** | Two kinds agree, or more signs were seen than missed | *Possibly drinking* |
| **Uncertain** | One kind only, or something speaks against it | *May be drinking* |
| Unknown | Nothing that is enough | *No activity recognised* |

**None of these is a probability, and none was measured in your home.** *Strongly supported* says how much
agreed, not how often that is right. The scores under **How activities are recognised** are each
model's own, and one can't be compared with another.

## What each activity rests on

| Activity | Things | Movement | Pictures | Highest it can reach without a thing |
|---|---|---|---|---|
| Drinking | ✓ | ✓ | ✓ | Possible |
| Eating | | ✓ | ✓ | Possible |
| Combing or brushing hair | | ✓ | ✓ | Possible |
| A hand at the mouth | | ✓ | ✓ | Possible |
| Hand to the mouth again and again; hand at the ear; hand on the head; hand moving about the head; waving; touched their face | | ✓ (rules) | | Possible |
| Reaching, picking up, holding, carrying, putting down | ✓ | | | Not told |
| Using a phone, phone near the ear, looking at a book, using a laptop | ✓ | | | Not told |
| Your own activities | | | ✓ (taught) | Possible |

**Not claimed:** brushing teeth, smoking, reading or phoning from pictures alone. See
[what no model was taught](ACTIVITY_MODEL_GUIDE.md#what-no-model-was-taught).

Posture and activity are separate, and several activities can go on at once: somebody can be sitting,
holding a cup and appear to be drinking.

## Whose action it is

- Movement, pictures and evidence are kept for each followed person separately, under one *segment*: a
  stretch in which it is certain that it is the same person.
- **When that is no longer certain, everything is forgotten** and begins anew: the last seconds of movement, the
  pictures, the visits and what the video model remembers. What was going on is closed under the old
  name.
- Other people are painted over in the pictures, and an overlap that is too large gives no picture.
- What is recognised never decides who somebody is.

## When something fails or is slow

| What happens | What it does |
|---|---|
| The video model is missing, damaged or fails while running | It is switched off, **Health** says why, and everything else goes on |
| The closer look fails | The same, for the closer look |
| A taught model is damaged or from an older version | It isn't used, and the Train page says so |
| The computer can't keep up | At most 12 pictures wait, for everybody together. The oldest are left out, and answers say how old they are. **Following people never waits for the video model** |
| More than 2 people have a hand up | Two are watched, those already being watched first |
| The camera stops | What was going on ends at the last frame. Nothing is joined across a gap |

One copy of each model is used for everybody and loaded when it is first needed.

## What is sent, and what is kept

**Kept in memory**, never on disk: at most 15 seconds of body points and of where things were, 3 small
pictures of each person, and what waits for the video model (12 at most). **Kept in the history**: as in Phase 9C, who did what, when, with which
thing, how sure it was, its signs, and which kinds of evidence it came from. No picture, face or body point is
stored, and nothing leaves the computer.

For developers, on `WS /monitor`:

```json
{"options": {"diagnosis": true, "paths": {"objects": true, "closer": true, "movement": true, "video": false}}}
```

`paths` switches the ways on and off, from the next frame. With `diagnosis`, each person in `tracks` also has
`paths`: what each way makes of them by itself, and what is missing. Each of `tracks[].actions` has a
`source`, such as `movement+video`, and `last_action` is the last one that ended. `metrics` has what each way
cost: `closer_ms`, `movement_ms` and `video_ms` are part of the frame's time, and `video_model_ms` is what
the model takes for a picture, beside it.

In Python, `Interactions(hands)` alone is Phase 9C. `Interactions(hands, Paths(), CloserLook(detector),
VideoReader())` has everything on.

## What it can't do

- **See what it wasn't shown.** With the back to the camera, or the face and hands out of the picture,
  nothing can be told.
- **Tell eating from drinking reliably.** They look alike. Some eating is called drinking, and most eating is
  only *a hand at the mouth* or isn't told at all.
- **Tell a phone held before the mouth** from food or a cigarette, when the phone isn't found. It is *a hand
  at the mouth*, which is true.
- **Say what is in a cup**, or whether anything was swallowed.
- **Know your home.** The models learned from film scenes. Teach it
  [your own activities](ACTIVITY_MODEL_GUIDE.md#teach-an-activity) where that matters.
- **Watch more than two people closely** at the same time.
