# Following the people in a room

The second step towards a system that understands a home, built on the first
([PERCEPTION.md](PERCEPTION.md)). From the same detections it now follows each person from frame to
frame and works out:

- how many people are in the room, and whether it is occupied, empty, uncertain, paused or not
  being watched;
- who each person is, when their enrolled face says so or the owner does;
- where each person is, and whether they are sitting, standing, walking or lying down;
- for how long, with time counted only while the camera was actually watching;
- when someone came into view or left, and, with a doorway drawn, came in or went out;
- what happened during each monitoring session, kept as history that the owner can correct;
- and which of all that is uncertain or unknown.

This page explains how it works, why it was built this way, what is stored, how well and how fast
it works, and what it gets wrong. [PLAN.md](PLAN.md) (Phase 8) lists what is done and what is
next. Results are labelled: **measured** on real footage, **simulated** with scripted boxes and
faces, or **not tested**.

## How it works

```mermaid
flowchart TB
  subgraph browser[Browser: Monitor page]
    camera[Camera or video] --> frame[1280 px JPEG + time,<br/>one at a time]
    dashboard[Boxes, track numbers, names, postures,<br/>skeletons, people cards, timeline, today]
  end
  subgraph backend[Backend: monitor.py, history.py]
    socket[WS /monitor] --> worker
    rest[REST /monitor/...<br/>history, summaries, corrections] --> store
    store[(SQLite: sessions, segments,<br/>posture and room intervals, events)]
  end
  subgraph pipeline[Pipeline]
    worker[Worker thread, one frame at a time] --> scene[scene.py: one detector pass<br/>people, objects, pets + weak person boxes]
    scene --> track[tracking.py: ByteTrack-style tracker]
    track --> room[room.py: one Room per session]
    room --> pose[pose.py: body points for<br/>people due one]
    room --> faces[faces.py: faces for<br/>people due a look]
    pose --> posture[posture.py: posture rules,<br/>movement, smoothing]
  end
  frame --> socket
  room -- "records, events" --> store
  room -- "observation + room + tracks + events" --> dashboard
  rest --- dashboard
```

1. **One detector pass, as before.** `scene.py` finds people, objects and pets exactly as it did;
   what the dashboard is sent is unchanged. It also keeps person boxes between 0.1 and the
   reporting threshold (0.35) aside, for the tracker only (`weak_people`).
2. **The tracker** (`tracking.py`) gives each person a number for this camera and session and keeps
   it from frame to frame, through missed detections, people crossing and short disappearances.
3. **A `Room`** (`room.py`), one per monitoring session, keeps everything known about each
   followed person: their **segment** (a stretch believed to be one person, which identity belongs
   to), their posture and how long it has lasted, their face evidence, and the room's state. It
   decides who gets a pose or a face check on each frame, so the expensive models run only when
   needed.
4. **Body points** (`pose.py`) come from MediaPipe's pose landmarker run on each person's own box,
   and give a posture (`posture.py`), smoothed over time.
5. **Faces** (`faces.py`, as Live already uses) are matched against the enrolled household,
   cautiously and over several looks, and only for segments whose continuity is trusted.
6. **What happened is stored** (`history.py`): sessions, segments, posture intervals, the room's
   intervals and events. Nothing about the picture is stored.
7. **The dashboard** draws everyone with a stable colour and number, their name and posture, and
   shows the room, the people, a timeline, the session history and today's totals.

Everything is timed by the frames' own times, never by counting frames: from a camera, the time
the browser took the frame; from a video, its place in the video. Paused or lost coverage counts
for nothing.

| Repository | Its part | Main files |
|---|---|---|
| `pipeline/` | Tracking, poses, postures, the room, and their evaluation | `src/cvpipeline/tracking.py`, `pose.py`, `posture.py`, `room.py`, `scene.py` (weak boxes), `evaluation/human.py`, `evaluation/human_speed.py` |
| `backend/` | The session for each connection, history, names, corrections, summaries | `src/demo_api/monitor.py`, `history.py`, `app.py`, `scripts/monitor_soak.py` |
| `frontend/` | The Monitor page's people, timeline, history and daily overview | `src/app/monitor/`, `src/lib/use-monitor.ts`, `src/lib/scene.ts`, `src/lib/human.ts`, `src/components/` |

## Tracking

### Choosing a tracker

| | How it associates | Licence | Fit |
|---|---|---|---|
| SORT | Kalman filter + Hungarian on IoU, confident boxes only | GPL-3.0 (reference code) | Loses people as soon as the detector's confidence drops, which is exactly when someone is half hidden behind furniture |
| **ByteTrack** | SORT, plus a second pass that matches low-confidence boxes to existing tracks | MIT (paper and code) | **Chosen.** Low-confidence boxes are what a partly hidden person produces; the detector already makes them |
| OC-SORT | ByteTrack-like, corrects the motion model after an occlusion | MIT | Helps with fast, non-linear motion over long gaps; people at home mostly sit or walk slowly |
| BoT-SORT | ByteTrack + camera-motion compensation + appearance (re-ID) features | MIT; re-ID weights vary | A re-ID network per person per frame would cost more than the detector; deferred with appearance-based recovery (P2) |
| Ultralytics' trackers | ByteTrack/BoT-SORT inside Ultralytics | AGPL-3.0, needs PyTorch | Rejected, as was its detector |

