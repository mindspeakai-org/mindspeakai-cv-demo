# Activity and style recognition demo

Can a computer tell not just **what** you are doing, but **how you in particular** do it?

People comb their hair or brush their teeth in their own way: which hand they use, how fast, how
long each stroke is. This project records short clips of people doing everyday activities, learns
from them, and then watches a camera to answer, live:

| Question | Example answer | How |
|---|---|---|
| **Who** is there? | Sam | Their face |
| **What** are they doing? | Combing | How their body and hands move |
| **Whose style** is it? | Looks like Alex's | Movement only, never their face, clothes or the room |

Put together, they show when someone is imitating someone else: *the face says Sam, but the combing
looks like Alex's.* "Not sure" is always an allowed answer, because a wrong claim is worse than none.

The long-term goal is a small device at home that does this by itself, with no server, and that
understands the whole room: who is there, what is around them, and what they do with it. The first
steps of that are built: the **Monitor** page finds every person, household object and pet a
camera sees, with no training ([PERCEPTION.md](PERCEPTION.md)), and follows each person: who they
are, whether they are sitting, standing, walking or lying down, for how long, and what happened
while it watched ([HUMAN_INTELLIGENCE.md](HUMAN_INTELLIGENCE.md)). How reliable that is, measured on
labelled footage it was not tuned on, and how to test it live, is in [PHASE_9A.md](PHASE_9A.md);
what limits its accuracy, the detectors and classifiers compared, and what footage would help
most are in [PHASE_9A_1.md](PHASE_9A_1.md); the guided household data collection studio,
annotation tool, dataset integrity controls, posture training pipeline and scheduling benchmarks
are in [PHASE_9A_2.md](PHASE_9A_2.md) and [HOUSEHOLD_RECORDING_GUIDE.md](HOUSEHOLD_RECORDING_GUIDE.md).
What was checked before the first pilot in a real room, and what is still unproven, is in
[PHASE_9A_4.md](PHASE_9A_4.md). How it recognises people again and remembers them, with a 10-minute
demonstration to try, is in [PHASE_9B.md](PHASE_9B.md). It also says what people do with the things
around them, such as picking up a bottle and drinking, and why it thinks so: what was shown is in
[PHASE_9C.md](PHASE_9C.md), how it works in [ACTION_RECOGNITION.md](ACTION_RECOGNITION.md), and how to
demonstrate it in [ACTION_DEMO_GUIDE.md](ACTION_DEMO_GUIDE.md). When the bottle itself isn't found, it goes
by how somebody moves and what the pictures of them look like: [PHASE_9D.md](PHASE_9D.md) has what that
gained and what it costs, [MULTIMODAL_ACTION_RECOGNITION.md](MULTIMODAL_ACTION_RECOGNITION.md) how the
evidence is put together, and [ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md) how to teach it activities
of your own. Which objects it recognises, how, and what was measured is in
[PHASE_9D_1.md](PHASE_9D_1.md) and [OBJECT_RECOGNITION.md](OBJECT_RECOGNITION.md). To try it with objects of
your own, open the **Object Inspector** page: [OBJECT_INSPECTOR_GUIDE.md](OBJECT_INSPECTOR_GUIDE.md).
It is a working prototype, not yet accurate enough to depend on.

## How it works

```mermaid
flowchart LR
  camera[Camera] --> points[Body, hand and face points]
  points --> movement[Movement over 2 seconds]
  movement --> what[What: activity]
  movement --> style[Whose style]
  points --> who[Who: face]
  what --> answer[Live answer]
  style --> answer
  who --> answer
```

1. **Record** each person doing an activity many times, in short clips.
2. **Check** each clip: pretrained models find the body and hands, and bad takes are flagged.
3. **Train** small classifiers on the movement in the good clips. This takes no GPU.
4. **Recognise** live from a camera.

## How far along is it?

Everything above is built. What's missing is proof on our own recordings. So far it has only been
measured on public datasets:

| Test | Result |
|---|---|
| Hair brushing by strangers, in film and web video | 10 of 42 clips recognised, 2 of 120 others mistaken for it |
| Naming the person from movement alone, 8 people | 80% right, 4% wrong, the rest "not sure" |
| Natural movement wrongly called copying, 3 people | 0 of 630 clips |
| Perfect copies noticed, 3 people | 45% |

