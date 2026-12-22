# Phase 9A.2: real-world data collection, household adaptation and performance optimisation

Phase 9A.2 turns MindSpeakAI into a practical, local-first household data collection,
human-in-the-loop annotation, dataset integrity, versioned posture training and performance
benchmarking prototype. All existing uncommitted Phase 9A / 9A.1 work, evaluation results and
model artifacts are preserved. Neither the consumed Phase 9A held-out dataset nor CAUCAFall was
used as a fresh independent benchmark.

> **Corrected in Phase 9A.4.** A walk through every step in a real browser, on real footage, found
> that several things below did not work as described then. Testing a model on kept-back footage did
> not exist; deleting a person left their household videos; and the `uncertainty` schedule's speed
> does not show in the running program. The corrected lines are marked. The rest, and what was done
> about it, is in [PHASE_9A_4.md](PHASE_9A_4.md).

## 1. Architecture changes

- **Pipeline (`pipeline/src/cvpipeline/`)**
  - [`scene.py`](pipeline/src/cvpipeline/scene.py): reusable resize/letterbox input buffers,
    `SceneDetector.warm_up()`, explicit `Observation` scheduling fields (`detector_ran`,
    `detector_reason`, `detector_age_ms`), and `DetectorScheduler` supporting `always`,
    `every_2`, `every_3`, `motion`, `uncertainty` and `adaptive` modes with bounded staleness
    (`max_skip_frames`, `max_skip_ms`).
  - [`tracking.py`](pipeline/src/cvpipeline/tracking.py): `Tracker.predict_only(now)` advances
    Kalman predictions on skipped detector frames without ever marking tracks `observed` or
    confirming tentative tracks from predictions.
  - [`room.py`](pipeline/src/cvpipeline/room.py): `Room.scheduler_hints()` feeds uncertainty and
    motion signals (`tentative`, `lost`, `crowded`, `unverified`, `min_confidence`, `max_speed`,
    `camera_moved`) to the scheduler. Skipped frames never verify candidates, never extend
    confirmed observation timestamps, and never run pose/face on unverified predicted boxes.
    Optional `POSE_STABLE` interval slows pose checks for verified, steady, stationary people.
  - [`dataset.py`](pipeline/src/cvpipeline/dataset.py): versioned dataset manifest
    (`schema_version = 1`), SHA-256 duplicate and near-duplicate detection, reproducible
    participant/session-safe splitting (`train`, `dev`, `val`, `test_sealed`) with locked
    sealed evaluation membership, optional room-disjoint grouping, leakage & consent audit,
    local zip export/import with checksum verification, and deletion impact reporting.
  - [`annotations.py`](pipeline/src/cvpipeline/annotations.py): strict ground-truth interval
    schema (`standing`, `sitting`, `walking`, `lying`, `bending`, `unknown`, `person_present`,
    `person_absent`), occlusion/visibility/uncertain/missed-person/bbox metadata, provenance
    enforcement (`human` or `ai_corrected` only; `ai_suggested` rejected as ground truth),
    split/merge interval helpers, explicit suggestion promotion, and `labels.csv` export
    compatible with `evaluation/human.py --split own`.
  - [`scenarios.py`](pipeline/src/cvpipeline/scenarios.py): 20-scenario guided recording
    protocol grounded in `PHASE_9A_1.md` and `compute_coverage()` readiness analytics.
  - [`posture_model.py`](pipeline/src/cvpipeline/posture_model.py): backward-compatible v1 (61
    features) and extended v2 (79 features: missing-landmark indicators, orientation, box
    geometry, furniture overlap, camera-compensated speed & deltas), NaN-safe inference, and
    temperature calibration.
  - [`posture_train.py`](pipeline/src/cvpipeline/posture_train.py): reproducible grouped-CV
    comparison (`rf_v1`, `rf_v2`, `extratrees_v2`, `hgb_v2`, hybrids vs rules), temperature
    calibration (ECE & Brier), conditional vs end-to-end scoring, regression/integrity gates,
    and pure-numpy JSON `ModelRegistry` with activation, deletion-impact tracking and rollback.