The tracker is written here (about 250 lines, NumPy and SciPy's Hungarian solver), following the
ByteTrack paper rather than copying code. No PyTorch, no Ultralytics, nothing new installed: SciPy
was already installed with scikit-learn, and the pipeline now declares it, since the tracker
imports it directly.

### How it works

- **State**: a Kalman filter on the box's centre, width and height. The noise grows with the time
  since the last frame, so uneven frame rates, dropped frames and slow inference are handled by
  time, not frame counts.
- **First pass**: boxes at or above 0.35 against followed and briefly lost tracks, by IoU (at
  least 0.2), with the Hungarian algorithm.
- **Second pass**: weak boxes (0.1 to 0.35) against tracks still unmatched that were followed
  until now, at a stricter IoU (0.5). A weak box never starts a track.
- **New tracks** start from unmatched confident boxes, largest first, unless at least 70% of the
  box lies inside someone already followed (a detector often boxes a person's upper half as a
  second person).
- **Lifecycle**: *tentative* until seen in 3 frames, then *confirmed*; *lost* when not seen,
  with a predicted box whose speed fades within about a second; *ended* after 5 seconds of watched
  time lost (a pause doesn't age it), or a tentative track missed once. Ended tracks never come
  back, and track numbers are never reused within a session.
- **Observed or predicted**: every track says whether its box was seen in this frame
  (`observed: true`) or predicted (`observed: false`, drawn dashed on the dashboard).
- **Interruptions**: a pause, lost camera or a long gap without frames stops the clock; after one,
  tracks resume only if the person is still where they were (below).

A track number is temporary: it belongs to one camera and one session, and is never evidence of
who someone is.

### What the earlier research's tracking taught

The earlier home-monitoring research (T1) used Ultralytics' ByteTrack. Its evaluation found the
same failure modes this design addresses: two people's boxes merging when one passes in front of
the other, a person's track number changing when they reappear after more than a second behind
someone, and seated people's confidence dropping below the reporting threshold. T1's answer was
track segments (below), which are kept.

## The room's state (occupancy)

| State | When |
|---|---|
| `occupied` | Anyone confirmed is followed, even out of sight for a moment |
| `empty` | Nobody is followed any more. Dated from when the last person was last seen |
| `uncertain` | At the start of watching, until 5 seconds pass with nobody tentative; something may be there |
| `paused` | The page paused monitoring |
| `unavailable` | The camera was lost, or frames stopped coming for 3 seconds |

- A single missed detection doesn't empty the room: a lost track stays followed for 5 seconds of
  watched time, so that is the grace period. The empty state is then backdated to the last
  sighting, so the occupied interval doesn't include the wait.
- Someone leaving while another stays keeps the room occupied: occupancy is "anyone followed".
- A wrong box in one frame never occupies an empty room: only confirmed tracks (3 sightings) count.
- Pausing or losing the camera ends coverage at once: the room's interval ends at the last frame,
  every posture interval ends, and the gap is recorded. After it, people who are still where they
  were carry on (same track, new posture interval). Anyone whose box now overlaps where they were
  by less than 0.5 IoU starts a new segment (`moved_during_gap`), and so does anyone who was not
  sitting or lying there, if the gap was over 2 seconds (`was_away`, since Phase 9A.4). After a gap
  over 30 seconds everyone starts afresh.
- Watching begins with the first frame analysed after the models load. The first frame of a
  backend's life waits seconds for them; it is answered with what was found, without people
  being followed (no `session_id` or `tracks` in that reply), or every first session would begin
  with a gap.
- People on a TV are not counted: the detector's existing TV filter (and its tests) is unchanged,
  and the tracker only ever sees what it lets through.
- Reported each frame: the state and since when, people detected (`visible`), confirmed and in
  view (`followed`), briefly missing, tentative, left this session, how long occupied, when anyone
  was last seen, the time actually covered, and the number of coverage gaps (each pause, lost
  camera or stall counts as one, live and in the daily totals).

The rules adapt T1's `presence.py` (the 5-second grace and the 3-second live gap, and
"unavailable" meaning a missing camera rather than an empty room). They count confirmed tracks
instead of detections.

## Body points

### Choosing a pose model

| Model | Points | Multi-person | CPU per person here | Licence | Verdict |
|---|---|---|---|---|---|
| **MediaPipe Pose Landmarker, full** | 33 (BlazePose) | One per call; run on each person's box | 30 to 40 ms a call (below) | Apache-2.0 (code and model card) | **Chosen** |
| MediaPipe Pose Landmarker, lite | 33 | the same | not measured | Apache-2.0 | Not used: the full model is fast enough with scheduling, and the lite one is documented as less accurate |
| MoveNet Lightning / Thunder | 17 (COCO) | MultiPose variant, 256 px whole frame | not adopted | Apache-2.0 | 17 points don't match the 33 the activity, style and mimic models use; a TFLite runtime besides MediaPipe's |
| RTMPose (MMPose) | 17 / 26 / 133 | Top-down, from person boxes | not adopted | Apache-2.0 code; weights trained on datasets with research-only terms | New runtime (ONNX Runtime or PyTorch), different points, unclear weight terms |
| Ultralytics YOLO-pose (T1) | 17 | Whole frame | not adopted | AGPL-3.0 | Licence, and PyTorch |

MediaPipe is already a dependency (recording, Live and the activity models use its 33 points), so
postures and any later per-person activity model read the same points.

### How it is run

- **On the person's own box**, widened by 15% each side, never the whole frame: the detector has
  already found everyone, so each person's crop holds one body, and the points are mapped back to
  frame pixels.
- **One landmarker per followed person** (at most 4 at once, about 55 MB each), in video mode so
  each follows its own person smoothly. A person who leaves frees theirs, which is reset before
  anyone else gets it.
- **Belongs to them**: a pose is kept only if most of its points lie in that person's (enlarged)
  box and its torso lies on nobody else; otherwise it is dropped and the landmarker reset.
- **Scheduled, not every frame**: every 0.2 s while a posture is changing or someone moves, every
  0.5 s once it has settled, at once if the box changes height by 15%, and at most 2 people a frame.
  A pose older than 2 s says nothing.
- **People under 48 pixels tall** get no pose: their points are noise.
- **Unavailable is explicit**: each track has `pose.available`, false for someone out of sight
  (whose last pose would be where they were, not where they are); points are sent only when the
  dashboard asks for skeletons (`{"options": {"skeleton": true}}`), as 33 `[x, y, visibility]`.

## Postures

Five states, for each person separately: `sitting`, `standing`, `walking`, `lying`, `unknown`.

### Rules

From BlazePose's shoulders, hips, knees and ankles, and the person's box and movement:

- **The torso's angle** decides upright or flat. Upright (cosine above 0.7 to vertical): the legs
  are read. Flat (below 0.5) and either the box is 1.25 times wider than tall or the hips are on a
  bed or sofa: **lying**. In between, or a torso too foreshortened to measure: unknown.
- **A leg counts only with its knee and ankle both visible**, as T1 found after its errors with
  people under covers: a knee guessed from a blanket looks like a bent leg.
- **Sitting**: a thigh close to level, or shortened towards the camera with its shin showing (the
  knee drops less than 0.6 of the thigh's length below the hip), or knees raised above the hips.
  **Standing**: thighs and shins near vertical, the knee well below the hip.
- **Hidden lower legs** (behind a table, under a blanket): upright and the hips resting in a
  chair, sofa or bed found by the detector (inside its box, below its top 20%): sitting. Knees
  visible far below the hips with no ankles: unknown, not guessed.
- **Walking** is standing plus movement: the box's bottom centre moving at least 0.25 body heights
  a second over the last second starts it; below 0.12 ends it. The speed is relative to body height,
  so near and far people are treated alike.
- **The camera moving** is not walking: the picture's own shift (phase correlation on a small grey
  copy) is subtracted from each person's movement.
- **Furniture** helps only as context (hips resting on a seat or bed), never by itself.
- **Box shape alone is never enough**: a wide box alone does not make anyone lie down.

### Smoothing

- A new posture must hold for 0.6 s and 2 poses before it is taken, and then starts from when it
  was first seen, so durations are not cut short.
- Unclear poses (people turning, bending, partly hidden) keep the last posture while the person's
  box keeps its height (within 25%) and position (within 0.3 heights); otherwise the posture
  becomes `unknown` after 3 s.
- After a pause or a lost camera, someone back in the same place and shape keeps the posture they
  had (the same test of height and position), in a new interval starting when watching resumed.
  Anyone else starts again from `unknown`. Without this, someone sitting quietly whose legs the
  pose reader couldn't see lost their sitting after every pause (found with scenario D below).
- Each person has their own filter; nobody's posture depends on anyone else's.

The rules follow T1's `posture.py` and its sitting-time research (stage 2), adapted from 17 COCO
points to 33 BlazePose points and extended to standing, walking and lying. T1 only told sitting
from "unclear". Its documented failures informed the rules above: people lying under covers read
as sitting, seated people with hidden legs, and boxes reaching the bottom of the picture. No
threshold was tuned on the evaluation footage below.

## Identity

### Four kinds of "who"

| | What it is | Where it comes from |
|---|---|---|
| Track number | Temporary, this camera and session | The tracker |
| Segment | A stretch of one track believed to be one person | The room |
| Enrolled person | Someone in the household registry (`people` table), with consent | The owner, as before |
| How the segment got its person | `face` (recognised) or `manual` (the owner) | The room or the owner |

A segment's identity has a status: `unidentified` (not enough evidence yet), `recognised` (by
face), `assigned` (by the owner), `cleared` (the owner said: nobody in particular), `unknown` (a
face seen often that matches nobody: a visitor), `ambiguous` (faces of two people, or of someone
already in view), `suspended` (overlapping someone, so faces aren't trusted).

### Faces, cautiously

Phase 9B made this work across a room; what was measured is in [PHASE_9B.md](PHASE_9B.md).

- The existing face reader (YuNet to find faces, SFace to compare, as Live uses) looks at people
  due a look: every 0.5 s until a segment is named, every 2 s after, to notice a mistake. It looks
  only in the top of each person's box, for faces from 24 pixels wide.
- A face is someone's only if it lies in the top 60% of their box (unless lying), in nobody else's
  box, and near their pose's nose.
- **One look never names anyone.** 3 looks must agree, with no rival seen twice; or the average of at
  least 3 looks matches someone, and no single look matched anyone else. 2 looks each at two
  people: ambiguous. 3 clear looks unlike everyone: a visitor (`unknown`), whose face is never kept.
  A look that is neither like nor unlike counts for nothing by itself.
- **Clothes only ever say "probably".** Just after a crossing or up to 5 s out of sight, someone
  dressed clearly most like the person lost is shown as `likely` until a face says who they are. It
  is never saved, and never names a segment.
- **A recognised segment changing its mind**: 3 of the last 6 looks at someone else end the segment
  at the first of them, and a new one starts.
- **Nobody is two people at once**: a face naming someone already given to another person in view
  makes the segment ambiguous; naming someone whose earlier segment overlaps this one in time
  splits it, so only the time after can be them.
- **Movement never names anyone.** Style recognition is not used here.
- Unknown visitors are never enrolled and no face measurement of anyone is stored by monitoring.

### Segments: never handing one person's time to another

A segment ends, and a new one begins, whenever continuity becomes uncertain:

| Cause | `ended_by` |
|---|---|
| Two people's boxes overlap (IoU 0.35). The time overlapping is its own segment, marked unreliable, which faces never name. Someone out of sight for a moment counts where they are thought to be, so two people merged into one box are still overlapping | `crowded` |
| They part again (IoU below 0.2 with everyone) | `separated` |
| Someone vanishes beside another person for over 0.5 s: the one beside them is uncertain from the moment they vanished, and they are when seen again. "Beside" is where they were last seen, or where the tracker expects them (Phase 9A.4) | `beside_hidden`, `was_hidden` |
| Someone was out of sight, or not watched, for over 2 s. If they were sitting or lying and are found there, they were only missed and keep their name; anyone else may have left, and this may be someone new (Phase 9A.4) | `was_away` |
| Someone named by their face comes back after 0.5 s or more, and the next looks at their face, at least three taken together, are unlike everyone enrolled. The name ends when they came back, not when it was noticed (Phase 9A.4) | `not_recognised` |
| Someone appears beside another (a quarter of the smaller box shared): the other may have been hiding them | `appeared_beside` |
| Someone moved while the camera was off: whoever they were ends when last seen, and the new segment begins when they are seen again | `moved_during_gap` |
| Faces say the segment has become someone else | `identity_conflict`, `identity_overlap` |
| The person left, coverage ended for good, or monitoring stopped | `left_view`, `coverage`, `stopped` |

Identity evidence stays with the segment it was seen in. A new segment starts unidentified (or
suspended) and needs its own evidence, so a tracking mix-up can only ever mislabel the short
segment after it, never a person's history. **What this can't catch:** someone who takes a named
person's place within 2 seconds (3 if the pictures stall), or their seat within 5, and never shows
their face; and a name the
owner gave by hand, which faces never overrule. A segment begun for any reason while its person
still overlaps someone is unreliable too, whatever the reason was.

### The owner's corrections

`PUT /monitor/segments/{id}/person` with `{"person_id": 3}` assigns or corrects, `null` clears
("nobody in particular"). It works on a segment being followed now and on any stored one. An
assignment that would make one person two people on the same camera at the same time is refused
(409). Every change is an event (`identity_assigned`, `identity_corrected`, `identity_cleared`).
Totals are always computed from intervals and the segment's current person, so a correction
moves the time at once, in every summary, and after a restart.

## Durations

- **Intervals, not counters.** Each posture held by a segment is an interval with a start and an
  end in frame time. Current and daily totals are sums of intervals, so nothing is counted twice
  and nothing goes negative.
- **Starts are backdated** to when the posture was first seen (the smoothing delay is not lost);
  intervals end at the last frame the person was seen in.
- **Gaps count for nothing.** A pause, lost camera or 3 seconds without frames ends every interval
  at the last frame before it. After a 10-second pause, a person still sitting has two sitting
  intervals with 10 seconds between them, not one 10 seconds longer.
- **Missed frames are bridged** up to 2 seconds while the person's track is followed: their interval
  continues. After that it ends where they were last seen.
- **Recorded videos** use the video's own clock, so a video's times say where in the video, not
  when. Videos going back (sought or looped) start a new session. Video sessions are kept apart
  and never count towards the household's days.
- **Days** are local days in the browser's time zone (`/monitor/summary?date=&tz=`), cutting
  intervals at midnight, so an evening sit that runs past midnight counts in both days.
- **Unidentified time** is kept, under segments with no person, and shown as "Unidentified people".
- **Live totals** include what is going on now (`Room.ongoing()`), so today's figures don't lag
  behind the dashboard; open intervals are saved every 10 seconds.

## Arrivals and departures

| Event | Means |
|---|---|
| `person_observed` | A new confirmed track: someone became visible. Not necessarily an arrival |
| `person_left` | A track ended: someone is no longer seen (`left_view`), or coverage stopped |
| `person_entered` / `person_exited` | Experimental. With a doorway drawn, someone first seen in it who then walks into the room within 15 s; someone last seen in it after being in the room |
| `room_occupied` / `room_empty` | The room's state changed |
| `coverage_started` / `coverage_ended` | Watching began or stopped (`paused`, `disconnected`, `no_frames`, `stopped`) |
| `posture_changed` | A person's posture changed to a known one |
| `identity_*` | Recognised, assigned, corrected, cleared, or suspended (a segment with a person ended because continuity became uncertain) |
| `monitoring_started` / `monitoring_stopped` | The session began or ended |

People already in view when coverage starts (within 0.5 s) or in the doorway then did not arrive.
Someone vanishing behind furniture keeps their track for 5 s; someone reappearing beside another
starts a new, uncertain segment but no arrival. A reconnection starts a new session, so it shows
"monitoring started" and people observed, never arrivals. **Doorway events are experimental**: they
follow T1's `arrivals.py` (a doorway as fractions of the picture, 25% overlap) but have only been
tested in simulation.

## What is stored

SQLite, in the backend's existing database, created on start (`CREATE TABLE IF NOT EXISTS`), so
existing installations gain the tables without a migration step.

| Table | One row per | Holds |
|---|---|---|
| `monitor_sessions` | Connection (or video restart) | camera, source (`camera` or `video`), first, last and end frame time |
| `monitor_segments` | Segment | track number, start, end, reliable, person, how they were named, status, why it ended |
| `monitor_postures` | Posture interval | segment, posture, start, end |
| `monitor_room` | Room interval | session, state, start, end |
| `monitor_events` | Event | session, kind, time, track, segment, person, previous person, detail (never a name or face) |
| `monitor_doorways` | Camera with a doorway | the doorway's box as fractions |

- **Raw intervals are the truth**; summaries are always computed from them.
- **Exactly once**: every record has an id made by the room and is upserted, so saving it again
  after a retry or a reconnection changes nothing. A segment's end and person, an interval's end
  are the only things that change.
- **All or nothing**: each save is one transaction. If the database refuses (locked disk), records
  wait and are saved with the next; a record it rejects outright is dropped alone, with a log line.
- **After a crash**: on start, sessions and segments left open are closed at the last time saved
  (checkpoints every 10 s, so at most that is lost).
- **Deleting**: `DELETE /monitor/history` (everything but the session being watched),
  `DELETE /monitor/sessions/{id}`, and sessions untouched for 30 days on start. Deleting a person
  deletes every segment they were given, its intervals and events (cascade), and anyone in view
  who was them carries on as nobody in particular.
- **Not stored**: frames, video, faces or face measurements, body points, or names (only person
  numbers, resolved when read).
- **Writes**: about one transaction per event and one checkpoint every 10 s while watching (numbers
  below), never one per frame.

## API

All owner only. Contributors are refused (403), as `tests/test_hosted.py` checks for every route.

| Route | Does |
|---|---|
| `WS /monitor` | As before, plus `session_id`, `room`, `tracks`, `events` and more `metrics` in each observation (not in the reply to a frame that waited for the models to load); `{"options": {"skeleton": true}}` to get points; status replies give `occupancy` |
| `GET /monitor` | As before, plus the live `session_id`, `room`, `tracks`, and `human` (pose and face readers loaded) |
| `GET /monitor/sessions?source=&limit=` | Sessions, newest first, with `live` |
| `GET /monitor/sessions/{id}` | One session: segments with seconds by posture, events (last 500), room intervals |
| `DELETE /monitor/sessions/{id}` | Delete one (409 while being watched) |
| `DELETE /monitor/history` | Delete all but the live one |
| `PUT /monitor/segments/{id}/person` | Assign, correct or clear who a segment was (404, 409) |
| `GET /monitor/presence` | Who has been here in the session being watched, whether they still are, and the latest arrivals and departures. `null` when nothing is watched |
| `GET /people/{id}/memory?source=` | What is remembered of someone, from `camera` or `video`: first and last seen, visits, seconds in each posture, what they did (how often, for how long, with which hand), sessions |
| `GET /monitor/summary?date=&tz=` | One local day: each person's (and unidentified people's) seconds in each posture, observed time, and the room's time in each state, coverage and gaps |
| `GET`, `PUT`, `DELETE /monitor/doorway` | The experimental doorway, per camera |

