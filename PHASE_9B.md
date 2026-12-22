# Phase 9B: Recognising people and remembering them

The prototype now recognises enrolled people while they are across a room, follows them, notes when
they arrive and leave, recognises them when they come back, and keeps a history for each of them.

It was shown working from start to finish in the real program, with recorded footage of two people.
**It has not been tried with a real camera, in a real home, or with the people who will use it.** In
the footage available, two enrolled people are never in one picture, so [what that leaves
unproven](#what-is-not-proven) matters.

- [Start it](#start-it)
- [Demonstration, 10 minutes](#demonstration-10-minutes)
- [What was built](#what-was-built)
- [What was shown](#what-was-shown)
- [What is not proven](#what-is-not-proven)

## Start it

```sh
./start.sh
```

Open <http://localhost:3000>. Ctrl+C in the same window stops it. Nothing new has to be installed or
downloaded.

## Demonstration, 10 minutes

You need two people who agree to it, and a camera at 1.5 to 2 metres that sees the whole room.
Stay **within about 4 metres**, with light on faces rather than behind them.

**Enrol both people** (People page)

1. Type *Person A*'s name, tick **They agree…**, press **Add person**. Do the same for *Person B*.
2. Press **Enrol face**, then **Scan face**, alone and close to the camera. It asks for the front,
   each side, and the chin up and down, which takes under a minute.
3. It says how many samples it kept and which sides it saw. If a side is missing, scan again with
   **Keep the samples already saved** ticked.

**Run the scenario** (Monitor page, **Start monitoring**)

| # | Do this | You should see |
|---|---|---|
| 1 | A walks in and faces the camera for a few seconds | A box with *#1*, then *Person A* and a percentage. **Who is present** lists them, and *Person A arrived* |
| 2 | A sits down | *Sitting*, and for how long. The name stays |
| 3 | B walks in and faces the camera | A second box with *Person B* |
| 4 | They cross in front of each other | Both names disappear for a moment. That is on purpose: while they overlap it can't be sure who is who |
| 5 | Both face the camera again | The names return, each on the right person. Before that it may say *probably Person A* |
| 6 | A leaves for at least 10 seconds | *Person A left*, about 5 seconds after they went |
| 7 | A comes back and faces the camera | *Person A* again, *visit 2* |
| 8 | Press **Stop**, then People → **History** beside A | Both visits, and time sitting, standing, walking and lying |

**If it names nobody:** come closer, face the camera, or put on a light. Or press **Assign identity**
on the person's card and choose. **If a name is wrong:** press **Correct** on the card. The times move
to the right person everywhere.

**With a recorded video:** on Monitor, set **Watch** to *A video file* and choose it. What was seen in
videos is kept apart: in someone's history, set **Seen on** to *Recorded videos*. To enrol from a
video or photos, use **Or use photos or a video** under **Scan face**.

## What was built

| Asked for | What it does now |
|---|---|
| **Enrolment** | A guided scan from several angles, or photos or a video. Says which sides were seen. More samples can be added later, up to 60. A face can be updated or removed, and a person deleted with everything about them. Samples that don't look like the rest are left out, and a set that is mostly of someone else is refused |
| **Identity while moving** | A name stays through sitting, standing, walking and lying, and while someone is out of sight for a moment. Strangers stay *Person #3* |
| **Recognising again** | By face. Clothes help only just after a crossing or a moment out of sight, only as *probably*, and are never saved |
| **Memory** | For each person: first and last seen, here now or not, posture now, time in each posture, every arrival and departure, and earlier sessions. Kept 30 days |
| **Dashboard** | Name, how sure, box, posture and for how long, on the picture. Who is present, time in the room, recent arrivals and departures. Names can be confirmed, corrected or cleared |

### The problem that had to be fixed first

Before this phase almost nobody would have been recognised while monitoring. Pictures were sent 640
pixels wide, which made a face across a room 18 to 37 pixels wide, and faces under 60 were ignored.
Now pictures are 1280 wide, faces are looked for only where a person is, and compared from 24 pixels.
Faces to *learn* from must still be 60.

### How a name is decided

- **Several looks, never one.** At least three looks at a face are needed. Either all agree, or their
  average matches and no look was of anyone else.
- **How sure** is how alike the face is to the enrolled samples, from 50% to 100%. It isn't the
  chance of being right.
- **When two people overlap**, both names are withdrawn and each has to be recognised again. So a
  mix-up can't move one person's history to the other.
- **"Probably"** compares the colours of clothes with those of someone lost within the last 15
  seconds. It must be clearly the best match. It is shown, never written to the history, and goes
  away when a face says otherwise.
- **A visit** ends when someone is out of sight for more than 5 seconds. If they were lost in a
  crossing and someone unnamed is still there, it says *Not sure* rather than *Left*.

Nothing about looks or clothes is saved. Visits are worked out from the history that was already
kept, so correcting a name corrects the visits. The database did not change.

### Where it is

| Part | Files |
|---|---|
| Faces, clothes and naming | `pipeline/src/cvpipeline/faces.py`, `appearance.py` (new), `room.py` |
| Visits and memory | `backend/src/demo_api/visits.py` (new), `history.py`, `monitor.py`, `app.py` |
| Screens | `frontend/src/app/monitor/presence.tsx` (new), `people-here.tsx`, `frontend/src/app/people/memory.tsx` (new), `frontend/src/components/enrol-face.tsx` |

New routes, for the owner only: `GET /monitor/presence` and `GET /people/{id}/memory?source=`.
`PUT /people/{id}/face` takes `?add=true` and now answers with what was kept.

## What was shown

All on 22 December 2026, on the development laptop, which other programs were using too. The footage
is GMDCSA24 subjects 1 and 2, research volunteers filmed in their own rooms.

### The whole scenario, in the real program and a real browser

Both people were enrolled through the page, from clips that were not used again. The faces in them are
too small to learn from, so I cut out the heads and enlarged them 1.8 times; a real scan, close to the
camera, should do better. A second set for B was refused as not consistent enough. Then one video was
watched, made of whole clips one after another: A walks in and sits, 8 seconds of blank picture, B
stands, 8 seconds of blank picture, A again.

| Step | As a video file | Through the camera path |
|---|---|---|
| A recognised | Yes | Yes |
| A sits, name stays | Yes | Yes |
| A leaves | *Left*, at the right second | Yes |
| B recognised | Yes. Lost for the last 5 of 13 seconds, when B was followed under a new number and not named again | Yes, 3 times of 3. The first time only for the last second or so |
| A recognised on return | Yes, *visit 2*, within about 2 seconds | Yes, 2 times of 2 |
| History afterwards | Both visits, 16 s, mostly sitting | All visits, and the earlier session |
| Anyone given the wrong name | No | No |
| Pictures analysed a second | 9.4 | 5.1 at the end, on a busy computer |

*Camera path* means Chromium played the video as if it were a webcam, over and over for a minute. It
tests everything but the camera itself.

**One fault was found this way and fixed.** As A returned, the page said *probably Person B* for half
a second, until the face corrected it. Nothing wrong was saved. Clothes now count only for someone
gone 5 seconds or less, and must be much more alike.

### People crossing

A clip of two people dancing, who swap sides and overlap several times. They aren't enrolled, so I
gave them the names in the page, as an owner would.

- In the browser, both names were withdrawn at the first overlap and neither came back, in both tries:
  these people have no enrolled face to be recognised by. **No name moved to the other person.**
- With the same clip fed straight to the program at a steadier pace, both were correctly shown as
  *probably* themselves after the crossings, for about a second, until they overlapped again.

### Faces across a room

Clips not used for enrolment, 1280 pixels wide, 5 pictures a second:

| | Result |
|---|---|
| Clips in which the person was named correctly | 11 of 16 |
| Clips in which anyone was named wrongly | 0 of 16 |
| Time until named | 1.2 to 4.2 seconds |
| Strangers given a name | 0 of 13 clips |

**These clips also served to choose the settings, so this is not independent evidence**, and two people
are far too few to say how often it goes wrong.

### Clothes

How often two looks pass as the same clothes, over 13 clips:

| Likeness needed | Same person, 1 to 8 seconds apart (805 pairs) | Two different people (116 pairs) |
|---|---|---|
| 0.75 | 90% | 41% |
| 0.85 | 68% | 16% |
| 0.93 (used for someone who appears elsewhere) | 48% | 0% |

This is why clothes never name anyone.

### Checks

| Check | Result |
|---|---|
| Pipeline tests | 292 passed |
| Backend tests | 183 passed |
| Dashboard tests | 40 passed |
| Browser tests | 28 passed |
| Types, lint, production build | Clean |
| JEV review | Pipeline: medium risk, security 0.40, tests 0.48. Backend: **high** risk, security 0.73, tests 0.59. Frontend: medium risk, security 0.53, tests 0.53 |

JEV's backend result was checked against the code. The change adds two routes that show someone's
history. A test walks through every route there is and confirms that contributors are refused.

## What is not proven

- **A real camera and a real room.** None was used. I did not switch the laptop's webcam on, since it
  would film whoever was there.
- **Two enrolled people in one picture**, and so steps 3 to 5 of the demonstration as a whole. The
  parts were shown separately: two people tracked at once, names withdrawn when they cross, and people
  recognised by face. Names returning by face after a crossing is covered only by automated tests with
  made-up faces.
- **People who look alike.** Relatives are harder to tell apart and were not tested.

### Known limits

- Faces turned away, in poor light, or more than about 5 metres off are not recognised. In 5 of 16
  clips the person was never named.
- After a crossing, someone who doesn't show their face stays unnamed, and that time isn't counted as
  theirs until you say who it was.
- If someone takes another's place within 2 or 3 seconds, or their seat within 5, and never shows
  their face, the name can stay on the wrong person. Correct it by hand.
- A photo of someone can pass for them. This is for convenience, not security.
- One camera at a time.
- Bigger pictures take slightly longer to analyse: 121 ms each against 114 ms here.

## Privacy

Everything runs on this computer. Only people added with consent can be enrolled, and strangers are
never enrolled. Enrolment keeps measurements of a face, never photos. Monitoring saves no pictures,
faces or clothes: only names, times and postures. Deleting someone deletes their face measurements and
their history.

## Next

1. Do the demonstration above with two people. If a name ever lands on the wrong person, write down
   the time: that matters most.
2. Send the results back, especially steps 4, 5 and 7. They decide what to adjust.

Phase 9C was not begun, and nothing was committed.
