# Object Inspector: a guide

The Object Inspector shows what the program makes of the things you hold up to a camera: what was
detected, how surely, where it was found, whether it was shown, and why or why not. It recognises
exactly as Monitor does, but tells more and keeps no history.

- [Start it](#start-it)
- [What is on the page](#what-is-on-the-page)
- [Compare the ways of detecting](#compare-the-ways-of-detecting)
- [Say whether it is right](#say-whether-it-is-right)
- [The test with six objects](#the-test-with-six-objects)
- [What went wrong, and where to look](#what-went-wrong-and-where-to-look)
- [Privacy](#privacy)

How recognition works, and what was measured, is in [OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md) and
[PHASE_9D_1.md](PHASE_9D_1.md).

## Start it

```sh
./start.sh
```

Then, in Chrome on Windows:

| Page | Address |
|---|---|
| Object Inspector | http://localhost:3000/objects |
| Monitor | http://localhost:3000/monitor |

1. Open the Object Inspector and press **Start inspecting**. Chrome asks for the camera the first time.
2. Hold something up. **Recognised**, on the right, says what it is.
3. **Pause** freezes the picture last analysed, with everything about it. **Stop** turns the camera off.

Use `localhost`, not the computer's address: browsers only allow a camera there or over HTTPS.

**Only one camera is watched at a time.** If Monitor is running in another window, the Inspector says so and
asks before it ends that. Nothing is ended without your saying so.

**A video or a photo** can be inspected instead: choose *A video or photo* under **Look at**. A video plays
at its own speed. A photo is looked at four times a second, as if a camera kept still before it.

## What is on the page

### The picture

| Drawn | Means |
|---|---|
| Yellow box, solid | An object it believes is there: name, how sure, number |
| Yellow box, dashed | The same, but not detected at this moment. It is remembered for 5 seconds, or 15 in a hand |
| Grey box, dotted | Something it isn't sure of |
| Red box, dashed | Detected, but left out. Only with *Everything detected* |
| Pale blue, dashed | Where it just looked closer |
| **L** and **R** in a circle | The person's own left and right hand. In a mirrored picture their left is on the left |

The number (**#04**) is the object's own for as long as you inspect. It keeps it when it is given
another name.

**Show the picture as analysed** puts the very picture the boxes are about under them. Without it, the live
picture runs ahead of the boxes by as long as one takes.

### Recognised

The object you are presenting: the one in a hand, or else the largest that can be picked up. To choose
another, press its number in the table.

| It says | Means |
|---|---|
| **Confirmed** | Seen often enough and surely enough, with the closer look agreeing where there was one |
| **Unknown**, *Not sure* | Something is there, but it isn't sure enough what. **Candidates** are the names it was given |
| **Nothing recognised** | Nothing you could pick up was detected |

### Detected in this picture

Every detection in this one picture, the surest first, in the detector's own words (*cell phone*, *remote*).
Two names in one row mean that the detector gave both to the same thing. They are its own; none is made up.

| State | Means |
|---|---|
| **Shown** | It counts: it is drawn, and Monitor would show it |
| **Not sure yet** | It is being followed, but not shown. **Why** says what is missing |
| **Left out** | Too unsure, part of something else, or not a kind that is followed |
| **Remembered** | Shown, though not detected in this picture |

**Seen in** says whether the whole picture showed it, a closer look, or both.

### Closer looks

The part of the picture round a hand, exactly as it was given to the detector, cut from the picture that was
analysed. Left and right hand each have their own; hands close together share one. It isn't done in every
picture: only when a hand may be holding something not yet sure, or something uncertain is in view.
**Look closer now** asks for one.

### Performance

| Line | Means |
|---|---|
| Camera gives | Pictures a second from the camera. Fewer in the dark: many cameras halve it |
| Sent, Analysed | Pictures a second that go to the program, and that it answers |
| From picture to answer | How long one takes from the camera to its boxes |
| Age of what is shown | How old the picture is that the boxes are about. It should stay well under a second |
| Detector, whole picture / one closer look | How long the detector takes for each |
| Extra detector runs so far | How many closer looks there were |
| Asked of the camera, Camera gives | If these differ, the camera has no such picture |
| Before shrinking, Sent | The picture before and after it is made smaller for sending |
| The detector is given | The square that the whole picture is squeezed into, whatever was sent |

## Compare the ways of detecting

These count from the next picture, without starting again.

| **Find objects with** | What it does | What it tells you |
|---|---|---|
| Both, as Monitor does | The whole picture, and closer looks where they are due | What you get in Monitor |
| Whole picture only | No closer looks | What the closer look adds |
| Closer looks only | Counts only what a closer look found | What the closer look finds by itself. Most of the time nothing, because it isn't always looking |

| **Show** | |
|---|---|
| Confirmed objects | What Monitor would show |
| Everything detected | Every detection, also those left out, in the detector's own words |

**Picture** sets the camera: *Automatic* (1280 × 720 where there is one), *720p*, or *1080p*. With 1080p,
pictures of up to 1920 pixels are sent. The detector still gets its small square, so only closer looks gain
from it, and each picture takes longer to prepare and send.

To compare fairly, hold the object still and change one thing at a time. Or use a video, which can be
repeated exactly.

**Another detector.** D-FINE-S finds more small things and takes about four times as long. It is chosen when
the program is started, and used by Monitor too:

```sh
MONITOR_DETECTOR=dfine_s ./start.sh
```

The page's **Performance** says which one is running.

## Say whether it is right

1. Press **Pause**, so that nothing changes meanwhile.
2. Press **Judge** beside the object, in the table.
3. Choose **Correct**, **Incorrect** or **Can't tell**. If it is incorrect, choose what it really is.
   *Something not in this list* is for a thing it has no name for; *Nothing* for a box on nothing at all.
4. Press **It missed something** for what wasn't found.

Below that are the counts, what was most often confused with what, and the latest entries, which can be deleted
one by one. **Export as CSV** opens in a spreadsheet; **Export as JSON** has everything.

What is kept: your answer, the name it gave, how sure it was, where it was seen, its number and size, and the
time. No picture. Nothing is trained from it.

## The test with six objects

The **Guided test** on the right does the counting. For each object and situation:

1. Choose the **Object** and the **Situation**.
2. Press **Start test**. You have 5 seconds to take the object up.
3. Keep to the situation for the 10 seconds that it counts.
4. Read what came of it. If it is wrong about that, choose the right answer; you saw it, it didn't.
5. Press **Keep this result**. The marks under **Done so far** show what is left. Press one to do that test.

Sit 50 to 80 cm from the camera, with light on you and not behind you.

### The objects

| Object | Choose | Good to know |
|---|---|---|
| Mobile phone | Mobile phone | Screen or back towards the camera, not the edge |
| Computer mouse | Computer mouse | Hold it by the sides, so that its top is seen. Under a hand it is often taken for a phone |
| Keyboard | Keyboard | Most of it has to be in the picture |
| Clock | Clock | One with hands and a round face is found best |
| Cup | Cup | The handle and the rim help |
| Small bag | Handbag, if it has a handle or strap. *Something it has no name for* if it is a pouch or purse | It knows handbags, backpacks and suitcases. A pouch should be **Unknown** or nothing, not a handbag |

### The situations

| Situation | Do this | Should come out as |
|---|---|---|
| In front of the camera | Hold it still, facing the camera | Shown and kept |
| In one hand | Hold it as you usually would | Shown and kept |
| In both hands | Hold it with both, with its middle free | Shown and kept |
| Turned slowly | Once round in the ten seconds | Shown and kept. *Shown, then lost* is common when only an edge is seen |
| Partly covered | Cover about a third with your other hand | Shown and kept, or not shown. Not another name |
| On the desk | Put it down, hands away | Shown and kept. If it says *held*: said to be held by someone |
| Picked up again | From the desk, up | Shown and kept, with the same number |
| Taken away | Start with it in view. Take it out while it says *Get ready* | Nothing wrongly shown. It is remembered for 5 to 15 seconds first, so take it away at once |
| Empty hands | Show both palms, then fists | Nothing wrongly shown |
| Hand near the face | Touch your hair, cheek and ear | Nothing wrongly shown |
| Window behind | Sit so that a window or picture frame is in view | Nothing wrongly shown |
| Empty desk | Only the desk | Nothing wrongly shown |
| In view, not held | The object lies there, your hands are in view but away from it | Shown and kept, and not held |

Six objects and nine situations are 54 tests of about 20 seconds, and four more with nothing: 20 to 30
minutes. If that is too long, do *in front of the camera*, *in one hand* and *on the desk* for all six, then
the four with nothing: 22 tests, about 10 minutes.

Things already in view when you press **Start test** aren't counted against it, unless they are of the kind
you test.

### Then in Monitor

Stop inspecting, open http://localhost:3000/monitor and start it. Do these, one after another, and look at
**What they are doing**:

| Do this | It should not say |
|---|---|
| Use the mouse and the keyboard for 20 seconds | Using a phone, reading, holding |
| Leave a phone and a cup on the desk, hands in your lap | Using a phone, drinking, holding |
| Touch your hair and your cheek | Drinking, phone near the ear. *Hand moving about the head* is right |
| Pick the phone up and put it down | Phone near the ear |

## What went wrong, and where to look

Set **Show** to *Everything detected*, repeat it, and press **Pause** when it goes wrong.

| What you see | What it is | What may help |
|---|---|---|
| No box and no row for it | **Never detected.** The detector doesn't see it | Closer, more light, a plain background, another side. *1080p* if it is small. D-FINE-S |
| A row *Left out* or *Not sure yet* | **Detected, but not shown.** **Why** says what is missing | Keep still for two seconds. **Look closer now** |
| Another name | **Wrong name.** Two names in the row: it hesitated | Judge it, so that it is counted. Turn it |
| It was shown, then *Remembered*, then gone, or has a new number | **Shown, then lost.** | A hand covers it, or it moved too fast |
| *Held* on the desk | **Wrongly said to be held** | Judge it with the guided test's *In view, not held* |

| Trouble | Try |
|---|---|
| *A camera is being monitored in another window* | End that one, or press **End monitoring and inspect here** |
| The camera is blocked | Press the camera sign in Chrome's address bar, and allow it |
| The camera is in use | Close Teams, Zoom or the Camera app: Windows gives it to one program at a time |
| Fewer than 5 pictures a second analysed | Plug the laptop in and close other programs. *Whole picture only* shows what closer looks cost |
| *Camera gives* well under 30 | More light |
| 1080p asked for, and less given | The camera has no more. Many built-in ones stop at 1280 × 720 |

## Privacy

Pictures go from the browser to the program on this computer, are analysed in memory, and are gone with the
next one. The Inspector keeps no pictures, no sessions and no history of what people did; it doesn't add to
what Monitor remembers. Only what you judge is kept, in the program's own database, until you delete it.
The crops on the page are cut out in the browser and vanish with it.