A track in an observation:

```json
{
  "track_id": 4,
  "segment_id": "9c1f…",
  "state": "confirmed",
  "observed": true,
  "bbox": [120, 80, 300, 420],
  "confidence": 0.94,
  "crowded": false,
  "identity": {
    "person_id": 2, "name": "Sam", "source": "face", "status": "recognised",
    "confidence": 0.93, "alike": 0.56, "face_seen": 1766102399000, "likely": null
  },
  "posture": {"state": "sitting", "since": 1766102275000, "seconds": 125.0},
  "observed_seconds": 310.4,
  "first_seen": 1766102100000,
  "pose": {"available": true}
}
```

The Python side is `cvpipeline.room` (`Room._view`) with names added in `demo_api.monitor`; the
TypeScript side is `frontend/src/lib/scene.ts`. Points go out only with skeletons turned on, which
keeps each reply small (sizes below).

## The Monitor page

The same page, with more on it. Everything shown comes from the backend: live observations over
the socket, and history and totals from the REST routes.

- **The picture**: each followed person's box in a colour of their own (the same track number keeps
  its colour), labelled with their number, name and posture with its duration, and optionally the
  detector's confidence. A predicted box (person out of sight for a moment) is dashed and faded.
  Skeletons are drawn from the 33 points when turned on, and are only then sent. People found but
  not yet confirmed, objects and pets keep their plain boxes. Toggles: track labels, names,
  posture, skeletons, confidence, people, objects, pets.
