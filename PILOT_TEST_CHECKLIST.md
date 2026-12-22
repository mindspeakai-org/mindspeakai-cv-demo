# Pilot test checklist

For a real camera in your room. Allow about 45 minutes, with two people. It has only been tested with
recorded and simulated cameras so far, so this is the first real test: **note what goes wrong rather
than trying to make it pass.**

**Date:** ____________  **Camera:** ____________  **Height:** ______ m  **Light:** ____________

## Before

- [ ] `./start.sh` ends with "MindSpeakAI is running"
- [ ] **Check**: every line is ticked, head and feet are in the picture
- [ ] Everyone in the room has agreed, and is listed under **People**
- [ ] On **Monitor**, open **Validation details**, then press **Start monitoring**

## One person

"Expected" is what recorded footage showed. The last column says how sure to be of it.

| # | Do this | Expected on Monitor | Seen? | How well it did on recordings |
|---|---|---|---|---|
| 1 | Leave the room for a minute | *Empty* about 5 seconds after you left | ☐ | Well |
| 2 | Walk in | Someone is in view within a few seconds | ☐ | Well |
| 3 | Stand still for 20 seconds | *Standing* | ☐ | Well |
| 4 | Walk about for 20 seconds | *Walking* | ☐ | Well |
| 5 | Sit on the sofa for 30 seconds | *Sitting* | ☐ | Fair: right in 53% and 80% of the frames of two clips |
| 6 | Sit at the table, legs hidden | *Sitting* | ☐ | Not known |
| 7 | Lie on the sofa for 30 seconds | *Lying* | ☐ | **Uneven**: right in one clip, shown as sitting in the other |
| 8 | Lie under a blanket | *Lying* | ☐ | Not known, probably poor |
| 9 | Bend down and hold for 3 seconds, 3 times | *Bending* | ☐ | **Poor**: mostly missed |
| 10 | Walk behind the sofa and out again | Still one person, room stays occupied | ☐ | Fair: may be given a new number |
| 11 | Leave | *Empty* about 5 seconds later | ☐ | Well |

## Two people

| # | Do this | Expected | Seen? |
|---|---|---|---|
| 12 | Both walk in | 2 people in view | ☐ |
| 13 | Sit side by side | Both *sitting* | ☐ |
| 14 | Cross paths twice | 2 people again once apart. Names may be held back for a while; **a name must never move to the other person** | ☐ |
| 15 | With faces enrolled: one leaves, and the other comes in through the same door | The name doesn't pass to whoever came in | ☐ |
| 16 | One leaves, the other stays | Room stays *occupied* | ☐ |
| 17 | With faces enrolled: one leaves for 10 seconds, comes back and faces the camera | *Left*, then named again within a few seconds, *visit 2* | ☐ |

**If a name lands on the wrong person, write down the time.** It matters most of all. One case can't
be told apart: someone takes another's place within 2 or 3 seconds, or takes their seat within 5,
and never shows their face.

## When things go wrong

| # | Do this | Expected | Seen? |
|---|---|---|---|
| 18 | Unplug the webcam for 10 seconds, then plug it in | "The camera was disconnected", then it carries on by itself. The time in between isn't counted. (A built-in camera can't be unplugged: skip this) | ☐ |
| 19 | Press **Pause**, wait 10 seconds, **Resume** | Nothing is analysed while paused | ☐ |
| 20 | Reload the page while monitoring | The camera is off until you press Start; the history is still there | ☐ |
| 21 | Press Ctrl+C in the terminal, then `./start.sh` again | The history is still there, and nothing is counted twice | ☐ |
| 22 | Turn off the Wi-Fi and monitor for a minute | It works as before | ☐ |

## An hour of normal life

- [ ] Leave it monitoring for an hour while you use the room, with the tab in front
- [ ] Note when you really came and went, and compare it with the history

| Time | What really happened | What the history says |
|---|---|---|
|  |  |  |
|  |  |  |
|  |  |  |

## After

- [ ] **Validation details → Download log** (numbers only, no pictures)
- [ ] **Check → Download the report**
- [ ] Keep both files with this sheet
