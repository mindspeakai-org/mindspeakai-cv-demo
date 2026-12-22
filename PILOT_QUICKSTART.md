# Pilot quickstart

How to run MindSpeakAI in your own room, from starting it to reading its history. No technical
background needed beyond opening a terminal.

Everything stays on your computer. Recordings are kept in `backend/data/`; monitoring keeps times
and postures, never pictures.

## Before the first time

| You need | Why |
|---|---|
| Chrome or Edge | To open the dashboard |
| A webcam, or a phone | Whatever filmed the training clips should also do the monitoring, from the same place |
| 10 GB free on the disk | The program refuses recordings when less than 2 GB is left. **On Windows, look at drive C:**, not at what the Linux terminal says |
| Internet, the first time only | To fetch packages and models. After that it works offline |
| Everyone's agreement | Anyone who hasn't agreed stays out of the room while the camera is on |

## 1. Start it

In a terminal, in the project's folder:

```sh
./start.sh
```

It installs what is missing, checks the computer, and ends with **MindSpeakAI is running**. If
something is wrong it is marked **PROBLEM** with what to do about it. Leave this window open.

Open <http://localhost:3000> in Chrome or Edge.

## 2. Check the camera

Open **Check** (<http://localhost:3000/check>) and allow the camera.

- Stand where people will be. Your head and your feet should both be in the picture.
- Every line should be ticked. If the light or the picture is a problem, it says what to change.

## 3. Set up the room and the people

1. **Collect → Rooms**: name the room (*Living room*) and where the camera is (*shelf*), then
   **Add room**.
2. **People**: type a name, tick **They agree to being recorded**, then **Add person**. Do this
   for everyone who will be filmed.
3. Optional: press **Enrol face** beside each person if monitoring should say who is who. It asks for
   the front of the face, each side, and the chin up and down. Without it people are followed as
   *Person #1*, *Person #2*.

## 4. Record

On **Collect → Guided recording**:

1. Choose a scenario on the left. It says what to do and where the camera goes.
2. Choose the **Participant**, the **Room**, and the **Lighting**.
3. Leave **Use for** on **Training**, except in your test session.
4. Tick **Everyone in view agrees to this recording**.
5. Press **Start guided recording**. You have 5 seconds to get into place; go on until the beep.

What to record, how many times and in which order is in
[PILOT_DATA_COLLECTION_PLAN.md](PILOT_DATA_COLLECTION_PLAN.md).

**Filming with a phone?** Use its own camera app, copy the videos to the computer, and use
**Upload video** on the same page. Clips can be up to 10 minutes long.

## 5. Label

Press **Label this recording** after saving, or open **Annotate**.

1. Press **Generate AI suggestions**, then check each one: **Confirm** it if it is right, or enter
   the right label yourself. Suggestions count for nothing until you confirm them.
2. To enter one yourself: play to where a posture starts and press **I**, play to where it ends and
   press **O**, press **1** to **8** for the label, then **Save interval**.
3. Leave out moments you can't decide.

## 6. Train, test and use your own model

On **Train**, under **Household posture model**:

1. **Train posture model**. It needs two people, and at least 10 seconds each of two of sitting,
   standing and lying.
2. **Test** scores it on the clips you kept back with **Use for: Testing**, next to the model that
   came with the program.
3. **Activate** appears only if the model passed its checks. **Roll back to the previous one**
   undoes it.

You don't need your own model to start: monitoring uses the one that came with the program.

## 7. Monitor

On **Monitor**, press **Start monitoring**. The line at the top always says whether anything is being
analysed. **Pause** and **Stop** both stop it. Keep the tab in front: browsers slow down hidden tabs.

**Who is present**, on the right, shows who is here and who came and went. Names come from faces, so
face the camera for a few seconds when you walk in. When people cross, names disappear until each face
is seen again. To try this out, follow the
[10-minute demonstration](PHASE_9B.md#demonstration-10-minutes).

The history is lower on the same page: who was there, in which posture, for how long, and when the
room was empty. If a name is wrong, correct it there; the times move to the right person.

Then go through [PILOT_TEST_CHECKLIST.md](PILOT_TEST_CHECKLIST.md).

## 8. Stop it

Press **Ctrl+C** in the terminal. Everything recorded is kept. Start it again with `./start.sh`.

## When something goes wrong

| What you see | What to do |
|---|---|
| A line marked **PROBLEM** when starting | Do what the line says, then start again. Your data has not been touched |
| "MindSpeakAI is already running" | Open <http://localhost:3000>, or press Ctrl+C in the other window |
| "Another program is using port…" | Close that program. The message gives the command that names it |
| The page asks for the camera and nothing happens | Click the camera icon in the address bar and allow it. Close Zoom, Teams or the Camera app |
| "The camera was disconnected" | Plug it back in. Monitoring carries on by itself |
| "Reconnecting to the backend…" | Wait: the program restarts the part that stopped. If it takes over a minute, press Ctrl+C and start again |
| "This computer's disk is almost full" | Free space, on drive C: if you use Windows |
| Anything else | **Check → Download the report**, and send that file. It has no pictures, faces, names or folders |

## A phone's own browser, instead of a webcam

```sh
./start.sh --phone
```

It shows a code to scan. On Windows it first prints two commands to run once in an administrator
window, because phones can't otherwise reach it. If that is too much, film with the phone's camera
app and upload the videos (step 4).

## Deleting

- One recording: **Collect → Coverage & dataset → Delete**.
- A person, with every recording they are in, their labels, their face and their history:
  **People → Delete**. Others in the same videos lose those videos too.
- A model that learned from deleted footage can't unlearn it. It is marked **data deleted** on
  **Train**: train again, or roll back.