- **Backend (`backend/src/demo_api/`)**
  - [`household.py`](backend/src/demo_api/household.py): SQLite tables (`household_rooms`,
    `household_recordings`, `household_annotations`, `household_ai_suggestions`), local file
    storage under `<data_dir>/household/`, video quality inspection (duration, resolution, FPS,
    brightness/low-light, static-scene check), full `/dataset/*` REST API, on-demand AI
    suggestion generation, background posture training (strictly excluding `test_sealed`), and
    `/dataset/workflow` readiness summary.
  - [`app.py`](backend/src/demo_api/app.py): mounts `/dataset/*` router and flags trained
    posture models when a participant is deleted.
  - [`monitor.py`](backend/src/demo_api/monitor.py): warms up the detector on load and supports
    opt-in `MONITOR_DETECTOR_SCHEDULE` (`always` default; `uncertainty`, `every_2`, etc.).
- **Frontend (`frontend/src/`)**
  - [`/collect`](frontend/src/app/collect/page.tsx): 20-scenario guided recording studio
    (countdown, progress, retake, webcam/phone/upload, quality feedback), Coverage & Dataset
    dashboard (participants, rooms, cameras, class distribution, missing scenarios, readiness,
    reproducible splitting, leakage check, export/import, deletion with affected-model alerts),
    and Rooms setup.
  - [`/annotate`](frontend/src/app/annotate/page.tsx): frame-by-frame video annotation studio
    with playback speed, timeline lane, separate AI suggestions lane, bbox drawing, occlusion /
    visibility / uncertain / missed-person flags, split/merge, keyboard shortcuts (`Space`,
    `←`/`→`, `I`/`O`, `1`–`8`, `S`), SQLite persistence across reloads/restarts, and CSV export.
  - [`/`](frontend/src/app/page.tsx): 7-step Household Workflow readiness card showing model,
    dataset, camera, active version, evaluation F1, missing dependencies, deletion alerts and
    recommended next action.
  - [`/train`](frontend/src/app/train/page.tsx): Household Posture Model section showing
    versioned models, grouped CV metrics, gate pass/fail badges, deletion flags, train button,
    activate and rollback.

## 2. Data collection workflow & annotation schema

- All footage remains local in `backend/data/household/videos/<id>/` (ignored by git).
- Explicit consent is enforced on upload (`consent=true` required; HTTP 422 otherwise).
- Phone camera recording works through the existing `./phone.sh` flow and camera selector.
- Ground-truth intervals (`household_annotations`) are strictly separated from AI predictions
  (`household_ai_suggestions`). AI predictions never become ground truth unless a human clicks
  **Confirm**, recording `provenance = "ai_corrected"` and bumping `annotation_version`.
- *(Corrected: deleting a participant removed none of their household footage until Phase 9A.4,
  because recordings held names as free text.)* Deleting a recording or participant removes the video file, derived features directory,
  annotations, AI suggestions and manifest entry. Any model trained on that data is flagged
  `affected_by_deletion = true` so the user knows weights cannot selectively unlearn and must
  be rolled back or retrained.

## 3. Dataset splitting & leakage prevention

`split_dataset()` builds connected components across participant IDs (including multi-person
recordings), session IDs and SHA-256 checksums so recordings sharing any participant, session or
duplicate file never cross splits. Previously sealed `test_sealed` recordings (and any newly
added recordings touching sealed participants) stay locked when `keep_sealed=True`.
`check_leakage()` reports exact duplicate cross-split errors, participant/session leakage
errors, missing consent errors, and room-overlap warnings.

*(Since Phase 9A.4 a household splits by session, not by person: with two people, no test by person
is possible. The same people on another occasion is then a fair test of them, and says so.)*

## 4. Training methodology & dev validation

`posture_train.py` compares rules, `rf_v1`, `rf_v2`, `extratrees_v2` and `hgb_v2` using
`LeaveOneGroupOut` / `GroupKFold` by participant, reporting conditional accuracy separately
from unknown-penalised hybrid macro F1, plus temperature calibration (ECE / Brier).
Validated on 115 real poses across 2 GMDCSA24 development participants
([posture-train-dev.json](pipeline/evaluation/results/phase9a2/posture-train-dev.json)):

