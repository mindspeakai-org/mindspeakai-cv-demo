# Activity models: which there are, and how to teach your own

The **Monitor** page recognises some activities with models that come with the program. It can also
learn activities of your own, such as *watering plants* or *brushing teeth*, from short clips you record.
How the answers are put together is in
[MULTIMODAL_ACTION_RECOGNITION.md](MULTIMODAL_ACTION_RECOGNITION.md). What was measured is in
[PHASE_9D.md](PHASE_9D.md).

- [Teach an activity](#teach-an-activity)
- [What the checks mean](#what-the-checks-mean)
- [Switch it on, off or back](#switch-it-on-off-or-back)
- [What is kept, and deleting it](#what-is-kept-and-deleting-it)
- [The models that come with it](#the-models-that-come-with-it)
- [What no model was taught](#what-no-model-was-taught)
- [Teach the models that come with it again](#teach-the-models-that-come-with-it-again)

## Teach an activity

This runs on your computer, without a graphics card. Allow an hour, most of it for recording.

**Expect to try more than once, and record more rather than less.** Nothing in the program is written
for one activity or another: a new one is learned from your clips alone, by a small layer over what the
video model sees in them. How well that works was measured on film clips, each of fourteen activities
in turn as the new one, looked for in films it had never seen
(`pipeline/evaluation/taught_actions.py`):

| Taught with | Recognised, in a clip | Recognised, as Monitor tells it | Clips of other activities taken for it | Told while something else went on |
|---|---|---|---|---|
| 8 clips | 38% | 33% | 1% | About once in 8 minutes |
| 16 clips | 58% | 51% | 3% | About once in 3 minutes |

More clips find it more often, and say it wrongly more often too. Monitoring goes on for hours, so the
last column is the one to mind: recording what people were really doing when it was wrong, as a
background activity, is what brings it down.

It differs a great deal by activity. From 8 clips, brushing hair and pouring were recognised in about
four clips of five, chewing and clapping in two of three; waving, throwing and punching in about one of
ten. Before this version it learned from how somebody moves instead, and recognised 4 of 31 film clips
of hair brushing.

Those are film scenes of strangers, each clip somebody else. It learns best from the same few people,
doing it in their own way, many times. No household has recorded an activity yet, so how well that works
isn't known.

Good activities are ones that look like themselves for **four seconds or more**: what the arms do, and
what is in the hands. It sees a square round the upper body, so what is held and a little of the room
count too. Record where the Monitor's camera will be. It never learns who somebody is.

**Other activities come with it.** A few clips from one home can't show everything else that people do,
so each training also tells your activities from 350 film clips of fourteen others, kept as numbers
(`activity_library.npz`). If some of those films show the very thing you teach, it notices, leaves them
out, and says so under the version.

| # | Page | Do this |
|---|---|---|
| 1 | **Activities** | Add its name, as *Something to recognise*. Add two or three everyday things as *Background, not an activity*: sitting still, touching your face, moving things on a table |
| 2 | **People** | Add who is going to do it, once they agree |
| 3 | **Record** | Choose that person and the activity. Record 10 takes of 5 seconds, with the head, both shoulders and both hands in view, from about where the Monitor's camera will be |
| 4 | **Record** | Do the same for each background activity. They are what it is told apart from |
| 5 | **Record** | Do 3 and 4 again **another time**, best on another day, in other clothes |
| 6 | **Clips** | Play some. If one begins late or ends early, set **Which part shows the activity**: pause where it starts and press **Here**, the same where it ends, then **Use this part**. Press **Don't use this clip** for a bad one |
| 7 | **Train** | Once no clip says *Checking*, press **Train the model**. It watches every clip again, which takes about a second for each. A clip is ready after about twice its length |
| 8 | **Train** | Read what is under **Activities on the Monitor page**: how many clips it recognised, and how often everyday movement, and other activities from films, were taken for the activity |
| 9 | **Train** | Press **Use in Monitor** |
| 10 | **Monitor** | Do the activity before the camera. After three to four seconds the card says *Possibly doing "Watering plants"* |

The clip must show one person. With somebody else in view for more than a tenth of it, it is refused, so
that nobody's movement is learned as somebody else's. Whose clip it is, is chosen when it is recorded.

Training needs at least 5 usable clips of one activity. The Live page, which the same clips and the
same button also teach, needs 5 of something else as well; it looks at one person close to the camera,
and replaces what it knew. For Monitor, each training makes a new **version**, and nothing changes there
until you switch one on.

It is always said as *possibly*. It rests on one kind of evidence, the pictures, and nobody
has measured how often that is right in your home. While a version is switched on, the video model
watches whoever is in view, hands up or not: two people at once, and more in turn, so with three or more
an activity may come and go. It needs the person's shoulders in view: somebody seen from behind, or
only as a head, isn't watched.

It looks at somebody for 6.4 seconds at a time and then begins anew, in a clip as in front of the
camera. What it makes of a longer look drifts: on the same film clips of other activities, it was taken
for the taught one in 1 to 4% of the moments after the eighth second when it began anew, and in 7 to
20% when it didn't.

## What the checks mean

Before it learns from all the clips, it is tested on clips it was kept from seeing. A version passes if:

| Check | Passes when |
|---|---|
| Recognised | At least 60% of the clips of **each** activity were |
| Everyday movement | There were at least 5 background clips from your home to test with. The films don't count: they aren't of your rooms |
| False alarms | At most 5% of those were taken for an activity, and at most 5% of the film clips of other activities |
| Another day | It could be tested on a sitting it hadn't learned from. That needs two of each |

One that fails says why, and has the button **Use anyway** instead, which asks again. It is there for trying
things out. A result from one sitting always looks better than it is.

**If it isn't recognised,** record more takes from where the camera will be, and keep the hands in view.
**If it is said when nobody does it,** record what they were really doing as a background activity, and
train again. That helps more than recording the activity again.

## Switch it on, off or back

All on the **Train** page, for the owner only. It counts from the next picture, without a restart.

| Button | What it does |
|---|---|
| **Use in Monitor** | Uses that version. One at a time: a version knows every activity it was taught |
| **Switch off** | Uses none. The activities that come with the program go on |
| **Back to the one before** | Uses the version that was on before, if it can still be trusted |
| **Delete** | Removes a version. If it was on, the one before it is used again |

The same can be done without the page:

```sh
curl http://127.0.0.1:8000/activity-models
curl -X POST http://127.0.0.1:8000/activity-models/VERSION/activate     # ?force=true: though it failed
curl -X POST http://127.0.0.1:8000/activity-models/none/activate        # off
curl -X POST http://127.0.0.1:8000/activity-models/rollback
curl -X DELETE http://127.0.0.1:8000/activity-models/VERSION
```

To see it by itself, open **How activities are recognised** on the Monitor page and switch the other ways
off. It needs **Video model**.

## What is kept, and deleting it

- The clips and their body points stay in `backend/data/`, as before. The versions are beside them, in
  `backend/data/activity_models/`. Git ignores both, and nothing is sent anywhere.
- A version holds numbers worked out from pictures of the people in the clips, so it is personal
  data. **Deleting a person deletes every version that learned from them.** The pictures themselves are
  looked at during training and never kept.
- **Deleting a clip** marks the versions that learned from it. One that is on stays on until you train
  again, but it can't be switched on again without being asked twice, and going back skips it.
- A name such as *Watering plants* is shown on the page and kept in the history, which is
  deleted as all of it is. It isn't in the report that can be sent for help.
- It never says who somebody is. Names come from faces, or from you, and from nothing else.
- A version is a file of plain numbers (`model.json`). One taught before this version of the program
  learned from movement, and asks to be taught again.

## The models that come with it

| Model | What it is for | Size | Licence | Where it is |
|---|---|---|---|---|
| **MoViNet-A0-Stream** | What a few seconds of pictures look like, in 600 classes | 15 MB | Apache-2.0 | Downloaded |
| **Its head** (`video_head.json`) | Turns the 600 answers into drinking, eating, combing hair and others | 0.1 MB | Taught here, from HMDB51 (CC BY 4.0) | In the pipeline |
| **Movement forest** (`movement_model.json`) | Hand to the mouth, combing hair, waving, from body points | 0.4 MB | Taught here, from HMDB51 (CC BY 4.0) | In the pipeline |
| **Other activities** (`activity_library.npz`) | What activities taught at home are told from: the video model's answers to 350 film clips of fourteen activities. Numbers, no pictures | 1.5 MB | Made here, from HMDB51 (CC BY 4.0) | In the pipeline |

The first is fetched with the others by `./start.sh`, or by itself:

```sh
cd pipeline
uv run cvdoctor --download      # fetches what is missing and checks each file's SHA-256
uv run cvdoctor                 # says what is there
```

It is kept in `~/.cache/cvpipeline/models`, never in the repository. **It is optional.** If it is
missing or can't be read, everything else goes on, and **Health** on the Monitor page says so.

**Where it comes from.** Google published MoViNet and its weights, trained on Kinetics-600, under
Apache-2.0 ([paper](https://arxiv.org/abs/2103.11511),
[code](https://github.com/tensorflow/models/tree/master/official/projects/movinet)). They were carried
over to PyTorch by [Atze00/MoViNet-pytorch](https://github.com/Atze00/MoViNet-pytorch) (MIT), to LiteRT by
[litert-community](https://huggingface.co/litert-community/MoViNet-A0-Stream-LiteRT) (Apache-2.0), and to
the ONNX file used here by
[mlboydaisuke](https://huggingface.co/mlboydaisuke/MoViNet-A0-Stream-OpenVINO) (Apache-2.0). The program
pins one revision of that file and its checksum. Kinetics is a list of YouTube videos under their own
terms. None of them is included or needed.

**HMDB51**, which taught the two small parts: H. Kuehne, H. Jhuang, E. Garrote, T. Poggio and T. Serre,
*HMDB: A Large Video Database for Human Motion Recognition*, ICCV 2011. They hold numbers only, no
picture and nobody's face.

## What no model was taught

No clips with labels that may be used were found for these, so no model claims them:

| | Instead |
|---|---|
| **Brushing teeth** | Teach it as an activity of your own. Until then it is *a hand at the mouth* or *hand going to the mouth again and again* |
| **Reaching, picking up, putting down, carrying** | Told by the rules, when the thing is seen |
| **Bending** | Told as a posture |
| **A hand or a phone at the ear** | Told by a rule from where the hand is |
| **Reading, using a laptop, using a phone** | Told by the rules, when the thing is seen |
| **Scratching the head** | *Hand moving about the head* |

The video model has classes for reading, phoning and brushing teeth. On ordinary home footage it called a
phone call *reading*, and saw phones where somebody drank. So they aren't used. They
can still be seen under *Looks most like*, on the Monitor page.

## Teach the models that come with it again

Only for changing the program. It needs HMDB51's clips and about 3 minutes. Films in
`evaluation/split.json` under `test` are reserved, and are never opened.

```sh
cd pipeline
DATA=~/datasets/hmdb51            # with videos/<class>/*.avi and landmarks/
CACHE=/somewhere/outside/the/repository

for part in 0 1 2 3 4 5; do       # numbers only, no pictures
  uv run python evaluation/action_learning.py watch $DATA $CACHE --part $part --of 6 &
done; wait
uv run python evaluation/action_learning.py learn $CACHE --out $CACHE/report.json --folds $CACHE/folds --save
```

`--save` writes both files into the package. `--folds` writes models that never saw a given film, for
measuring the whole program fairly:

```sh
uv run python evaluation/actions_compare.py clips $DATA $CACHE/folds $CACHE/result.json
uv run python evaluation/actions_compare.py table $CACHE/result.json
```

That is Phase 9C's 64 scenes. With `--all` it is every development scene, which takes some two hours. `--part 0
--of 6` and so on splits it over several processes, each of which needs 700 MB of memory.

The film clips that activities taught at home are told from are made from the same cache, and how well
teaching then works is measured on films neither a model nor its library saw:

```sh
uv run python evaluation/action_learning.py library $CACHE
uv run python evaluation/taught_actions.py $CACHE --out $CACHE/taught.json
```

If you change what a taught activity learns from (the video model, how its pictures are cut, or
`video_actions.squash`), raise `FEATURES` in `custom.py`, so that older versions of taught activities ask
to be taught again instead of guessing.

**What was tried for movement.** A random forest and extremely randomised trees did equally well on the same
clips and splits, so the one the program already had a reader for was kept. From body points alone,
drinking, eating and smoking couldn't be told apart, so the forest only says *hand to the mouth*. A
graph network (ST-GCN++) had done better than hand-made numbers in
[earlier research](https://github.com/mindspeakai-org/mindspeakai-cv-pipeline/blob/main/evaluation/REPORT.md),
but its weights may be used for research only. A temporal convolutional network would have to learn
everything from some 1,200 short clips. Neither was trained: the video model already brings what it
learned from hundreds of thousands.
