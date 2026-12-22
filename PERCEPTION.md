# Seeing the room

The first step towards a system that understands a home: from a camera or a recorded video, find
every person, household object and pet in each frame, live, on an ordinary computer, with no
training. Later steps, such as following people from frame to frame, noticing who is using what and
learning routines, will build on what this produces instead of looking at the picture again.

This page explains how it works, why it was built this way, and how well and how fast it works,
measured on this project's development machine. [PLAN.md](PLAN.md) (Phase 7) lists what is done
and what is next. Following people from frame to frame, their postures and identities, built on
this, is in [HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md).

## How it works

```mermaid
flowchart LR
  subgraph browser[Browser: frontend]
    camera[Camera or video file] --> sample[Latest frame, 1280 px JPEG,<br/>at most 15 a second]
    overlay[Monitor page:<br/>boxes, counts, health]
  end
  subgraph server[Backend]
    socket[WS /monitor:<br/>checks the frame and who sent it] --> detect
    subgraph pipeline[Pipeline: cvpipeline.scene]
      detect[One detector pass:<br/>D-FINE-N, 80 classes] --> split[People, household objects, pets]
      split --> observation[Observation]
    end
  end
  sample -- "time + JPEG" --> socket
  observation -- JSON --> overlay
  sample -. "paused / disconnected" .-> socket
```

1. **The browser takes a frame** from the camera (or a video file played on the page), shrinks it
   to 1280 pixels along its longer side (640 until Phase 9B; the measurements below used 640) and sends it as a JPEG with its time. It sends the next
   frame only when the answer to the last has come back, so a slow computer analyses fewer frames
   rather than falling behind, and the frame analysed is always the newest. At most 15 a second.