| Model | Feature set | Hybrid macro F1 | Conditional acc | Acc when known | Unknown | ECE (before → after) |
|---|---|---:|---:|---:|---:|---:|
| Rules | — | 0.729 | — | 0.752 | 0.052 | — |
| `rf_v1` | v1 (61) | 0.734 | 0.530 | 0.754 | 0.043 | 0.070 → 0.117 (T=0.85) |
| `rf_v2` | v2 (79) | 0.734 | 0.556 | 0.754 | 0.043 | 0.101 → 0.123 (T=0.85) |
| `extratrees_v2` | v2 (79) | **0.741** | **0.591** | 0.748 | 0.000 | 0.174 → 0.174 (T=0.70) |
| `hgb_v2` | v2 (79) | 0.731 | 0.478 | 0.743 | 0.017 | 0.104 → 0.110 (T=2.00) |

The shipped `builtin-9a1` model remains active because 2 GMDCSA24 participants are not real
household footage and too few for final calibration. No household accuracy improvement is
claimed without real household recordings.

## 5. Performance profiling & scheduling experiments

Hardware: Intel Core i5-1335U (10 cores, 12 threads), 5.8 GB RAM, WSL2, no GPU.
`onnxruntime` is not installed; inference uses OpenCV 5.1.0 DNN + MediaPipe 1.4.0.

### Stage profile (baseline, 120 frames/set, low load)

| Stage (mean ms) | Nobody | 1 person | 2 people | 7 people |
|---|---:|---:|---:|---:|
| JPEG decode | 0.6 | 0.9 | 0.8 | 1.0 |
| Preprocess (`_stretch` + blob) | 1.1 | 1.3 | 1.2 | 1.2 |
| **D-FINE-N 512 detection** | **60.7** | **44.4** | **48.0** | **48.0** |
| Tracking + room + flow | 3.1 | 2.2 | 2.9 | 1.6 |
| Pose (amortised) | 0.0 | 6.1 | 11.7 | 20.8 |
| Face recognition (amortised) | 0.0 | 1.1 | 2.4 | 1.5 |

D-FINE-N detection accounts for **72–92% of total inference time**.

### Speed comparison (clean isolated run, 120 frames/set, peak RSS 1,612.6 MB)

Saved in [bench-speed-clean.json](pipeline/evaluation/results/phase9a2/bench-speed-clean.json).

| Candidate | Nobody | 1 person | 2 people | 7 people | p50 / p95 (2p) | det_freq |
|---|---:|---:|---:|---:|---:|---:|
| `dfine_n_512_always` (baseline) | 13.09 | 9.60 | 8.38 | 10.36 | 107.4 / 209.1 ms | 1.000 |
| `dfine_n_512_every2` | 32.53 | 21.79 | 20.46 | 21.10 | 29.9 / 136.7 ms | 0.500 |
| `dfine_n_512_every3` | 50.59 | 31.01 | 28.65 | 31.07 | 3.6 / 111.6 ms | 0.333 |
| `dfine_n_512_motion` | 55.89 | 24.41 | 14.36 | 27.35 | 75.6 / 127.0 ms | 0.775 |
| **`dfine_n_512_uncertainty`** | **55.96** | **24.98** | **16.18** | **10.33** | **63.0 / 129.5 ms** | **0.667** |
| `dfine_n_512_adaptive` | 55.50 | 19.75 | 9.50 | 9.10 | 112.4 / 195.0 ms | 0.800 |
| `dfine_n_512_adaptive_pose1s` | 35.80 | 16.89 | 11.04 | 10.13 | 87.2 / 212.4 ms | 0.800 |
| `dfine_n_416_always` | 15.00 | 12.94 | 12.72 | 12.03 | 69.5 / 145.6 ms | 1.000 |
| `dfine_n_416_adaptive` | 61.33 | 17.77 | 16.45 | 12.73 | 58.9 / 126.0 ms | 0.800 |

### Dev accuracy trade-off (16 GMDCSA24 dev clips + 3 CAVIAR dev clips, fresh-only boxes)

Saved in [bench-accuracy-dev.json](pipeline/evaluation/results/phase9a2/bench-accuracy-dev.json).