- **The room**: occupancy in words ("Occupied", "Empty", "Not sure", "Paused", "Can't tell"),
  with a line saying what that means, and since when, people visible, household members
  recognised, unknown people, time watched, coverage gaps and whether face recognition is on. The health panel adds tracking,
  pose and face times beside the detector's, averaged over the last 30 answers, since pose and
  faces are read for a few frames only.
- **People here**: a card for each person: name or "Person #4", posture and for how long, time
  observed, how they were named, and today's totals for named people. Assign, correct or clear
  ("Nobody in particular") from the card; a refusal (already someone else in view) is shown on it.
  If the person's segment changes while the form is open, the form closes, so a choice made for
  one stretch can't land on the next.
- **Who is present**: everyone named this session: here now, with posture and time in the room,
  probably here, not sure, or when they left; and the latest arrivals and departures. Someone's
  whole history is on the People page.
- **Timeline**: what happened this session, newest first, from the session's history and the
  live events, without duplicates. Starting and stopping aren't listed twice. A correction made
  later to a video's session is timed by the clock, not as a place in the video. Once the session
  is deleted, its events go too.
- **Today**: each person's (and unidentified people's) time sitting, standing, walking, lying and
  in an unknown posture, and observed, as labelled bars with every value written out; the room's
  coverage and gaps; any date can be chosen.
- **History**: camera sessions, with each segment's person, postures and why it ended, and
  assignment from there too. Video sessions are listed apart as "Recorded video, not household
  history". One session, or all history, can be deleted. The list and today's totals are read
  again whenever a session starts or ends (including a reconnection or a video started again).
- **Doorway** (experimental, camera only): drag a rectangle on the picture, save or clear it.
- **Paused or camera unavailable**: the picture's boxes and people are cleared, so nothing out of
  date looks live. When a video has played to its end, the status line says so: what is shown is
  its last frame.
- Desktop and phone layouts (checked at 390 pixels wide).

## How fast it is

The same laptop as [PERCEPTION.md](PERCEPTION.md): Intel Core i5-1335U (10 cores, 12 threads),
5.8 GB of memory, no GPU, under WSL2, **shared with other people's jobs** (load averages 5.6 at
the start of this run, 19.9 at its end, on 12 threads). Figures are from one run of
`evaluation/human_speed.py` with `OMP_NUM_THREADS=4`: 150 frames of 640 pixels per set, sent one
after another as fast as each was answered. Medians, with the slowest 5% after the slash, in
milliseconds per frame.

| Configuration | Nobody | One person | Two people | Seven people |
|---|---|---|---|---|
| 1. Detector only (before) | 47.6 / 77.3 · 19.5 fps | 62.8 / 108.8 · 14.4 fps | 59.5 / 105.3 · 15.3 fps | 114.5 / 183.0 · 8.3 fps |
| 2. + tracking and the room | 81.5 / 107.5 · 12.5 fps | 63.6 / 104.8 · 14.6 fps | 56.4 / 95.2 · 16.4 fps | 105.1 / 157.1 · 9.0 fps |
| 3. + body points and postures | 61.9 / 107.7 · 14.7 fps | 61.4 / 122.0 · 14.5 fps | 130.9 / 293.5 · 6.7 fps | 121.6 / 240.9 · 7.5 fps |
| 4. + faces (one enrolled face) | 62.8 / 93.5 · 15.1 fps | 58.9 / 101.6 · 15.5 fps | 116.4 / 280.9 · 6.8 fps | 86.9 / 221.0 · 10.0 fps |
| 5. Whole app: JPEG over the socket, names, history saved | 59.9 / 141.5 · 13.5 fps | 55.3 / 132.0 · 10.0 fps | 70.6 / 247.7 · 10.0 fps | 85.9 / 206.0 · 10.2 fps |

Row 5 is the round trip from sending a frame to its answer. The other rows are processing time.
The detector's own time swung between 47 and 115 ms from set to set as the machine's load
changed (the nobody row of configuration 2 is one such swing: its tracking took 1.9 ms). So the
cost of each part is best read from its own timing, measured in the same frames:

| Part (mean per frame, ms) | Nobody | One | Two | Seven |
|---|---|---|---|---|
| Tracking and the room | 1.9 | 2.0 to 2.3 | 3.0 to 4.6 | 4.1 to 5.7 |
| Body points | 0.0 | 6.6 to 6.9 (slowest 5%: 35 to 38) | 28.2 to 29.6 (slowest 5%: 102 to 115) | 36.2 to 49.8 (slowest 5%: 119 to 145) |
| Faces | 0.2 | 1.2 (slowest 5%: 8.9) | 8.3 (slowest 5%: 40.3) | 2.1 (slowest 5%: 11.8) |