So it works best on people it has recorded, and it isn't a general recogniser. The limits are
explained in the [pipeline README](https://github.com/mindspeakai-org/mindspeakai-cv-pipeline), and
[PLAN.md](PLAN.md) has the full plan and what is left.

## What's in here

The code is in three other repositories, linked here as submodules:

| Folder | Repository | Role | Built with |
|---|---|---|---|
| `frontend/` | [mindspeakai-cv-frontend](https://github.com/mindspeakai-org/mindspeakai-cv-frontend) | The dashboard you use | Next.js |
| `backend/` | [mindspeakai-cv-backend](https://github.com/mindspeakai-org/mindspeakai-cv-backend) | API, storage, background work | FastAPI, SQLite |
| `pipeline/` | [mindspeakai-cv-pipeline](https://github.com/mindspeakai-org/mindspeakai-cv-pipeline) | Computer vision and training | MediaPipe, OpenCV, scikit-learn |

This one holds the plan, the scripts that start everything, and the server setup.

## Run it on your computer

Monitor accepts a webcam or a recorded video. Allow about 1.5 GB of disk space.
The demo runs on macOS and Linux. On Windows, use WSL. On Ubuntu, install `libgles2`
for MediaPipe if missing. The launcher can also use the x86-64 Mesa 2404 snap when installed.

**1. Install the tools:** [git](https://git-scm.com), [uv](https://docs.astral.sh/uv/) (it installs
Python for you), [Node.js](https://nodejs.org) 20.9 or newer, [pnpm](https://pnpm.io) and
[ffmpeg](https://ffmpeg.org). On a Mac with [Homebrew](https://brew.sh):

```sh
brew install git uv node pnpm ffmpeg
```

**2. Get the code**, including the three linked repositories:

```sh
git clone --recurse-submodules https://github.com/mindspeakai-org/mindspeakai-cv-demo.git
cd mindspeakai-cv-demo
```

**3. Start it:**

```sh
./start.sh
```

This one command installs what is missing, fetches and checks the models, checks this computer and
the saved data, builds the dashboard, and runs everything. If something is wrong it says what to do
about it. It restarts a part that stops, and Ctrl+C ends it all. The first start needs the internet
and downloads about 150 MB of Python packages, plus the dashboard's; after that it works offline.
Keep ports 8000 and 3000 free.

**To use it in your own home,** go on with [PILOT_QUICKSTART.md](PILOT_QUICKSTART.md).
(`./dev.sh` does the same for changing the code: it reloads as you edit.)

**4. Open http://localhost:3000/check** to see whether the camera and the computer are ready, then
**Monitor**. Under **Watch**, select **A video file** and
choose a short, consented recording with a full-body view, or use the camera.
Press **Start monitoring**. Try standing, sitting and walking, then stop and review
the timeline. Monitor keeps event history locally. Press Ctrl+C to stop both servers.
Open **Validation details** under the people to see how sure each posture is, boxes not yet
counted as people, the answer rate and round-trip times, and what the tracker did; **Download
log** saves those numbers (no pictures) to compare runs ([PHASE_9A.md](PHASE_9A.md#validation-mode)).

### Check the prototype without a camera

With the demo stopped, run these commands from the project root.

```sh
(cd frontend && pnpm install --frozen-lockfile && pnpm exec playwright install chromium)
./start.sh --check
```

The check uses a temporary database and plays a test pattern in Chromium through the real
Monitor page. It checks for inference results, loaded detector, pose and face models, and
completed playback. The first run may download model weights. There are no people in the
test pattern, so this checks connectivity and model loading only. Recognition accuracy
still needs testing on real recordings.

If a model or library is missing, `(cd pipeline && uv run cvdoctor)` lists everything monitoring
needs (Python packages, MediaPipe's `libGLESv2`, the detector, pose and face models) and how to
fix what isn't there. MediaPipe's library is found without setting any path: the system's, a Mesa
snap, or one that `cvdoctor --fetch-gles` unpacks without sudo on Debian and Ubuntu.
`cvdoctor --download` fetches the models now instead of on first use.

### Your first model

1. **Activities:** add `Combing` as an activity, and `Sitting still` as background. Background clips
   teach it what to ignore.
2. **People:** add yourself.
3. **Record:** choose yourself and `Combing`, and record 10 repetitions. Face the camera with your
   head, shoulders and hands in view. The first clip takes longer to check, because about 55 MB of
   pretrained models are downloaded.
4. Do the same for `Sitting still`.
5. **Clips:** replay some and check that the drawn lines follow your body.
6. **Train:** press the button. It needs at least 5 usable clips of each.
7. **Live:** start combing. It needs a couple of seconds of movement before it answers.
8. **Monitor** can recognise it too, across a room and beside everything else: on the Train page, press
   **Use in Monitor** under *Activities on the Monitor page*
   ([ACTIVITY_MODEL_GUIDE.md](ACTIVITY_MODEL_GUIDE.md)).

To see names and styles as well, record a second person doing the same activity (at least 5 usable
clips each), choose **Enrol face** for both on the People page, and train again.

For results you can trust, aim for 25 clips per person and activity over 2 or more separate days.
Clips from one sitting make it look better than it is.

### Look around a room

**Monitor** needs no recordings, training or enrolled faces. Press **Start monitoring** and it
draws a box round every person, household object and pet it sees, gives each person a number,
and shows their posture and for how long, whether the room is occupied, a timeline, and today's
totals for each person. People with an enrolled face are named, and named again when they come back;
you can name anyone else, or correct a name, from their card. Bottles, cups, phones and furniture get a
number too, and it says who reaches for, picks up, holds, appears to drink from or puts down which, with
the reasons under **Why**. It also says when somebody is possibly drinking, eating or combing their hair
though nothing is seen in their hand; **How activities are recognised** shows what that rests on, and
switches each way of recognising on or off. **Who is present** shows who is here
and who came and went; **History** on the People page shows what is remembered of someone. It can watch a video file instead of the camera; what it sees in
a video is kept apart from the household's history. The first start downloads the detector
(20 MB), the video model (15 MB), the pose model (9 MB) and the hand model (8 MB).

### If something goes wrong

| Problem | Try |
|---|---|
| `frontend`, `backend` or `pipeline` is empty | `git submodule update --init` |
| "Can't reach the backend" | Wait for `Uvicorn running` in the terminal, or read the error there |
| "Another backend is already using this data" | Stop the other `start.sh`, or the terminal it runs in |
| Port 3000 or 8000 is in use | Stop the other program that uses it |
| Every clip fails | Check that `ffmpeg -version` works |
| The camera is blocked | Allow it in the browser's site settings, then reload |
| You want to start again | Stop it and delete `backend/data/`. This erases every recording |

## Use it from a phone

On the same Wi-Fi as your computer. Stop `start.sh` first, because they share the same data.

```sh
./start.sh --phone
```

On Windows it first says how to let phones reach it.

1. Scan the code in the terminal with the phone's camera.
2. The browser warns about the certificate, because this computer made it. Choose to continue.
3. Tap Pair, then allow the camera when asked.
4. To keep it as an app, use "Add to Home Screen" in the browser's menu.

Only use it on a network you trust.

## Put it on the internet

Invited people record themselves from anywhere. They see only their own clips; you see everything,
train and use Live. The dashboard goes on Vercel and the API, with the pipeline inside it, on one
server with Docker. Both need addresses under one domain, such as `app.example.com` and
`api.example.com`: browsers block the sign-in cookie on a plain `vercel.app` address.

The Docker setup has not been built or run yet, so expect to fix small things.

**Before inviting anyone**, have the wording on the Join page checked for where they live: movement
and faces can count as biometric data. Decide how long recordings are kept, and use a server with an
encrypted disk.

1. Point `api.example.com` at the server, with ports 80 and 443 open.
2. On the server, clone this repository with its submodules, as above. Then, in its folder:

   ```sh
   cp .env.example .env              # and set both addresses
   docker compose up -d --build
   docker compose exec api python -m demo_api.hosted owner-link
   ```

3. Deploy the `frontend` repository to Vercel with `NEXT_PUBLIC_API_URL=https://api.example.com`,
   and give it the address `app.example.com`.
4. Open the owner link, add activities, then use **Invite someone** on the People page.

Lost a signed-in device? Add `--revoke` to the last command: it signs out every owner browser.

Nothing is backed up. If you add backups, deleting a person must reach those too.

## Run it on a device, with no server

```sh
(cd backend && uv run python -m demo_api.export ../bundle)     # after training
(cd pipeline && uv run cvdevice run ../bundle)                 # uses the camera
```

The bundle holds names and face measurements: treat it as personal data.

## Privacy

- Run locally, recordings stay on your computer, in `backend/data/`. Git ignores that folder.
- Only record people who agree, and tell them what it is for.
- Deleting a person deletes their clips, their household footage and its labels, their face
  measurements, their history, and any activity or style model that learned from them. A household
  posture model that learned from them is marked and no longer names them. If it is in use it stays
  in use until you train a new one or roll back.
- Nothing is sent anywhere while it runs. MediaPipe, which reads body poses, reports its use to Google
  by default; that is blocked (see [PHASE_9A_4.md](PHASE_9A_4.md#privacy-and-data-integrity)).
- Live camera frames are never saved, on Live or on Monitor. A few small pictures of a person with a raised
  hand wait in memory, for a second or so, until the video model has looked at them. Monitor keeps a history of times,
  postures and actions (who sat when, who drank from a cup, when the room was empty), never pictures,
  faces or body points. It names
  only people enrolled with consent, or whom you name. Unknown visitors stay anonymous and their
  faces are not kept. History is deleted after 30 days, with the person, or from the Monitor page.
- Face recognition here is for convenience, not security: a photo can fool it.

## Changing the code

Each linked folder is its own repository, and the link points at one exact commit. A fresh clone has
no branch checked out in them, so switch to one first:

```sh
cd backend
git switch main
# change things, run its checks, commit
git push
cd ..
git add backend && git commit -m "Update backend" && git push      # move the link
```

To get everyone else's changes, use `git pull --recurse-submodules`.

Each repository's README explains its code and how to run its checks.