| Candidate | 2p FPS | det_freq | Pres P / R | Box P / R (fresh) | ID sw | Delay | Macro F1 | Lying F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `dfine_n_512_always` | 8.38 | 1.000 | 1.000 / 0.937 | 0.739 / 0.785 | 0 | 600 ms | 0.755 | 0.850 |
| `dfine_n_512_every2` | 20.46 | 0.503 | 1.000 / 0.905 | 0.843 / 0.750 | 0 | 1140 ms | 0.724 | 0.788 |
| `dfine_n_512_every3` | 28.65 | 0.337 | 0.943 / 0.875 | 0.833 / 0.638 | 1 | 1360 ms | 0.641 | 0.774 |
| `dfine_n_512_motion` | 14.36 | 0.386 | 0.968 / 0.929 | 0.849 / 0.665 | 3 | 860 ms | 0.676 | 0.800 |
| **`dfine_n_512_uncertainty`** | **16.18** | **0.559** | **0.970 / 0.937** | **0.719 / 0.781** | **0** | **600 ms** | **0.701** | **0.817** |
| `dfine_n_416_always` | 12.72 | 1.000 | 1.000 / 0.881 | 0.671 / 0.642 | 0 | 1800 ms | 0.718 | 0.748 |

**Selection rationale:** `every_3` and `motion` caused identity switches (1 and 3) and large
recall drops; `every_2` and `dfine_n_416` doubled or tripled arrival delay.
**`dfine_n_512_uncertainty`** keeps **0 identity switches**, **600 ms arrival delay**,
identical **0.937 presence recall**, and **0.781 fresh box recall**, while reaching
**16.18 FPS** (1.93× baseline, clearing the 15 FPS stretch target) at **129.5 ms P95**.
Because macro F1 dipped 5.4 points on the 16-clip subset, `always` remains the default baseline
and `MONITOR_DETECTOR_SCHEDULE=uncertainty` is available opt-in until verified on real
household recordings.

## 6. Acceptance criteria

| Criterion | Status | Evidence / Note |
|---|---|---|
| Guided 20-scenario recording end to end | **PASS** | `/collect`, API, quality notes, Playwright test |
| Household videos can be imported | **PASS** | Upload form + `/dataset/import` verified |
| Annotations persist after restart | **PASS** | SQLite `TestClient` restart test + Playwright reload |
| Dataset splits reproducible & leak-free | **PASS** | Seeded split, locked `test_sealed`, leakage tests |
| Dataset readiness visible | **PASS** | `/collect` coverage tab + `/` 7-step workflow card |
| Training reproducible & rollback works | **PASS** | `posture_train.py`, `ModelRegistry`, gate checks, rollback |
| >= 10 FPS with 2 people (stretch 15 FPS) | **Corrected: benchmark only** | `uncertainty`: 16.18 FPS against 8.38 in the benchmark, but 10.74 against 10.65 in the running program (section 7) |
| P95 latency <= 300 ms | **PASS** | Benchmark: 129.5 ms (`uncertainty`), 209.1 ms (`always`). Running: **202 ms and 126 ms**, the other way round |
| Stable operation >= 30 minutes | **NOT RE-RUN** | Phase 9A.1 passed 30-min soak; re-run with `uncertainty` on real hardware recommended |
| No identity/history transfers | **PASS (dev)** | 0 ID switches for `always`, `every_2`, `uncertainty`, `416` |
| Presence precision >= 95% | **NOT EVALUATED** | No fresh household evaluation set collected yet |
| Presence recall >= 90% | **NOT EVALUATED** | No fresh household evaluation set collected yet |
| Box precision >= 95% | **NOT EVALUATED** | No fresh household evaluation set collected yet |
| Box recall >= 90% | **NOT EVALUATED** | No fresh household evaluation set collected yet |
| Posture macro F1 >= 85% | **NOT EVALUATED** | No fresh household evaluation set collected yet |
| Lying F1 >= 80% | **NOT EVALUATED** | No fresh household evaluation set collected yet |

## 7. End-to-end validation on real `t1` development footage

Executed against the real FastAPI app, SQLite database, `dfine_n@512` detector, MediaPipe pose
landmarker, and `ModelRegistry` using **21 real development clips across 12 distinct people**
from `/home/masa84/t1` (GMDCSA24 Subjects 1 & 2 + Stage 2 dev clips; zero consumed `test`/`fresh`
or unused holdout footage). Full output:
[e2e-t1-validation.json](pipeline/evaluation/results/phase9a2/e2e-t1-validation.json).