2. **The backend checks the frame** (size, a real JPEG, not claiming to be huge) and the sender
   (the dashboard's own address, and on the hosted server, the owner), then hands it to the
   pipeline in a worker thread.
3. **The pipeline runs one detector once** on the frame. The detector finds all 80 COCO classes
   at once; people, cats, dogs and 46 household classes are kept, outdoor ones are dropped.
4. **The result is an observation** (below): the same structure in Python and TypeScript, which
   later steps such as a tracker can read without running the detector again.
5. **The dashboard draws it**: a box and label for each detection, counts, and the camera's and
   the analysis's health.

When the camera is paused, unplugged or refused, the browser says so to the backend instead of
sending frames, so "nothing seen" always means an empty room, never a missing camera.

The same `Scene` runs everywhere: in the backend for the dashboard, on a device with
`cvdevice watch`, and in the evaluation scripts. Only where frames come from differs.

| Repository | Its part | Main files |
|---|---|---|
| `pipeline/` | The detector, the observation format, reading cameras and videos, benchmarks and evaluations | `src/cvpipeline/scene.py`, `device.py`, `evaluation/scene_*.py` |
| `backend/` | `WS /monitor` and `GET /monitor`: checks frames and access, one camera at a time, the shared detector | `src/demo_api/monitor.py`, `live.py` (frame checks), `app.py` |
| `frontend/` | The Monitor page: camera or video, controls, overlay, counts and health | `src/app/monitor/`, `src/lib/use-monitor.ts`, `src/lib/scene.ts`, `src/components/detection-overlay.tsx` |

## The observation

One per analysed frame. Python makes it in `cvpipeline/scene.py`; TypeScript describes the same
thing in `frontend/src/lib/scene.ts`.

```json
{
  "type": "observation",
  "camera_id": "browser",
  "frame_id": 125,
  "timestamp_ms": 1797612157471,
  "source": "camera",
  "frame_width": 640,
  "frame_height": 360,
  "people": [{"class_id": 0, "label": "person", "bbox": [120, 80, 300, 358], "confidence": 0.912}],
  "objects": [{"class_id": 39, "label": "bottle", "bbox": [350, 210, 390, 320], "confidence": 0.62}],
  "pets": [],
  "metrics": {"inference_ms": 47.5, "processing_fps": 13.7}
}
```

| Field | Meaning |
|---|---|
| `bbox` | `[x_min, y_min, x_max, y_max]` in whole pixels of the frame analysed, from its top-left corner, within the frame. Scale by the shown size over `frame_width` and `frame_height` to draw it. A mirrored preview must mirror the boxes too, as the dashboard does |
| `confidence` | The detector's score from 0 to 1: how sure it is that this is a real object of this class. Detections under 0.35 are left out |
| `class_id`, `label` | The COCO class number (0 to 79) and its name. `class_id` stays the same if labels are ever translated |
| `timestamp_ms` | When the frame was taken. From a camera, milliseconds since 1970 (UTC), stamped by the browser. From a video, the frame's place in it, so results line up with the video whatever the processing speed |
| `frame_id` | Counts frames analysed in this connection, from 0. It starts again after reconnecting |
| `people`, `objects`, `pets` | Each sorted most confident first. Empty lists mean nothing was seen: an empty room is an observation with no people |
| `inference_ms` | Time the detector took on this frame, on the server |
| `processing_fps` | Frames analysed a second over the last 3 seconds. `null` until there are two |

When the camera changes state the client sends `{"camera_status": "paused"}` (or `"active"` or
`"disconnected"`) and the backend answers with

```json
{"type": "status", "camera_id": "browser", "camera_status": "paused", "timestamp_ms": 1797612193375}
```

so a gap in observations always has a known cause. Nothing is assigned an identity: the same person
is a new, unrelated detection in every frame. Tracking will add that later.

## The detector, and why

**Since Phase 9A.1 the default is D-FINE-N at 512 pixels** (Apache-2.0; the official weights,
pretrained on COCO, converted to ONNX by `onnx-community/dfine-nano-coco-ONNX`), run the same way.
Compared with YOLOX-Tiny on the same frames and end to end, it found more of the people really
there, invented almost none, and costs about the same (54 against 48 ms a frame here):
[PHASE_9A_1.md](PHASE_9A_1.md). It reports people from 0.55. YOLOX remains available
(`SceneDetector("yolox_tiny")`), and the choice and measurements below are Phase 3's.

**[YOLOX](https://github.com/Megvii-BaseDetection/YOLOX)-Tiny at 416 pixels**, from Megvii's
official release, run by OpenCV's own DNN module, which the pipeline already uses for faces. It
needs no new library, no GPU and no PyTorch. The weights (20 MB) download on first use to
`~/.cache/cvpipeline/models` and are checked against their SHA-256; after that nothing is fetched.
`yolox_nano` and `yolox_s` are also available (`SceneDetector("yolox_s")`).

It finds all 80 COCO classes in one pass. Of the categories asked for, all are COCO classes and all
are supported: person, chair, couch, bed, dining table, TV, laptop, cell phone, remote, keyboard,
mouse, bottle, cup, bowl, book, backpack, handbag, fork, spoon, knife, refrigerator, microwave,
oven, cat and dog. It also reports the other indoor COCO classes, such as clock, vase, potted plant,
sink, toilet and toaster. Not supported, because COCO doesn't have them: anything else, such as
doors, windows, lamps, wardrobes, shoes, medicine, glasses or keys, other pets (birds are dropped as
mostly outdoor), and anything fine-grained (which cup, which chair). Adding those needs a model
trained on them.

Two rules from the earlier research are applied to every frame, with no extra cost:

- **People on a TV aren't in the room.** A person whose box is at least 80% inside a TV's box,
  and smaller than it, is dropped. Someone standing in front of the TV covers more of it and is
  kept. In the 45 Charades homes below (1361 frames) it dropped 31 people, and every one was on a
  TV or computer screen; nobody in the room was dropped. How many on-screen people it missed, for
  example when the TV itself wasn't found, wasn't counted. The earlier research applied this to
  cats and dogs too, but here it dropped a real cat in 16 frames, sitting in a cat house that was
  taken for a TV, and dropped no animal on a screen, so pets are left alone.
- **One animal is one pet.** A cat and a dog box overlapping by 85% or more are the same animal;
  the more likely species is kept.

### Choosing it

All were measured on the same 500 photos from COCO 2017 validation (a fixed random sample, scored by
`evaluation/scene_coco.py`), keeping detections over 0.05 and counting a detection as right when it
overlaps a real object by half (AP50). Speed is the median per photo on this machine, under the
background load described below, so compare speeds within a row more than across.

| Detector | Licence | People | Furniture and appliances | Small household objects | Pets | Median time |
|---|---|---|---|---|---|---|
| YOLOX-Nano, 416 | Apache-2.0 | 0.585 | 0.489 | 0.282 | 0.708 | 36 ms |
| **YOLOX-Tiny, 416** | Apache-2.0 | 0.658 | 0.566 | 0.391 | 0.727 | 52 ms |
| YOLOX-S, 416 | Apache-2.0 | 0.654 | 0.584 | 0.400 | 0.823 | 106 ms |
| YOLOX-S, 640 | Apache-2.0 | 0.726 | 0.586 | 0.462 | 0.886 | 196 ms |
| YOLO26s, 416 (Ultralytics, PyTorch) | AGPL-3.0 | 0.722 | 0.646 | 0.494 | 0.805 | 145 ms |
| YOLO26s, 480 (the earlier research's setting) | AGPL-3.0 | 0.756 | 0.658 | 0.479 | 0.858 | 179 ms |

At the 0.35 threshold the dashboard uses, YOLOX-Tiny finds 59% of people with 83% of its people
right, 40% of furniture and appliances (68% right), 30% of small objects (62% right) and 65% of
pets (70% right). COCO photos are harder than a fixed home camera: many people are small, cut off or
in crowds.

**Why not YOLO26s,** which the earlier research used and which is clearly more accurate (about 10
points more on people and furniture)? Its licence. Ultralytics models are AGPL-3.0: a product that
uses them must publish its whole source code, or buy an Enterprise licence. That decision belongs to
the business, not to a demo. It is also about 3 times slower here and needs PyTorch (730 MB installed).
YOLOX is Apache-2.0, which allows commercial use with attribution. If the licence is bought,
swapping the detector is one function: `SceneDetector.detect`.

**Why Tiny over S:** S is better at small objects and pets but takes 3.5 times as long at 640:
about 6 frames a second, just over the minimum of 5 and well under the 10 to 15 wanted. Tiny runs at 14 a second through
the whole app. **ONNX Runtime** was tried as well and was no faster than OpenCV here (Tiny 122–144 ms
against 100–145 ms under the same load), so it isn't used.

**Licences in a product.** The YOLOX code and weights are Apache-2.0. The weights learned from
COCO, whose annotations are CC BY 4.0 and whose images come from Flickr under their owners' terms;
using weights trained on it is common practice, but have it checked before selling a product. No
part of this downloads or uses Ultralytics code.

## How well it works on home footage

Measured by `evaluation/scene_videos.py` at the dashboard's settings (YOLOX-Tiny, 416, threshold
0.35), on public footage with hand labels, gathered for the earlier research. The detector and
threshold were chosen on COCO photos, not on this footage, though the two rules taken from the
earlier research may have been tuned on some of it. The sets held back for final tests weren't
opened. This is recorded video, not a
live camera.

| Footage | What was checked | YOLOX-Tiny | YOLOX-S, 640 |
|---|---|---|---|
| Two people on a sofa, 25 s, 2.7K (Pexels 4008311), 5 frames a second | Frames where both are found | 90% (112 of 125) | 90% (113 of 125) |
| Charades homes, 45 clips, 1 frame a second | Clips with a TV where it was found | 38 of 42 | 36 of 42 |
| | Rooms without a TV where one was found anyway | 2 of 3 | 1 of 3 |
| | Two-person clips where both were found at once | 11 of 12 | 12 of 12 |
| | Frames with someone found, normal light (1263) | 90% | 91% |
| | Frames with someone found, dim (98, mean brightness under 60) | 82% | 89% |
| CAVIAR lobby and corridor, 3 clips, 5 frames a second, every person boxed | People found, of those at least 48 px tall | 77% | 80% |
| | People found, of all, including tiny ones far away | 37% | 40% |
| | Person boxes that matched a labelled person | 61% | 53% |
| | Frames where the count matched the people at least 48 px tall | 65% | 53% |
| | Empty frames read as empty | 16 of 19 | 18 of 19 |
| Pets, 21 clips of cats and dogs (Mixkit), 2 frames a second | Frames with a pet where one was found (585) | 83% | 88% |
| | ...and called the right species | 70% | 80% |
| | ...and also called the other species | 14% | 10% |
| | Frames the labels mark as having no pet where one was found (35, not checked by eye) | 63% | 71% |
| All of the above, 2482 frames | Median detector time (load 10 to 13) | 51 ms | 184 ms |

What this says:

- **People who are reasonably large are found well**, two at once included, in ordinary and dim
  light. Small, distant people are mostly missed: CAVIAR's cameras look down a lobby and a
  corridor from high up, where many people are only a few pixels tall.
- **Counts flicker.** With nothing linking frames, a person missed in one frame lowers the count
  for that frame. Tracking will smooth this; until then, the dashboard's counts are per frame.
- **Cats and dogs are usually found, but the species is often wrong:** found in 83% of frames
  with a pet, the right species in 70%. Which animals and poses are hardest wasn't broken down.
- **Things that aren't there appear.** In 2 of the 3 rooms without a TV, something was called a
  TV. In CAVIAR, 39% of the person boxes didn't match a labelled person by at least half; some may
  be people the labels leave out or boxes that overlap less, which wasn't checked by eye.
- **Not yet measured:** a real camera in our own rooms, people entering and leaving a room at home
  (only the CAVIAR lobby), and household objects on footage with object labels (only COCO photos).

## How fast it is

The development machine is a laptop: Intel Core i5-1335U (10 cores, 12 threads), 5.8 GB of memory,
no GPU, Linux under WSL2. **Other people's jobs were running on it throughout** (load averages of
4 to 30 on 12 threads), so these figures are lower than the machine can do alone and vary between
runs. The load is noted with each.

**The detector alone,** on the two-person sofa clip at 10 frames a second, by
`cvdevice benchmark-scene` (load 8 to 12). "Did" includes decoding the 2.7K video.

| Detector, input size | Loading | Mean | Median | Slowest 5% | Could do | Did, with decoding | CPU cores busy | Memory |
|---|---|---|---|---|---|---|---|---|
| YOLOX-Nano, 416 | 37 ms | 16.9 ms | 16.2 ms | 23.2 ms | 59 / s | 42.7 / s | 7.7 | 342 MB |
| YOLOX-Tiny, 320 | 76 ms | 27.2 ms | 24.7 ms | 39.4 ms | 37 / s | 30.0 / s | 8.8 | 358 MB |
| **YOLOX-Tiny, 416** | 72 ms | 50.8 ms | 50.0 ms | 63.5 ms | 20 / s | 17.5 / s | 9.1 | 365 MB |
| YOLOX-Tiny, 512 | 72 ms | 72.3 ms | 70.6 ms | 87.1 ms | 14 / s | 12.7 / s | 9.5 | 374 MB |
| YOLOX-S, 416 | 193 ms | 77.3 ms | 74.8 ms | 93.4 ms | 13 / s | 11.9 / s | 9.7 | 387 MB |
| YOLOX-S, 640 | 124 ms | 165.2 ms | 161.8 ms | 198.3 ms | 6 / s | 5.8 / s | 10.0 | 413 MB |

Loading is with the model already downloaded. Memory is the whole process, including Python,
OpenCV and video decoding; it settles after the first frames and doesn't grow.

**Through the whole app,** started with `./dev.sh` with an empty data folder (no people, no model),
the Monitor page in Chromium with the camera fed from household footage (load 3 to 7):

| | Result |
|---|---|
| From opening the page to the first boxes, including pressing Start and loading the detector | under 1.7 s |
| Frames analysed | 13.7 to 14.7 a second (the page's limit is 15) |
| Detector time | 30 to 63 ms a frame, after 117 ms for the first |
| Round trip, from taking a frame to its answer | 55 to 69 ms (median) |
| Frames sent while paused | 0 |
| Errors in the page | none |

**For 30 minutes without a break,** a script streamed the sofa clip in a loop through the running
backend exactly as the page does (640 px JPEGs, one in flight, at most 15 a second), and sampled the
server's memory and CPU every 30 seconds:

| | Result |
|---|---|
| Frames sent and answered | 19,810 of 19,810, with no reconnections |
| Frames analysed | 11.0 a second, between 10.9 and 11.1 in every 30-second window |
| Round trip | median 49.9 ms, mean 50.3 ms, slowest 5% 65.5 ms, slowest 111 ms |
| Detector time | median 45.3 ms, mean 45.5 ms, slowest 5% 59.9 ms |
| Server memory | 103 MB at the start, 89 MB after 5 minutes, 86 MB at the end: no growth |
| Server CPU | about 4.9 of 12 cores while analysing |
| Machine load | 3.8 to 10.5 |
| People counted | 2 in 89% of frames, 1 in 11%, 3 in 64 frames |

The script, not the server, set the pace: it decoded every frame of the 2.7K video in Python before
sending it. The server answered in 50 ms, enough for 20 frames a second.

Nothing was written during either run: the data folder's `clips/` stayed empty, and the backend's
log has one line per connection (its address and camera name) and nothing about frames.

## Testing

| What | How | Result |
|---|---|---|
| Pipeline | `uv run pytest` in `pipeline/`: 24 new tests of decoding, empty scenes, one and many people, people, objects and pets from one pass, weak detections, boxes, TV screens, pets, timestamps, bad images, failing to load, cameras coming and going, and releasing them | 82 passed |
| Backend | `uv run pytest` in `backend/`: 27 new tests of a session from start to end, video times, takeover, bad frames, statuses and cameras, oversized and malicious JPEGs, a detector that fails to load, the origin check, access for strangers, contributors and the owner, and the real detector with nothing trained | 76 passed |
| Dashboard logic | `pnpm test` in `frontend/`: box placement and mirroring, counts, retry timing, closing codes | 6 passed |
| Monitor page | `pnpm test:browser` in `frontend/`: the built app in Chromium with a fake camera and backend. Nothing before Start, the counts and health, boxes lined up on a desktop and a phone, mirroring, choosing what to draw, pause and stop, reconnecting, being replaced, an unplugged camera coming back, a blocked camera, a video file timed by the video, and contributors kept out | 10 passed |
| Lint, formatting, types, builds | `ruff check`, `ruff format --check`, `pnpm lint`, `tsc --noEmit`, `pnpm build`, the phone build | clean |
| Real app | `./dev.sh`, the Monitor page in Chromium with a camera fed from recorded footage, and the 30-minute run | above |

Not tested: a physical camera (this machine has none, so every "camera" was Chromium's fake device
playing recorded footage), a real phone, the Docker image, and the hosted server with real
accounts (its rules are tested with the test client).

## Privacy and access

- **Frames stay in memory.** The browser keeps one frame at a time; the backend decodes it, runs
  the detector and lets it go. Frames are never written to disk, the database or the log.
  Observations are sent back; since people are followed, what they did is kept as history (times
  and postures, never pictures): see [HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md).
- **Nothing leaves the computer** apart from the one-time model download from GitHub.
- **Nothing starts by itself.** The camera turns on only after pressing Start, and the browser asks
  permission first. A status line always says whether frames are being analysed. Pause stops
  sending at once; Stop turns the camera off and closes the connection.
- **Owner only.** On the hosted server, invited contributors can't open the Monitor page, connect
  to `WS /monitor` (closed with 1008) or read `GET /monitor`. Browsers from other sites are refused.
- **Nobody is identified by the detector.** A person is a box. Naming people, from enrolled faces
  or by the owner, comes later and is in HUMAN_INTELLIGENCE.md.
- **Bad input is refused** before decoding: anything over 4 MB, not a JPEG, or whose header claims
  more than 1920 pixels a side (a small file can claim a huge image), with code 4400. Status
  messages over 100 characters are refused too.
- **One camera at a time.** A new connection takes over and closes the old one, so a forgotten
  window can't keep watching or slow the computer down.

## What came from the earlier research

The earlier home-monitoring research (not part of this project, and not needed to run it) used
Ultralytics YOLO26s with ByteTrack. What was taken, changed or left:

| From it | Here | Why |
|---|---|---|
| The idea of one COCO detector for people, furniture and pets | **Kept**, with more classes: all indoor ones, not 8 | One pass serves everything |
| YOLO26s at 480 px | **Rejected** for YOLOX-Tiny | AGPL-3.0, PyTorch, 3 times slower here; measured side by side above |
| Dropping people and pets inside a TV's box (80% inside, smaller than it) | **Kept for people**, same thresholds, on every frame. **Not for pets** | All 31 people it dropped were on a screen; the only pets it dropped were a real cat in a cat house taken for a TV |
| One animal seen as a cat and a dog: keep the stronger (85% overlap) | **Kept**, same threshold | A pet is counted once |
| Threshold 0.25 | **Changed** to 0.35 | Fewer wrong boxes on a dashboard. Precision and recall at each threshold are measured |
| Renaming "dining table" to "table" | **Not kept** | Labels stay COCO's, matching `class_id` |
| ByteTrack, posture, sleep, meals, TV watching, pet activity | **Not yet** | Tracking and activities come next; this is the layer they will read |
| Sending one 640 px JPEG at a time from the browser | Already this project's way, for Live | Reused from `/live` |
| Labelled public footage and its hand labels (CAVIAR, Charades, Pexels, Mixkit) | **Used for evaluation only**, read from where it is | Nothing copied into this project; held-out sets untouched |
| The way of scoring COCO (precision and recall at IoU 0.5, by group) | **Kept** | Comparable with its earlier figures |

## Limitations

- Accuracy is the detector's: small and distant people, small objects, partly hidden pets and the
  species of pets are the weak points, as measured above.
- Each frame stands alone here. Counts flicker when someone is missed for a frame. People are
  now followed across frames ([HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md)); objects are not.
- Only COCO's classes. See above for what that leaves out.
- A TV that isn't detected lets people on its screen through, and pets on a screen are always
  counted. Something taken for a TV, such as a window or a cat house, could hide a person inside it.
- One camera at a time per backend, from a browser tab. `cvdevice watch` reads a camera directly
  but isn't connected to the dashboard.
- The detector uses most of the processor's cores while it runs (about 5 of 12 at 11 frames a
  second here). On a shared machine that slows everything else; limiting OpenCV's threads would
  trade speed for that.
- Measured on one development laptop under other people's load, not on the target hardware.

## What comes next

| Next | Where it plugs in |
|---|---|
| **Tracking** people across frames: done, see [HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md). Objects next | Reads `Observation`s in order, by `timestamp_ms`. Adds a track number; the detector doesn't change |
| **Body points** for each person: done, see the same | Runs on the person boxes, instead of on the whole frame |
| **Who is using what** | Person boxes, hand points and object boxes of the same observation |
| **Where things are** | Object boxes over time, per `camera_id` |
| **Activities and routines** | Sequences of tracked observations |
| **More cameras** | `camera_id` is already in every observation; the backend's one-camera limit is the part to change |
| **The target hardware** | `cvdevice benchmark-scene` on it; ONNX Runtime or a smaller input if it needs more speed |

## Running and checking it

```sh
./start.sh                                 # then open http://localhost:3000/monitor

cd pipeline
uv run pytest && uv run ruff check . && uv run ruff format --check .
uv run cvdevice benchmark-scene some-video.mp4                # speed on this machine
uv run cvdevice watch --video some-video.mp4 --rate 5         # observations as JSON lines
uv run python evaluation/scene_coco.py ~/datasets/coco --images 500
uv run python evaluation/scene_videos.py FOOTAGE_FOLDER       # the labelled footage, if you have it

cd ../backend
uv run pytest && uv run ruff check . && uv run ruff format --check .

cd ../frontend
pnpm lint && pnpm exec tsc --noEmit && pnpm test
pnpm exec playwright install chromium      # once
pnpm test:browser
pnpm build && PHONE_BUILD=1 NEXT_PUBLIC_API_URL=/api pnpm build
```