- **Targets**: one person 14.5 to 15.5 frames a second with everything on (aim 10 to 15), two
  people 6.8 (aim at least 5), through the whole app 10 or more in every case. Met, on this
  machine, at this load.
- **Body points** cost about 30 to 40 ms each time one person's are read, and are read every 0.2
  to 0.5 s per person, at most two people a frame: that schedule is what keeps the cost down. With
  two people the detector also slowed (105 ms) because the run then had fewer cores (3.7 busy, from
  8): the machine's load had risen to about 20.
- **Faces** are compared only for people due a look, so their cost stays small.
- **No backlog**: frames are sent one at a time, so a slow frame lowers the rate instead of
  queueing; the first frame of a new person loads their landmarker (part of the slowest 5%).
- **Memory**: about 55 MB per landmarker, at most 4; the whole benchmark process (detector, pose,
  faces, frames held in memory and the backend) peaked at 1.6 GB. Steady memory over a long run
  is in the 30-minute run below.
- **Replies**: 0.6 KB a frame with nobody, 1.3 KB with one person, 2.0 KB with two, 4.5 KB with
  seven, without skeletons.
- **Database**: one transaction per frame that produced records (a new person, a posture change,
  an event) or a 10-second checkpoint: 5 to 11 in each 15-second set, about 20 to 44 a minute
  including starting and stopping.

### Thirty minutes through the real server