Two real bugs were caught and fixed during this run:

1. **Degenerate clamped bbox on suggestion promotion** — Kalman prediction past the frame edge
   during a skipped frame could clamp to `x1 == x2`, causing `accept_suggestion` to reject with
   HTTP 422. Fixed in `household.py` (`generate_suggestions`) and `annotations.py`
   (`promote_suggestion`).
2. **`test_sealed` growth on re-split** — Re-running `split_dataset(keep_sealed=True)` could pull
   additional recordings into an already-sealed `test_sealed` split if its share was below
   target. Fixed in `dataset.py` so locked `test_sealed` only keeps existing sealed entries and
   recordings touching their participants/sessions/hashes.

Measured results from the passing run:

- Consent gate (HTTP 422), SHA-256 duplicate detection, zip export, backend restart persistence,
  and participant-disjoint splitting (`ok: true`, `train: 7, dev: 5, val: 2, test_sealed: 7`,
  `test_sealed` locked across re-split, 1 room-overlap warning): **all PASS**.
- AI suggestions: `3` generated, `0` auto-promoted, explicit confirm recorded
  `provenance = "ai_corrected"`.
- Real background posture training (`466` poses, `10` participant groups, `test_sealed` strictly
  excluded, 2 classes present in the sampled dev subset):
  - Rules macro F1: `0.451`
  - `rf_v1`: hybrid F1 `0.675`, cond acc `0.700`, ECE `0.144 → 0.126` (`T=2.0`)
  - `rf_v2`: hybrid F1 `0.656`, cond acc `0.633`, ECE `0.134 → 0.064` (`T=2.0`)
  - `extratrees_v2` (selected): hybrid F1 **`0.712`**, cond acc **`0.740`**, ECE `0.094 → 0.087`
    (`T=1.25`), all 6 gates **PASS**
  - `hgb_v2`: hybrid F1 `0.656`, cond acc `0.644`, ECE `0.354 → 0.331` (`T=2.0`)
- Recording deletion flagged `1` affected model (`retrain_recommended: true`); rollback restored
  `builtin-9a1`.
- Exported `labels.csv` (29 spans) scored cleanly via `evaluation/human.py --split own`
  (macro F1 `0.571`).
- Real WebSocket `/monitor` test (`pexels_4008311.mp4`, 99 frames after warm-up, JPEG + SQLite
  history): `always` `10.65 FPS` (`99/99` detector runs, p50 `84.9 ms`, p95 `126.0 ms`, `3`
  segments, `10` events) vs `uncertainty` `10.74 FPS` (`69/99` detector runs, `30` predicted-only
  frames, p50 `103.4 ms`, p95 `202.2 ms`, identical `3` segments and `10` events).

## 8. Reproduction commands

```sh
# Tests
backend/.venv/bin/pytest pipeline/tests -q
backend/.venv/bin/pytest backend/tests -q
(cd frontend && pnpm test && pnpm exec tsc --noEmit && pnpm lint && pnpm build)
(cd frontend && pnpm exec playwright test e2e/collect.spec.ts --workers=1)
./dev.sh --check

# Benchmarks (development footage only)
backend/.venv/bin/python pipeline/evaluation/benchmark_9a2.py /home/masa84/t1 \
  --out pipeline/evaluation/results/phase9a2/bench-speed-clean.json --frames 120

# Run server with opt-in uncertainty detector scheduling
MONITOR_DETECTOR_SCHEDULE=uncertainty ./start.sh
```

## 9. Remaining blockers before Phase 9B

- Real household recordings across multiple consenting participants, rooms, lighting conditions,
  blankets, bending, hidden-leg sitting/standing, and empty rooms (see
  [HOUSEHOLD_RECORDING_GUIDE.md](HOUSEHOLD_RECORDING_GUIDE.md)).
- Double-annotated subset (20%) to measure inter-annotator agreement on own footage.
- Re-running the 30-minute soak test with `MONITOR_DETECTOR_SCHEDULE=uncertainty` on the target
  hardware once selected.
- Meeting recognition targets on the sealed household final evaluation split (by participant).
