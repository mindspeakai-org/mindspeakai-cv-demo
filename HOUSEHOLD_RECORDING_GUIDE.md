# Household Recording Guide

This guide explains how to collect useful, private home video footage for training and testing
MindSpeakAI. You do not need any technical background.

**Recording for the first time?** Follow [PILOT_QUICKSTART.md](PILOT_QUICKSTART.md) and
[PILOT_DATA_COLLECTION_PLAN.md](PILOT_DATA_COLLECTION_PLAN.md) instead: they say what to record, in
which order. This guide is for going further.

**Everything stays local.** Videos are stored only on your own computer in `backend/data/household/`
and are never uploaded to the cloud.

---

## Before you start

1. **Get explicit permission (consent)** from every person who will appear in a recording.
   Anyone who does not want to be recorded should stay out of the room while filming.
2. **Place the camera like the real monitoring camera:**
   - Put it at normal room height (eye level, chest height, or high corner where you plan to
     mount it).
   - Keep it **completely still** (lean it on a shelf or tripod; avoid holding it in your hand).
   - Avoid bright windows or lamps pointing directly behind the person.
3. **Check the framing:**
   - Aim to fit the full body (head to feet) when possible.
   - For seated-at-table or lying-under-blanket clips, use the normal room view — hidden legs
     and blankets are exactly what we need the system to learn.
4. **Use a phone if easier:**
   - Film with the phone's own camera app, copy the videos to the computer, and use **Upload
     video** on **Collect**. Or stop the program and run `./start.sh --phone`, scan the code with
     your phone, and open **Collect** there.

---

## Quick 7-step workflow

1. Open the dashboard and go to **Collect → Rooms**. Add each room you will record (for example
   *Living room*, *Bedroom*, *Kitchen*).
2. Go to **People** and add each consenting participant.
3. On **Collect → Guided recording**, pick a scenario, enter the participant, room, lighting,
   and tick **Everyone in view agrees to this recording**.
4. Press **Start guided recording**. Wait through the 5-second countdown, perform the action,
   and keep going until the beep sounds.
5. Check the quality feedback shown after saving. If the framing or lighting was wrong, delete the
   clip and record it again.
6. Aim for **at least 3–5 clips per scenario** across different rooms, clothes, and lighting
   (daylight and evening lamp).
7. Go to **Annotate** to review clips and label what happened.

---

## First recording checklist (fastest way to help accuracy)

Record these **critical gaps first** (about 15 minutes per person):

- [ ] **Lying under a blanket** — on a bed or sofa, half-covered then mostly covered (30 s × 5)
- [ ] **Lying on a bed** — back, side, and front without a blanket (30 s × 4)
- [ ] **Lying on a sofa** — full sofa length visible (25 s × 4)
- [ ] **Bending forward** — side view, 4–5 slow bends (20 s × 4)
- [ ] **Picking up an object** — bend, pick up light object, stand up (20 s × 4)
- [ ] **Sitting at a dining table** — legs hidden under the table (25 s × 4)
- [ ] **Walking slowly** — across, toward, and away from camera (20 s × 4)
- [ ] **Taking one or two steps** — stand 3 s, take 1–2 steps, stop 3 s (20 s × 4)
- [ ] **Low-light conditions** — dim evening lamp: walk, sit, stand, lie down (30 s × 4)
- [ ] **Empty rooms** — nobody inside (30 s × 4)
- [ ] **Clothes hanging on doors** — coat or dressing gown on a door, empty room (25 s × 3)

Once you have those, complete the remaining scenarios on the **Collect** page (standing still,
chair, sofa, normal walking, sit↔stand transitions, walking behind furniture, entering/leaving,
two people crossing).

---

## Tips for good labels (on the Annotate page)

- Use **Space** to play/pause, **← / →** to step frame by frame, **I / O** to set start and end,
  and keys **1–8** to pick a label.
- Only label moments that are **clearly** one posture. For short in-between transitions (e.g.,
  halfway between sitting and standing), use **unknown** or tick **Uncertain / unobservable**.
- AI suggestions are **only helpers**: check them carefully before clicking **Confirm**.
- Test on another occasion: record it another day with **Use for: Testing**. The program refuses to
  put one session in both. The result is then about these people, not about anyone else.

---

## Privacy & deletion

- If someone withdraws consent, click **Delete** on their recordings in **Collect → Coverage &
  dataset** (or delete the person on **People**).
- Deleting removes the video file, derived features, annotations, and metadata.
- Any previously trained posture model that learned from the deleted person or recording is
  automatically flagged so you can roll back or retrain from the remaining dataset.
