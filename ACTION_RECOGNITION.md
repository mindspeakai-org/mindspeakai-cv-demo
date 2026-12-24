# What people do with things: how it works

The **Monitor** page follows people and the things around them, and says who reaches for, picks up,
holds, carries, appears to drink from and puts down what, and why it thinks so. This explains the
rules. What was tested and how well it went is in [PHASE_9C.md](PHASE_9C.md); how to try it is in
[ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md).

**These rules are one of three ways the page now recognises what people do.** They need the thing to be
found. Phase 9D added two that don't, movement and pictures, and
[MULTIMODAL_ACTION_RECOGNITION.md](MULTIMODAL_ACTION_RECOGNITION.md) says how they work and how all three
are put together. With only *Things and hands* switched on, everything here is as it was in Phase 9C.

There is no trained model in the rules. Each action is a short list of **signs**, worked out from boxes,
body points and times. A sign is seen, not seen, or impossible to tell in this view, and the page
shows which. That makes every answer explainable, and it needs no recordings to start.

- [From a frame to an event](#from-a-frame-to-an-event)
- [Following things](#following-things)
- [Which hand is whose](#which-hand-is-whose)
- [What is between a person and a thing](#what-is-between-a-person-and-a-thing)
- [How each action is recognised](#how-each-action-is-recognised)
- [How sure it is](#how-sure-it-is)
- [What is kept](#what-is-kept)
- [What it can't do](#what-it-cant-do)

## From a frame to an event

```mermaid
flowchart LR
  frame[Camera frame] --> detector[Detector: people and things]
  detector --> people[Follow people, body points, names]
  detector --> things[Follow things]
  people --> between[Hands and things over the last 15 s]
  things --> between
  between -. "a hand near something" .-> fingers[Read that hand's fingers]
  fingers -.-> between
  between --> actions[Actions, with their signs]
  actions --> page[Monitor page]
  actions --> history[(History)]
```

The detector still runs once a frame, and things come from the same run as people. Nothing is sent
anywhere, and no frame is kept: only positions, for at most 15 seconds, in memory.

| File | What it owns |
|---|---|
| `pipeline/src/cvpipeline/objects.py` | Which bottle is which, whether it rests or moves, when it was last seen |
| `pipeline/src/cvpipeline/hands.py` | The fingers of one hand, and whose hand it is |
| `pipeline/src/cvpipeline/interactions.py` | What is between hands and things, and every action |
| `pipeline/src/cvpipeline/room.py` | People, names and postures, as before; asks the others and gives one answer |
| `backend/src/demo_api/history.py` | Keeping actions and events |
| `frontend/src/lib/actions.ts`, `src/app/monitor/doing.tsx`, `src/components/detection-overlay.tsx` | Words, cards and drawing |

**Distances** are in *body scales*: about the width of that person's shoulders, some 40 cm. So they
mean the same near and far. **Times** are seconds, never frame counts, so a slow computer changes
nothing but how finely it sees. **Positions** are where things would be if the camera had not moved:
the room already estimates the camera's movement, and it is taken out.

## Following things

Bottles, cups, glasses, phones, laptops, books, backpacks, remote controls, chairs, sofas, tables and
beds get a number that means something only within one session: *Bottle #01*, *Cup #02*. Since Phase 9D.1 so
do mice, keyboards, clocks, bags and cutlery, but nothing is told of what people do with those. When something
is believed to be there, and what it is called, is described in [OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md).

A new box is matched to a thing by where it is, how big it is, what kind it is and its colours,
together. Three things differ from following people:

- **Small things jump.** A carried cup can move by more than its own size between frames, so overlap
  alone would lose it.
- **Hands hide them.** A box too weak to begin something new can still continue something known.
- **They are mistaken for one another.** A cup half hidden by a hand is often called a phone or a
  remote control. A box of another small kind in the same place continues the thing, which keeps the
  kind it was first confirmed as. The lid and keys of an open laptop, often called books, begin nothing
  new while the laptop is followed.

| State | Means |
|---|---|
| Tentative | Seen once or twice. Not shown |
| Visible | Seen, for too short a time to say whether it rests |
| Stationary | In one place for half a second or more |
| Moving | Its position is changing |
| Temporarily lost | Not found for 0.7 seconds or more |
| No longer visible | Not found for 5 seconds, or 15 if a person stands in front of it or it was in a hand |

**Only a real detection counts as seeing something.** When the schedule skips the detector, or it
finds nothing, `observed` is false and `last_seen` stays where it was. The box is then where the thing
was, or beside the hand that holds it (`predicted`). The page draws it dashed and says when it was last
really seen. Skipped frames count neither for a thing nor against it.

**After it is gone, it is a new thing**, with one exception: the same kind of thing found within two
minutes in the very same place, with nothing else it could be, gets its number back. Anywhere else,
nothing shows that it is the same.

## Which hand is whose

Body points give each person's wrists and a rough palm, for nothing extra. Fingers need MediaPipe's
hand model, which costs about as much as a whole body, so it runs only for a hand that is near
something, is holding something or is at the face, and one hand at a time: people take turns, at most
about three looks a second for everyone together.

It is given a square round **one** wrist, never the whole picture. A hand found there is accepted only
if it is joined to that wrist, and clearly nearer to it than to any other wrist in view, whether the
same person's other one or somebody else's. The nearest hand is never taken for want of a better one.

It gives the palm, fingertips, direction, how open the hand is, and roughly how it is held (open,
curled as round a bottle, or closed). Not finding a hand says nothing: hands are small, blurred and hidden.
A point that isn't visible is *missing*. It is never put at zero, and never counts as evidence against.
So is a point outside the picture, and a face drawn on the chest, which is what the pose model does when the
head is out of view.

## What is between a person and a thing

| Relationship | When |
|---|---|
| Near | A hand within one body scale |
| Approaching, reaching towards | The hand comes closer by its own movement |
| Possible contact | The hand is on or against its box. Nothing more is known |
| Moving together | And it moves as the hand does |
| Holding, carrying, near mouth, near ear | It is in the hand: see below |
| Placing down, releasing | For a second after it left the hand |
| Uncertain | Two people's hands fit equally well, or it has been out of sight in a hand for 3 seconds |

No entry means there is nothing between them.

**Overlapping boxes never mean holding.** A hand in front of a bottle looks just like a hand on it.
Something is in a hand only if one of these was seen:

1. **It moved with the hand.** It went at least a quarter of a body scale, the hand's movement was at
   least half alike, and it didn't only move along with the whole body.
2. **It vanished from its place after a hand was there.** The place must look different once the hand has
   gone; if it looks the same, the detector only missed it. Told as uncertain.
3. **Fingers are round it, or it is at the mouth,** for about a second, and it was never seen standing
   anywhere by itself.

**With two people,** the hand whose movement it follows has it, not the nearest one. If neither is
clearly more alike, nobody is said to have it until it is clear.

## How each action is recognised

| Action | What has to be seen | Kept apart from |
|---|---|---|
| **Reaching** | The hand starts away from the thing, comes 0.4 body scales closer from the shoulder and in its direction, and arrives. If the arm didn't stretch, 0.7 | Walking past, a moving camera, a thing brought to the hand |
| **Picking up** | It was resting, the hand came from further away, and it left its place with the hand | A hand passing in front of it |
| **Holding** | It stays in the hand. While it is hidden this goes on, and after 3 seconds it is called uncertain | A thing on the table by the hand |
| **Carrying** | Held while the person walks, or their whole body moves more than 1.2 body scales in 1.5 seconds | Holding while leaning or standing up |
| **Drinking** | See below | |
| **Putting down** | It was in the hand, came to rest, the hand moved away, and it is still seen there | Letting go, which is told when it doesn't come to rest |

**Drinking** needs a bottle, cup or glass in the hand, its box at the mouth and not below it, the hand
up there too, for half a second. It ends half a second after it leaves the mouth. When less was seen
it takes longer and is told as less certain:

| Not seen | Then |
|---|---|
| It coming up to the mouth | 1.2 seconds at the mouth, instead of 0.5 |
| The container itself, hidden by the hand | 1.2 seconds with the hand at the mouth, and called uncertain |
| Any hand, as when the arm is out of the picture | It must have come up to the mouth and stayed 0.8 seconds. Called uncertain, and no hand is named. Not told if both hands are seen elsewhere, or someone else's is near it |

It is always *appears to be drinking*. What is in it, and whether anything was swallowed, can't be
seen. A bottle beside the face, under the chin or passing the mouth isn't drinking, and neither is a
phone at the ear or an empty hand at the face.

**Others,** with less evidence behind them:

| Action | What has to be seen |
|---|---|
| Using a phone, looking towards a book or a laptop | A hand on it and the head turned towards it, for 1.5 to 2 seconds (for a laptop, the hand is enough). Not whether anyone reads or attends |
| Phone near the ear | The phone in a hand, at the ear, for 0.8 seconds. Not whether anyone is talking |
| Waving | A raised empty hand going from side to side at least three times |
| Hand at the face | An empty hand at the face for 0.6 seconds |
| Hand to the mouth, again and again | Three or more times in 15 seconds, with an empty hand that goes down in between. It looks like eating with the fingers, but isn't called that |
| Hand moving about the head | At the head over the last 3 seconds, going to and fro at least twice |

## How sure it is

Not in percent. The rules have no probability to give, and a made-up one would mislead. Instead each
action counts its signs, such as *4 of 5 signs seen*, and has one of three words:

| Word | Means |
|---|---|
| Strongly supported | At least three signs seen, and none missing. *Appears to be …* |
| Possible | More signs seen than missing. *Possibly …* |
| Uncertain | It rests on something nobody saw. *May be …* or *may have …* |

Signs that couldn't be checked are listed but count neither way. **Strongly supported doesn't mean right**:
it says how much of the action was in view. What the pictures show can move it one step up or down.

The figures under **Confidence and diagnostics** are the detector's percentage for its box, and a score
from 0 to 1 for how well a thing is being followed. They say nothing about the action.

## What is kept

Actions and events, not frames. The table `monitor_actions` has one row for each stretch of an action:
who, what, with which thing and hand, from when to when, how sure, its signs, and what it came from:
`rules` for these. Single moments, such as reaching and picking up, are events in the timeline.

- An action belongs to a **segment**, one stretch of one person. So naming or correcting that person
  later names what they did, and a name can't move to someone else's actions.
- If it stops being certain who someone is, what they are doing is closed under the old segment and
  goes on under the new one, if it is seen to.
- A camera that stops ends every action at the last frame. Nothing is joined across a gap.
- Something seen flickering for less than its limit is one action, not several.
- Everything goes with the rest of the history: after 30 days, with the person, with the session, or
  when you delete the history.

In the live message, `tracks[].actions` says what each person is doing, `object_tracks` what each thing
is, and `relationships` what is between them. Posture, name, action and thing are separate fields:
someone can be Rahul, sitting, holding a bottle and drinking, all at once.

## What it can't do

- **Things the detector doesn't find aren't there.** In a hand, bottles and cups are found less often:
  they are half hidden, and small. If one is never found on its way up, these rules miss the drink. That is
  what the [other two ways](MULTIMODAL_ACTION_RECOGNITION.md) are for.
- **Something lying in front of or behind something else** looks as if it touches it. The picture is flat.
- **Food, cutlery, pens, combs, toothbrushes and clothes** aren't among the things it follows.
- **Combing, eating and your own activities** are not recognised by rules. The page has
  [other ways](MULTIMODAL_ACTION_RECOGNITION.md#what-each-activity-rests-on) for those.
- **Which surface** something was put on isn't said.
- **A handover** is told as one person letting go and the other holding, and only if both hands are seen.
- **Two hands under each other, or hands crossing over one thing,** end as *uncertain*.
