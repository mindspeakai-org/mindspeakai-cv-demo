# How objects are recognised

From the camera to a name on the screen: what happens to a picture, what can go wrong at each step, and the
rules that decide whether something is shown. What was gained is in [PHASE_9D_1.md](PHASE_9D_1.md); how to
watch it work is in [OBJECT_INSPECTOR_GUIDE.md](OBJECT_INSPECTOR_GUIDE.md).

- [The way of a picture](#the-way-of-a-picture)
- [What can be recognised](#what-can-be-recognised)
- [How sure it has to be](#how-sure-it-has-to-be)
- [The closer look](#the-closer-look)
- [What it is called, over time](#what-it-is-called-over-time)
- [Things that aren't there](#things-that-arent-there)
- [Seen, near, held, used](#seen-near-held-used)
- [What the detector knows](#what-the-detector-knows)
- [In the code](#in-the-code)

## The way of a picture

| Step | What happens | What can go wrong |
|---|---|---|
| 1. Camera | The browser asks for 1280 × 720, or 1920 × 1080 if chosen | Blur when something moves, few pictures a second in the dark, colours washed out against a window. Nothing later mends this |
| 2. Sending | Shrunk once, to at most 1280 pixels (1920 with 1080p), and compressed once as JPEG at quality 0.8. Never enlarged | A mouse a metre away is some 60 pixels wide by now |
| 3. The detector's square | The whole picture is squeezed into 512 × 512 | **The largest loss.** From 1280 × 720 a thing keeps 40% of its width and 71% of its height. That mouse is 24 pixels wide |
| 4. Detection | D-FINE-N gives 300 boxes with a score for each of 80 classes | Small things score low. A thing without a class (a pouch, keys, glasses) gets the nearest name or none |
| 5. Too unsure | Below 0.2 a box is dropped at once | Much of what is small ends here: of small things in photos, half score less |
| 6. Kinds | 22 kinds are followed. The other household classes are reported only for the picture they were found in | Before Phase 9D.1 this dropped most of the mice, keyboards, clocks and bags |
| 7. Double boxes | Boxes on the same spot are merged by overlap, whatever they are called: an armchair found as a chair and as a sofa is one thing with two names. A part becomes one with its whole if the two are lookalikes: a clock and its face. A whole surer than 0.40, that is: round something small and unclear there are weak boxes of any size | Two cups side by side may become one |
| 8. The same thing as before | Matched by place, size, kind and colour. What is shown already is asked first, and may be left unmatched for a frame | Something moved fast is a new thing |
| 9. Long enough, sure enough | See [How sure it has to be](#how-sure-it-has-to-be) | Right, but shown half a second later |
| 10. Drawing | Boxes are placed by share of the picture, over the live camera | The picture has moved on by the time that one takes: boxes trail behind a moving hand |

The detector's share of the time isn't the only limit: a picture waits for the one before it, so a slow
computer sees fewer pictures, and *three times* takes longer.

## What can be recognised

One list, in `pipeline/src/cvpipeline/kinds.py`, is the only place where a kind is described. Everything else
asks it. The dashboard's titles come from the same list, and a test compares them.

| Shown as | The detector's class | Surer than | Can be picked up | Looked for round hands | Actions told |
|---|---|---:|---|---|---|
| Bottle | bottle | 0.40 | yes | yes | yes, drinking |
| Cup | cup | 0.40 | yes | yes | yes, drinking |
| Glass | wine glass | 0.40 | yes | yes | yes, drinking |
| Bowl | bowl | 0.45 | yes | yes | |
| Mobile phone | cell phone | 0.50 | yes | yes | yes, phone use |
| Remote control | remote | 0.60 | yes | yes | yes |
| **Computer mouse** | mouse | 0.40 | yes | yes | |
| **Keyboard** | keyboard | 0.45 | yes | yes | |
| Book | book | 0.50 | yes | yes | yes, reading |
| Laptop | laptop | 0.50 | yes | | yes |
| **Clock** | clock | 0.40 | yes | yes | |
| Backpack | backpack | 0.40 | yes | | yes |
| **Handbag** | handbag | 0.50 | yes | yes | |
| **Suitcase** | suitcase | 0.40 | yes | | |
| **Scissors** | scissors | 0.40 | yes | yes | |
| **Toothbrush** | toothbrush | 0.45 | yes | yes | |
| **Spoon**, **Fork** | spoon, fork | 0.50, 0.45 | yes | yes | |
| Chair, sofa, table, bed | chair, couch, dining table, bed | 0.55 | furniture | | |

Bold: followed since Phase 9D.1. So was the bowl.

These are five different things, and one doesn't follow from another:

- **Detectable:** the model has a class for it. That is 80 classes, about 45 of them things in a home.
- **Followed:** it has a number from picture to picture. The 22 above.
- **Portable:** a person can pick it up. The rest is furniture.
- **Handheld:** small enough for a hand to hide part of it, so it is looked for round hands.
- **Actions told:** reaching, picking up, holding, putting down. The new kinds have **none**: a hand lies on a
  mouse all day, and nobody has tried those rules on them.

**A pouch has no class.** It should come out as unknown, or not at all. It is never made into a handbag on
purpose, but the detector may give it that name; then the limit of 0.50 has to stop it.

## How sure it has to be

People and things have separate limits. Those for people are what they were, and a test holds them there.

| Limit | Value | For |
|---|---:|---|
| A person | 0.55 | Counting somebody. Chosen in Phase 9A.1 |
| A person already followed | 0.25 | Not losing them |
| Something already followed | 0.20 | Not losing it. A box this weak never begins anything |
| A candidate | 0.25 | Worth following quietly, and a closer look |
| A candidate that counts | ¾ of the kind's limit | A sighting that adds to the three it needs |
| Shown | the kind's limit, 0.40 to 0.60 | The average over its last ten sightings |
| Shown, when a closer look agrees | 0.05 less | The average of both views |
| In a closer look | 0.25 | Whether it says anything |
| Called something else | 60% of the evidence, or 75% | For a lookalike, or for anything else |

**To be shown,** a thing has to be seen three times, over a quarter of a second or more, and:

- it was looked at closer, and both views together are sure enough; or
- both the whole picture and three sightings are sure enough, and nobody looked closer within three seconds; or
- the whole picture is surer than 0.75; or
- it fills so much of the picture that a closer look shows no more.

**A weak box never becomes sure by being seen again.** What looks a little like a phone does so in every
picture. A closer look sees it anew, so that counts as a second opinion.

A single limit for all kinds would be wrong: at 0.45 a mouse was right 7 times in 10 on photos, a book 5.

### Why not simply lower the limit?

On 1,568 labelled photos, everything together:

| Limit | 0.15 | 0.20 | 0.25 | 0.30 | 0.35 | 0.45 | 0.55 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Found | 65% | 61% | 57% | 52% | 48% | 39% | 31% |
| Right, of what is said | 11% | 17% | 25% | 34% | 43% | 61% | 75% |

At 0.25 nearly twice as much is found as at 0.55, and three in four are wrong. So weak boxes are looked at
again instead of shown. On 2,771 boxes from these photos, looked at a second time from nearer:

| Rule | Right | Of what is there and was boxed, kept |
|---|---:|---:|
| Whole picture ≥ 0.55 | 76% | 62% |
| **Average of both ≥ 0.50** | 75% | **72%** |
| Average of both ≥ 0.45 | 68% | 79% |
| Whole picture ≥ 0.45 | 63% | 76% |

## The closer look

A square of the picture as it came, before it was squeezed, is given to the same detector by itself.

**Where.** Round a hand, a little ahead of it along the forearm; or round something the whole picture is unsure
of. Two hands closer than 1.2 body scales (about half a metre) share one square.

**How wide.** What a hand has isn't known, so sizes are tried in turn, each time one shows nothing:

| Square | About | For |
|---|---|---|
| 3.6 body scales | 1.4 m | Bags, keyboards, what is held with both hands |
| 2.2 | 90 cm | Bottles, books |
| 1.3 | 50 cm | Phones, mice, cups |
| 3.5 times the thing's own size | | A candidate, or what the last look cut off |

The largest that is clearly closer than the whole picture comes first, because it cuts the least off. A square
wider than two thirds of the picture isn't worth it, and none is taken.

How wide matters more than how large it ends up. For 281 things that people were near, how many were given
at least 0.4:

| Whole picture | 1.6 × its size | 2.5 × | 4 × | 6 × |
|---:|---:|---:|---:|---:|
| 40% | 35% | 49% | 54% | 55% |

Too tight is worse than not looking. Things of 24 to 40 pixels gained most (28% to 57%); things of 100 pixels or
more hardly anything.

**It can't show what the camera didn't catch.** Enlarging a blur shows a larger blur.

**What counts from it.** What is cut off by the square's edge doesn't: half a thing is easily taken for another.
Nor does what isn't by the hand, unless the whole picture has something there too. A remote control seen only in
a closer look doesn't count at all: a fist looks like one. What was cut off is where the next look goes.

**When.**

| It looks | It doesn't |
|---|---|
| A hand is held up, or up at the head | The hand rests |
| A hand has just moved by itself, or come back into view | What is in it is already seen |
| Something unsure is in view | The square is dark or smeared (3 of 478 looks) |
| Something shown has a name in doubt | It is up at a face, half hidden |
| You ask, in the Inspector | |

After a look that shows nothing new, the next one waits: 0.6 seconds, then 1.2, 2.4 and 4. For a candidate 2
seconds, up to 16. There is at most one look per picture, and looks take at most half of the time. If a look was
made while a thing was blurred and the whole picture has since become much surer, that look is forgotten.

**Not in the background.** With the look on its own thread, 10.5 to 12.5 pictures a second were analysed
against 10.6 to 11.4 in line, but each look took twice as long and 110 MB more were needed. The two share the
same processor cores. What helps is looking less often.

## What it is called, over time

Every sighting adds evidence for each name it was given: the score squared, so being sure once counts for more
than being unsure twice. Sightings closer than 0.2 seconds count for less, as they show the same picture. For
something shown, about a quarter of a minute of it is remembered, and only boxes strong enough to have begun a
thing of that name count. For a candidate it is the last second or two, so it is shown as soon as it is clear.

- **One wrong name changes nothing, nor do some seconds of it.** It takes 60% of the evidence for the two names
  for a lookalike, 75% for anything else. A mouse seen from the side is called a phone for seconds on end, and stays
  a mouse. Until the 2026-12-24 fix it was a phone by the second second, and a mouse again later.
- **Called again what it was called before, it has its old number.** Mouse #01 that was Phone #02 for a while is
  Mouse #01 again, not Mouse #02.
- **In the place of something shown, any box is that thing.** A second name there is evidence about its name, not
  a second thing.
- **A wrong name isn't kept forever.** Phase 9D fixed a name once it was shown. Now it can be corrected; what was
  told of it under the old name ends.
- **Two names nearly as strong: it isn't shown.** The Inspector says *Unknown*, and which names.
- **At a face,** where a hand hides it, names don't count. A cup at the mouth is detected as a phone.
- **Another thing in the same hand** is told by its colours: then it gets a new number.

Lookalikes, which may be one another seen badly: phone, remote, mouse · cup, bottle, glass, bowl · book, keyboard,
laptop · backpack, handbag, suitcase · scissors, toothbrush, spoon, fork. They stay different kinds. It only means
that a box of one may continue the track of another in the same place.

A thing not seen is remembered for 5 seconds, or 15 behind a person or in a hand. The same kind in the very same
place within two minutes gets its number back. Nothing is carried over from one session to the next.

## Things that aren't there

A window was called a phone. What stops such a box now:

| Rule | Stops |
|---|---|
| A second opinion from nearer | A box the whole picture is only half sure of. Of boxes at 0.55 or more that the closer look gave less than 0.3, a third or fewer were right |
| A phone, remote or mouse that fills more than 35% of the picture, corner to corner, needs 0.2 more | A window or door taken for a phone, which is too large for a closer look |
| Conflicting names | Something called a phone now and a remote next |
| Monitor draws and counts, of the kinds that are followed, only what is confirmed | A box the detector gave in one picture. Until Phase 9D.1 each one of 0.55 or more was drawn and counted |
| A candidate looked at in vain keeps that for 20 seconds, where it was | The same patch of wall, again and again |
| Part of a laptop | Its lid and keys, called books |

**Not because it stands still.** A clock or a phone may lie there for hours.

A window that the detector calls a phone at 0.75 or more, three times, will still be shown as one. No rule here can tell.

Two ideas were measured and left out. Whether a box has a likely size for its kind said little beyond the score.
Whether a class that isn't followed has a stronger box in the same place was too rare to matter.

## Seen, near, held, used

| | What it takes |
|---|---|
| In view | It is shown |
| Near a hand | Its box is by a hand. Nothing is said of that |
| Held | One of the kinds with actions, taken up: it moved with the hand, or left its place with it |
| Used | Held, and at the mouth, the ear or before the eyes for long enough |

A mouse, keyboard or clock never gets past the second row. A phone behind somebody never gets past the first.

## What the detector knows

What D-FINE-N and D-FINE-S find in 1,568 photos of COCO's validation set: **found / right**, in percent, at three
limits. Photos are easier than a webcam and harder than one thing held up to it: many of the things are tiny.

| | N 0.25 | N 0.45 | N 0.55 | S 0.25 | S 0.45 | S 0.55 |
|---|---:|---:|---:|---:|---:|---:|
| Phone | 54/23 | 41/54 | 32/66 | 71/25 | 58/51 | 49/63 |
| Mouse | 84/37 | 78/72 | 71/86 | 88/43 | 82/73 | 80/83 |
| Keyboard | 81/41 | 72/64 | 61/75 | 87/40 | 78/61 | 67/71 |
| Clock | 69/48 | 61/81 | 57/89 | 80/42 | 69/74 | 66/85 |
| Cup | 62/23 | 44/57 | 37/71 | 79/27 | 64/56 | 56/68 |
| Bottle | 63/27 | 43/60 | 33/74 | 78/31 | 62/61 | 53/75 |
| Glass | 50/32 | 33/78 | 31/87 | 71/35 | 59/73 | 49/82 |
| Handbag | 40/16 | 16/44 | 10/65 | 57/16 | 33/43 | 24/59 |
| Backpack | 42/18 | 25/49 | 18/63 | 59/19 | 36/45 | 28/63 |
| Suitcase | 74/42 | 55/73 | 44/83 | 80/41 | 66/74 | 59/85 |
| Remote | 52/23 | 32/53 | 27/70 | 76/30 | 65/61 | 54/72 |
| Laptop | 79/45 | 73/76 | 67/85 | 86/46 | 78/76 | 76/82 |
| Book | 46/20 | 16/49 | 7/58 | 65/21 | 30/47 | 17/58 |
| All 18 | 57/25 | 39/61 | 31/75 | 73/27 | 55/58 | 46/71 |

| By size in the photo | N 0.15 | N 0.55 | S 0.15 | S 0.55 |
|---|---:|---:|---:|---:|
| Small (under 32 × 32 pixels) | 48% | 10% | 71% | 29% |
| Medium | 84% | 49% | 88% | 61% |
| Large (over 96 × 96) | 92% | 73% | 95% | 81% |

Once a thing is large in the picture, its strongest name is nearly always right: mouse 18 of 18, clock 35 of 37,
keyboard 76 of 84, cup 112 of 135, phone 26 of 33, remote 14 of 18, handbag 29 of 53. Things are lost by being
small, by the limit, and by not being followed; seldom by the detector not knowing them. Handbags are the exception.

D-FINE-S takes four times as long (328 ms against 79, on the same busy computer). It is there to be tried:
`MONITOR_DETECTOR=dfine_s ./start.sh`. Its limits for people are 0.1 higher than D-FINE-N's, as it needed that to be
as precise in Phase 9A.1; they weren't tried in a room.

## In the code

| File | What |
|---|---|
| `pipeline/src/cvpipeline/kinds.py` | The list of kinds |
| `pipeline/src/cvpipeline/scene.py` | The detector, the limits for people |
| `pipeline/src/cvpipeline/objects.py` | Following things: evidence, being shown, names |
| `pipeline/src/cvpipeline/closer.py` | One closer look: where, how wide, what counts |
| `pipeline/src/cvpipeline/interactions.py` | When to look closer; what people do with things |
| `backend/src/demo_api/inspector.py` | What somebody judged |
| `backend/src/demo_api/monitor.py` | The connection for Monitor and the Inspector |
| `frontend/src/lib/inspector.ts` | What the Inspector makes of an answer |
| `frontend/src/app/objects/` | The page |
| `pipeline/evaluation/objects_compare.py` | The measurements |

The Inspector uses Monitor's connection, `/monitor`, with `inspect=1`. It then tells every candidate and crop, and
keeps no session. `{"options": {"way": "whole" | "hands" | "both"}}` switches the way, and `{"look": true}` asks for a
closer look. If a camera is being monitored it is closed with code 4423, unless `takeover=1` is given.