`scripts/monitor_soak.py` watched a 97-second loop of four public clips (the two women on a sofa,
one getting up and leaving; someone walking by a lake; CAVIAR's people crossing in front of
shops; CAVIAR's lobby seen from above; 640 × 360) for 30 minutes through a real uvicorn server and its WebSocket, with the real models, its own data
folder, at most 15 frames a second with one in flight, and a 10-second pause every 5 minutes.
The machine was busy with other people's jobs throughout (load 9.6 at the start, 12.6 at the end,
a median of 11.1 and a peak of 25.2 in minute-by-minute samples). It ran on the code before the
last review fixes listed under [Testing](#testing); those are covered by tests.

| | |
|---|---|
| Frames answered | 13,961: 8.0 a second |
| Round trip | median 98.6 ms, 95% under 262 ms, slowest 5.4 s (during a load spike) |
| Detector | median 71.5 ms, 95% under 173 ms |
| Server memory | 148 MB before the models, 526 MB once loaded, 651 MB after 4 minutes, 658 MB after 30 |
| Server CPU | 5.3 cores (median); the server itself has no thread limit |
| Coverage | 1,720.7 s watched, 50.6 s paused (5 pauses), 23.1 s of 5 gaps where frames came more than 3 s apart |
| History kept | 230 segments, 344 posture intervals, 387 events, 0.38 MB of database |
| History checks | 0 overlapping posture intervals, 0 outside their segment, 0 during a pause or gap |

Memory grew by 7 MB over the last 26 minutes, without a trend after the first few minutes (when
the landmarkers for new people are made), so there is no sign of a leak at this length. Frames
are sent one at a time, so a slow frame lowered the rate rather than building a backlog. The five
gaps were the machine stalling: the page and the backend treat them as time not watched.

## How well it works

All of this is **measured** on public footage with hand labels, by `evaluation/human.py`, at 10
frames a second, through the same `Scene` and `Room` the backend runs (`--rate`). None of these
clips was used to choose a threshold; every threshold came from the earlier research or from
first principles before this evaluation ran. The one change made after seeing these results (the
camera-motion fix under Postures) is reported with the numbers before and after it. The tables
are from one run of the final code (machine load 5.7 at its start, 10.3 at its end; the results
don't depend on speed, since frames are timed by the video). Reserved
held-out sets, the Charades footage, CAUCAFall (the earlier research's clean test of actions)
and personal recordings were not used.

### Tracking and occupancy

**Footage**: three CAVIAR clips (`Rest_InChair`, `EnterExitCrossingPaths1front`,
`EnterExitCrossingPaths2cor`; 749 scored frames, 10 labelled people). People are matched to
labels at IoU 0.5. Labelled people under 48 pixels tall are "don't care" (neither missed nor
false), since neither detector nor pose can work with them, but they still count for occupancy.
Only boxes seen in the frame are scored as tracks; predicted boxes are scored apart. HOTA is a
simplified version averaged over IoU thresholds 0.05 to 0.95.

| Clip | Labelled people | ID switches | Fragmentations (all recovered with the same number) | MOTA | IDF1 | HOTA |
|---|---|---|---|---|---|---|
| Rest_InChair | 2 (14 boxes tall enough) | 0 | 1 | 0.50 | 0.67 | 0.44 |
| EnterExitCrossingPaths1front | 4 | 0 | 4 | 0.23 | 0.63 | 0.46 |
| EnterExitCrossingPaths2cor | 4 | 0 | 1 | −0.28 | 0.59 | 0.59 |
| … the same, not counting the far end | 4 | 0 | 1 | **0.92** | **0.96** | **0.87** |
| All three | 10 | **0** | 6 | −0.09 | 0.60 | |

- **No identity switch** in any clip, and the 6 tracks broken for a moment came back with their
  own number every time.
- **The corridor's false tracks are real people**: two people stand at the far end of the
  corridor throughout the clip, in plain view and never labelled (the evaluation script's
  `FAR_END` says so). They make 322 of its 323 false boxes. Leaving out the band where they stand
  (the top 60 pixels) gives the second row. The detector alone, scored the same way: 256 right, 1
  false, 12 missed; tracking: 248, 1 and 20.
- **Missed people** are mostly small and far: 46 of the 73 misses are in the front clip, where
  people enter far away.
- **Predicted boxes** (someone briefly out of sight): 11 lay on a labelled person, 113 on a person
  too small to score, and 290 on nobody labelled: 182 in the corridor, where its unlabelled people
  stand, 94 in Rest_InChair and 14 in the front clip (these were not examined one by one).

**Occupancy**, the room's state against "anyone labelled in the frame, of any size", compared with
the frame-by-frame baseline that says occupied whenever anyone is detected:

| Clip | Frames | Room right | of which "uncertain" | Baseline right |
|---|---|---|---|---|
| Rest_InChair | 403 | 240 (60%) | 35 | 36 (9%) |
| EnterExitCrossingPaths1front | 153 | 83 (54%); 81% of the frames not uncertain | 50 | 111 (73%) |
| EnterExitCrossingPaths2cor | 193 | 188 (97%) | 2 | 189 (98%) |
| All | 749 | 511 (68%) | 87 | 336 (45%) |

- Uncertain frames count as wrong. False "occupied": 12 frames in all (baseline 5). False
  "empty": 139 (baseline 408), 119 of them in Rest_InChair, where the seated person is under 48
  pixels tall and the detector loses them for longer than the 5-second grace.
- The **95% target** is met only where people are big enough to be seen (the corridor, 97%). In
  CAVIAR's lobby, seen from high up, the room state is far better than counting detections (60%
  against 9% in Rest_InChair, thanks to the weak boxes the tracker keeps), but not good enough.
- **Counting people** exactly is harder: the room's count (followed and briefly missing) matched
  the labels in 31% of frames, the detector's in 18%; most errors are small or unlabelled people.

### Postures

**Footage**: GMDCSA24 (four people in their own rooms, 160 short clips of everyday activity and
falls, 685 seconds scored), scored only where the dataset's own labels and OmniFall's agree;
people on the floor after a fall are expected as lying. Plus the earlier research's 18 stage 2
clips (218 seconds), chosen to be hard for pose: people under covers, seated with legs hidden,
close-ups. 902 labelled seconds in all, scored second by second against the posture shown.

| Posture | Precision | Recall | F1 | Labelled | Counted | Duration error |
|---|---|---|---|---|---|---|
| Sitting | 0.911 | 0.687 | **0.783** | 423 s | 350 s | −17% |
| Standing | 0.426 | 0.651 | 0.515 | 81 s | 151 s | +86% |
| Walking | 0.387 | 0.127 | 0.191 | 102 s | 41 s | −60% |
| Lying (including on the floor) | 0.926 | 0.328 | 0.484 | 294 s | 119 s | −60% |

Macro F1 0.493. The posture was `unknown` for 21% of labelled time and nobody was detected for
14% (104 of those 129 seconds were people lying in bed or on the floor, whom the detector often
misses).

Where it goes wrong, in seconds (labelled → shown):

| | → sitting | → standing | → walking | → lying | → unknown | → nobody |
|---|---|---|---|---|---|---|
| Sitting | **292** | 14 | 12 | 8 | 88 | 12 |
| Standing | 1 | **53** | 9 | 0 | 15 | 4 |
| Walking | 0 | 47 | **13** | 0 | 34 | 10 |
| Lying | 15 | 0 | 0 | **34** | 45 | 26 |
| On the floor after a fall | 12 | 11 | 1 | **62** | 10 | 77 |

**Sitting time** in each room, the measure that matters most here (target: within 15%):

| Footage | Labelled | Counted | Error |
|---|---|---|---|
| GMDCSA24, person 1's room | 38.9 s | 35.7 s | −8% |
| GMDCSA24, person 3's room | 104.7 s | 91.2 s | −13% |
| GMDCSA24, person 4's room | 115.7 s | 97.5 s | −16% |
| GMDCSA24, person 2's room | 58.6 s | 44.4 s | −24% |
| Stage 2 clips (hard cases) | 105.5 s | 81.4 s | −23%; 4 of 11 seated clips counted none |

- **Sitting is reliable when it is shown** (91% precision) and is under-counted rather than
  over-counted: missing time goes to `unknown`, by design, when the hips or knees can't be seen.
  The target is met in two of four rooms, just missed in one, and missed in the fourth.
- **Transitions are prompt**: sitting, standing and lying start, at the median, exactly when
  labelled, because a new posture is backdated to when it was first seen. Walking starts 0.8 s
  late. 31 of the 35 labelled stretches of sitting were found starting.
- **Walking is the weak point.** In GMDCSA24's small rooms, filmed from high in a corner, "walking"
  is often a step or two: during labelled walking the feet moved a median 0.11 body heights a
  second, under the 0.25 that starts walking, so most of it shows as standing. The threshold was
  not lowered to fit this footage.
- **Standing is over-counted** (+86%): walking shown as standing (47 s), and sitting (14 s) or
  fallen people (11 s) shown as standing.
- **Lying** is precise (93%) but often `unknown`: people under covers or curled up hide their
  hips and knees.

**One change after seeing these results.** Walking was being missed partly because the
camera-motion correction was measured on the whole picture: when someone fills much of a small
room, their own movement looked like the camera moving and was taken away (during labelled
walking, 21% of frames reached walking speed without the correction, 14% with it). The correction
now ignores the people in the picture (`_follow_camera`, with a test). Before and after, on the
same footage: walking F1 0.162 → 0.191, precision 0.316 → 0.387; standing F1 0.508 → 0.516;
sitting F1 0.780 → 0.783; lying F1 0.485 → 0.484; macro F1 0.484 → 0.493 (measured when the fix
was made; the later review fixes changed the tables above by at most 0.002). This is a fix of a
measured fault, not a threshold chosen to fit, but the figures after it are on the footage that
revealed the fault.

### Sitting time with two people

The Pexels clip of two women on a sofa, one standing up (hand-labelled by the earlier research),
measures whether one person's sitting time ever goes to another:

| | Person A | Person B |
|---|---|---|
| Labelled sitting | 24.8 s | 6.7 s |
| Counted sitting | 0 s | 0 s |
| Segments (seconds on the labelled person) | 1 (24.7 s) | 2 (7.4 s and 14.8 s) |
| Seconds counted on the other person's box | 0 | 0 |

The clip is framed from the waist up: the women's hips are at the bottom edge and their knees
below it, so no posture can be read and nothing is counted, which is the right answer for that
picture but not a sitting time. The earlier research got 0 s too. **No time went to the wrong
person**, and each segment lies on one person only.

### Identity attribution

Seven clips of two to seven people (the earlier research's stage 3 household-profile labels, who is
where, by description) measure whether a segment ever covers two people, which is what would move
one person's history to another:

| Clip | People | Labelled seconds | Segments | Segments covering two people | Seconds on uncertain segments | Largest segment's share of each person |
|---|---|---|---|---|---|---|
| mixkit_42262 | 2 | 11.8 | 28 | 0 | 8.7 | 15% and 16% |
| mixkit_8722 | 2 | 10.0 | 6 | 0 | 0.7 | 91% |
| mixkit_8727 | 2 | 21.0 | 2 | 0 | 0 | 100% |
| mixkit_5798 | 2 | 9.2 | 2 | 0 | 0 | 100% |
| mixkit_42982 | 2 | 11.3 | 2 | 0 | 0 | 100% |
| mixkit_24441 | 7 | 11.4 | 10 | 0 | 22.8 | 63% to 100% |
| pexels_4008311 | 2 | 21.2 | 3 | 0 | 0 | 100% and 70% |

- **No segment ever covered two people** (53 segments, 96 labelled seconds), so a name given to
  a segment, by face or by the owner, could never have named the wrong person's time.
- The price is **fragmentation** where people overlap: in mixkit_42262 two people dance, swap
  sides twice and hug, and each person's time is split into many short segments, many marked
  uncertain. Naming them takes more assignments, or faces seen again later.
- **Face recognition was not evaluated here**: none of these people is enrolled, and
  enrolling strangers from stock footage was not done. It was tried in Phase 9B with two research
  volunteers ([PHASE_9B.md](PHASE_9B.md)). Faces are also tested with scripted faces in the
  pipeline and backend tests (one look never names anyone, two people's faces name nobody, nobody
  is two people at once, a recognised segment that becomes someone else is split).

## Demonstration scenarios

Each scenario was run two ways:

- **Controlled simulations** (`pipeline/tests/test_room.py`, `test_scenario_*`): scripted boxes,
  poses and faces through the real `Room`. All pass. They show the logic on exactly the story
  asked for, but say nothing about real footage.
- **Real recordings through the real backend** (`backend/scripts/monitor_scenarios.py`): public
  clips sent frame by frame over `/monitor` with their video times, through the real detector,
  pose and face models and the real SQLite history, with the owner's naming done through
  `PUT /monitor/segments/{id}/person`. Results below are from the final code (one run, machine
  load 3.6 to 8.9). Times are seconds into the clip.

| Scenario | Real footage | What happened | Verdict |
|---|---|---|---|
| A. One person | CAVIAR Rest_InChair: walks in, sits far from the camera | Track at 3.3 s; lost at 7.3 s once seated (too small and dark for the detector), so the room went "empty" from 7.3 to 40.2 s with them in it; no posture | **Fails**: small, distant sitters are the detector's limit |
| A. One person | GMDCSA24 Subject 1 ADL 05 (walks in 1.0–3.0, sits 3.0–10.0) | Track at 1.1 s; walking from 1.8 s; sitting from 3.7 s; 6.8 s sitting (labelled 7.0) and 1.9 s walking (labelled 2.0) on one segment | **Works** for walk in and sit; the clip ends seated |
| A. One person | GMDCSA24 Subject 2 ADL 01 (sits 0–7, stands 7.3–8.1, walks 8.1–11) | Sitting from 0.2 s, 6.4 s in all (labelled 7.0): the timer stopped at 6.6 s, as they rose; then walking from 6.6 s and standing from 9.2 s, the wrong way round; a second track on clothes hanging on a door, 7.7 s of "unknown" | **Partly**: sitting time right, standing and walking muddled, one false person |
| B. Two people | Pexels 4008311: two women on a sofa; one stands at 6.7 s, walks out at 7.5 s, comes back at 9.8 s and stands or walks in the kitchen behind | Three tracks, each its own segment; the one who left was lost at 7.5 s and came back as a new track at 9.9 s; no time moved between people; the room stayed occupied; the seated woman's posture unknown throughout (framed from the waist up, so no sitting timer), and the one in the kitchen "walking" for all 14.1 s, standing included | **Tracking works, postures don't** in this framing |
| B. Two people | Mixkit 42982: she sits throughout, he comes in with plates and sits at about 8 s | Two tracks, two segments, nothing shared; she is "unknown" for all 12.3 s (sitting at a table, in dim light); he is "walking" for 10.5 s, including after he sat | **Tracking works, postures don't** at a table |
| C. Crossing | CAVIAR EnterExitCrossingPaths1front | Pat named on track 3 at 7.0 s, kept by that track only, never on two people at once; the others stayed unidentified | **Works**; track 3's boxes never overlapped another's enough to need a new segment |
| C. Crossing | Mixkit 42262: two people dance, swap sides twice, hug | Pat named on the left person at 2.1 s: in 8 scorable frames the name was on the right person every time, on the other person in none (4 frames not scorable); at 3.4 s they overlapped, the segment ended and Pat was put on hold; nothing after was named | **Works** as asked: ambiguous time left unassigned, history correct; 30 segments left unnamed, 2 of them of no length |
| D. Interruption | Mixkit 16156: someone sits down and stays | Played straight, then with a 10-second pause at 18 s and a 5-second disconnection at 23 s: occupancy "paused" while paused; 10.1 s paused and 5.1 s unavailable recorded; sitting before and after the pause; sitting 17.5 s interrupted against 17.7 s straight (labelled 16.9); observed 27.0 s against 27.2 s | **Works**: the pause and the disconnection added nothing, and watching carried on after both |
| E. Correction | Pexels 4008311 | Segment (24.7 s) assigned to Sam, then corrected to Alex: Sam's observed time 24.7 → 0, Alex's 0 → 24.7; after restarting the backend on the same data, still 0 and 24.7 | **Works** |

What the real footage shows, beyond the simulations: following people and keeping their
histories apart works on everything tried, and the pause and correction rules hold on real
models. Postures are right where the whole body is visible (GMDCSA24) and wrong or unknown for
people at tables and counters, which is the most common household view and the first thing to
improve. The whole page was also driven in Chromium with recorded footage as the camera (see
[Testing](#testing)).

## Testing

| Suite | Result |
|---|---|
| Pipeline (`pytest`): tracking, pose, postures, the room, scenes | 174 passed |
| Backend (`pytest`): /monitor, history, routes, access, everything before | 129 passed (one warning from Starlette, as before) |
| Frontend unit tests (`node --test`) | 22 passed |
| Browser tests (Playwright, Chromium with a fake camera, one worker) | 21 passed |
| ruff (check and format), ESLint, TypeScript | clean |
| Production builds, desktop and phone | Both build, without warnings |

The pipeline and backend tests are controlled simulations: scripted boxes, poses and faces (or
the real detector on small synthetic pictures), so each rule is checked exactly. The browser
tests use a fake backend that answers as the real one does. Real footage and the real models
are exercised by the evaluation, the demonstration scenarios, the 30-minute run, and:

**The real application**, on the final code: the production frontend and the real backend with
the real models and a data folder of its own, driven in Chromium with recorded footage as the
camera (the two-person sofa clip, then CAVIAR's people crossing, each looping), with two people
enrolled by name only (machine load 1.3 to 5.1):

- People were followed, each with a card, within 2 to 4 seconds of opening the page; round
  trips were 69 to 114 ms, at 7.7 frames a second and more.
- Someone was named Sam on their card, then corrected to Alex, and the timeline said so. In the
  crossing, the person had left the view by the time of the correction, which went to their
  stored segment.
- Skeletons were drawn when chosen. A 10-second pause cleared the people and counted as paused
  in the day's totals, not as watched.
- After stopping, the session opened from History with its segments; deleting it removed its
  history and its timeline.
- At 390 pixels wide, nothing spilled sideways.
- The only browser error was the expected 404 when the page asked for the session just deleted.
  The backend's log had no errors, and no names.

What it showed about the footage: the woman seated on the sofa was "posture unclear" throughout
(framed from the waist up), and the other was followed as nine tracks over 69 seconds: the clip
looped nearly three times, and in each loop she walks out and back in, then stands far back in
the kitchen.

### Found by review, and fixed

The finished code was read by three separate reviewing agents (pipeline, backend, frontend),
told what must hold rather than what was done. Every finding below was confirmed against the code
and fixed, and most were given a test. Undoing the fix was shown to fail its test for each of the
pipeline's findings except the weak boxes' rounding, for the backend's video and second-backend
findings, and for the page's naming form, deleted timeline and video times. The screen-reader
labels, the cancelled drag and the lists being read again after a change have no test of their
own.

- **Two people merged into one box** by the detector counted as separated, so a face in that box
  could name it. People out of sight for a moment now count where they are thought to be.
- **A segment begun for another reason while people overlapped** came out reliable. It now stays
  unreliable while they overlap.
- **A pause just after someone vanished beside another** forgot it; it is now kept.
- **Someone who moved while the camera was off** kept their old segment, and its name, across
  the gap. It now ends when they were last seen and the new one begins when they are seen again.
- **People out of sight kept their last pose**, so a skeleton was drawn where they had been. Only
  people seen now have one.
- **A weak box just under the reporting line** could round up into the reported people. Weak
  boxes now round down.
- **A takeover's ending session** could be deleted, then partly saved again, and a correction to
  it lost, in the moment between a new window taking over and the old one closing. Every session
  still open is now known, and deleting and naming wait for it.
- **Naming someone as they were being deleted** could leave the deleted person's id in the live
  room. That is now checked where deleting waits.
- **Two plays of the same video** were compared as if at the same times, refusing a correct name.
  A video's segments are now compared only within its own play.
- **A second backend started on the same data** ended the running one's sessions before refusing
  to start. Tidying now happens only once the data folder is locked.
- **Requests the backend couldn't handle** gave 500: a time-zone folder name, a date at the end
  of the calendar, a person id too large for SQLite. They now get 422.
- **On the page**: a deleted session's events stayed in "What happened"; a correction made later
  to a video's session showed an impossible time; an open naming form could save to the next
  segment; the history list went stale after a reconnection; the status line still said frames
  were being analysed after a video ended; "identity on hold" didn't say why or whose; session
  and naming buttons didn't say which session or person to a screen reader; a cancelled doorway
  drag wasn't forgotten.

Found in the final check: SciPy, which the tracker imports, was installed only through
scikit-learn; the pipeline now declares it (the same version, so nothing changes in an install).

Left as they are, and listed under limitations: a database failure as a session ends leaves it
open until restart; the doorway has no keyboard way to draw it.

## Privacy

- **Local**: everything runs on the computer the backend runs on. The pose and face models are
  downloaded once.
- **Consent**: only people enrolled with consent can be recognised, as before. Unknown visitors
  are tracked anonymously; their faces are compared and discarded, never kept.
- **No automatic enrolment**: nothing here adds a person or a face.
- **No video or biometrics stored by monitoring**: frames, faces, face measurements and body
  points stay in memory. History holds times, postures, person numbers and event kinds.
- **Owner only**, as before: contributors can't open the page, the socket or any history route.
- **Pause and stop** stop analysis at once; pausing also ends every interval, so nothing is
  counted while not watching.
- **Deletion**: a person's deletion removes their monitoring history; history can be deleted by
  session or all at once; it expires after 30 days.
- **Logs** carry no names, faces, boxes or frames: only connection lines, and errors without
  payloads.

## What came from the earlier research (T1)

| From T1 | Here | Why |
|---|---|---|
| Ultralytics ByteTrack | **Rejected**; the ideas reimplemented | AGPL-3.0, PyTorch |
| Track segments (`household.py`: 0.5 s gap, neighbour overlap 0.25, crowding) | **Kept and extended**: crowding starts at IoU 0.35 (T1: 0.5) and ends below 0.2, unreliable segments are never named by faces, overlaps of one person are refused | The detector here merges boxes above 0.45 IoU, so 0.5 was too late |
| `presence.py` grace (5 s), live gap (3 s), "unavailable" | **Kept**, counted on confirmed tracks; pause is its own state | Detections flicker; tracks don't |
| `posture.py` rules: visible lower legs, shortened thigh at 0.6, joint confidence | **Kept**, for 33 points; hold 0.6 s and 2 poses (T1: 0.3 s) | T1's stage 2 errors with covers and hidden legs |
| Posture states sitting/unclear | **Extended** to standing, walking, lying, unknown | Required here |
| `arrivals.py` doorway box as fractions, 25% overlap, minimum size | **Kept** for the experimental doorway; confirmation by walking into the room within 15 s | Avoids arrivals from walking past |
| YOLO-pose (17 points) | **Rejected** for MediaPipe | Licence; the rest of this project uses 33 points |
| Face matching thresholds | Already this project's (`faces.py`) | Unchanged |
| Stage 2 and 3 hand labels, CAVIAR, GMDCSA24 | **Used for evaluation only**, read from where they are | Nothing copied; held-out sets untouched |
| Sleep, meals, TV, pets, ST-GCN actions | **Not used** | Deferred by the plan |

## Licences

| Part | Licence | Notes |
|---|---|---|
| D-FINE-N (default since Phase 9A.1), YOLOX-Tiny | Apache-2.0 | COCO's image terms as in PERCEPTION.md |
| MediaPipe Pose Landmarker (full) | Apache-2.0 | Model card permits commercial use |
| YuNet, SFace (OpenCV Zoo) | MIT, Apache-2.0 | Already used by Live |
| Tracker, posture rules, room | This project's code | From the ByteTrack paper (MIT code not copied) and T1's research |
| NumPy | BSD | Already a dependency |
| SciPy | BSD | Already installed with scikit-learn; now declared by the pipeline (same version) |
| Nothing new installed | | |

Evaluation footage keeps its own terms and is only read where it is: CAVIAR (research use), GMDCSA24
(MIT) with OmniFall labels (CC BY-NC-SA 4.0, evaluation only, not redistributed), Mixkit and Pexels
clips under their free licences.

## Limitations

What it gets wrong, or hasn't been tried on:

- **Postures need hips and knees in view.** Waist-up framing (the sofa clip), people deep in a
  sofa behind a table, or under covers give `unknown`, not a guess, so their time counts as
  unknown posture rather than sitting. At a dinner table (Mixkit 42982) the seated woman was
  `unknown` throughout, and the man who sat down after serving stayed `walking`. Placing the
  camera to see the whole body matters more than anything else here.
- **Walking means getting somewhere.** A step or two, or shuffling in a small room, stays
  `standing` (measured above). Fast turns and short walks start late.
- **Bending forward or kneeling** can read as lying or unknown for a moment; smoothing hides
  short episodes but not long ones.
- **Someone standing with their legs hidden** (behind a counter, say) has no posture from pose,
  and their box's bottom edge moves as the hidden part changes: in the sofa clip the woman
  standing or walking in the kitchen behind it showed as walking for all 14 s. Movement is
  measured at the feet, and there are no feet to see.
- **Things that look like people**: clothes hanging on a door (GMDCSA24, person 2's room) were
  detected as a person with confidence 0.49, confirmed, then kept for 7.7 s by the tracker's weak
  boxes. Such a false track is counted as someone in the room, with unknown posture.
- **A busy computer makes gaps.** When answering a frame takes over 3 seconds (seen with the
  laptop's load at 18 to 55 from other jobs), the room records a gap, truthfully, since nothing
  was watched; on a quieter machine answers take 50 to 150 ms.
- **Small and far people** (under 48 pixels tall) get no pose, so no posture, and the detector
  often misses them, which can empty the room after 5 seconds (the lobby footage above).
- **Identity is cautious by design**: people who overlap lose their identity until faces or the
  owner name them again, so in a busy room much of the time stays unidentified, as separate
  segments that need naming. Nobody is recognised from behind, or from more than about 5 metres.
- **Faces** were tried with two enrolled research volunteers only, named in 11 of 16 clips and never
  wrongly, on the clips the settings were chosen with ([PHASE_9B.md](PHASE_9B.md)). Face recognition
  is for convenience, not security: a photo can fool it.
- **Someone out of sight for a moment still counts where they were** (for up to 5 seconds of
  watching), so anyone standing there stays unidentified until then: two people merged into one
  box must not be named from one face.
- **Segments of no length**: a segment can end the moment it begins (someone put on hold who
  leaves in that frame). It holds no time, so totals are unaffected, but it is still listed in the
  session's history.
- **Someone who leaves and comes back** is a new track and a new segment, unidentified until their
  face is recognised or the owner names them. Clothes don't name anyone, by design.
- **Doorway arrivals are experimental**: tested only with scripted boxes. The doorway is drawn
  with a pointer; there is no keyboard way to draw it yet.
- **A reconnection starts a new session.** Totals per day are unaffected (they add up sessions),
  but the people cards start again.
- **Pose unavailable**: if the pose model fails to load, postures are `unknown` until the backend
  restarts; it says so in the health panel.
- **Deleting a person deletes their monitoring history** with them (the segments they were given,
  and those segments' intervals and events). Time of theirs that was never named stays as
  unidentified.
- **A database failure just as a session ends** leaves that session open in the history until
  the backend restarts. Until then, naming someone from that camera at the same time may be
  refused as a clash: it errs on refusing.
- **One camera at a time**, from a browser tab, as before.
- **Measured on one shared laptop**, with public footage, not in our own rooms with a real camera
  or on the target hardware.

## Running and checking it

```sh
./start.sh                                 # then open http://localhost:3000/monitor

# If MediaPipe or a model is missing: (cd pipeline && uv run cvdoctor) says what, and how to fix it.

cd pipeline
uv run pytest && uv run ruff check . && uv run ruff format --check .
# The evaluations read the earlier research's footage where it is (FOOTAGE: its folder)
uv run python evaluation/human.py FOOTAGE --out evaluation/results/human.json
uv run python evaluation/human.py FOOTAGE --out x.json --only tracking   # or posture, timers, identity
uv run --project ../backend python evaluation/human_speed.py FOOTAGE --app --out speed.json

cd ../backend
uv run pytest && uv run ruff check . && uv run ruff format --check .
uv run python scripts/monitor_scenarios.py FOOTAGE --out scenarios.json
# 30 minutes through a running server, with its own data folder. Start uvicorn itself, not
# through `uv run`, so that $! is the server whose memory and CPU are sampled:
DEMO_DATA_DIR=/tmp/soak .venv/bin/uvicorn demo_api.app:create_app --factory --port 8000 &
uv run python scripts/monitor_soak.py VIDEO --minutes 30 --pid $! --data /tmp/soak

cd ../frontend
pnpm lint && pnpm exec tsc --noEmit && pnpm test
pnpm exec playwright test --workers=1
pnpm build && PHONE_BUILD=1 NEXT_PUBLIC_API_URL=/api pnpm build
```

`human.py` reads only the clips it names, none of them in the research's held-out sets, its
Charades footage or personal recordings. Results are written as small JSON files; no frames or
video are kept.
