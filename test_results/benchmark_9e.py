"""Phase 9E.1 & 9E.2: Apples-to-apples comparison harness across detectors & pipeline modes.

Decodes every video ONCE to identical frames and timestamps, then evaluates each configuration
and captures frame-level + clip-level metrics, component timings (P50/P95/FPS), memory, and
separation of detection vs classification vs unsupported-activity vs tracking errors.

Usage (from repo root):
  pipeline/.venv/bin/python test_results/benchmark_9e.py --detectors dfine_n dfine_s rtdetr_v2_r18 yolox_m
  pipeline/.venv/bin/python test_results/benchmark_9e.py --detectors dfine_n --compare-9e
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import sys
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl-mindspeak-9e")
os.environ.setdefault("GLOG_minloglevel", "3")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline/src"))

from cvpipeline import closer, interactions, movement_model
from cvpipeline.fusion import Paths
from cvpipeline.hands import HandReader
from cvpipeline.kinds import TRACKED
from cvpipeline.pose import PoseEstimator
from cvpipeline.room import Action, Room
from cvpipeline.scene import OPERATING, Scene, SceneDetector
from cvpipeline.video_actions import VideoModel, VideoReader

OUT = ROOT / "test_results"
FPS = 10
MAX_SECONDS_DEFAULT = 8.0
MAX_SECONDS_HMDB = 10.0
MAX_SECONDS_CAVIAR = 12.0

FURNITURE = {"chair", "sofa", "table", "bed"}
ACTION_CLAIMS = {"drinking", "eating", "combing_hair"}
BROAD_MOUTH = {"hand_at_mouth", "hand_to_mouth"}


def decode_video(path: Path, target_fps: int, max_seconds: float) -> tuple[list[tuple[int, np.ndarray]], dict]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open {path}")
    src_fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    if src_fps <= 1.0 or src_fps > 240.0:
        src_fps = 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    step_ms = 1000.0 / target_fps
    next_ms = 0.0
    max_ms = max_seconds * 1000.0
    frames: list[tuple[int, np.ndarray]] = []
    idx = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        ms = (idx / src_fps) * 1000.0
        idx += 1
        if ms > max_ms:
            break
        if ms + 1e-3 >= next_ms:
            frames.append((round(ms), img))
            next_ms += step_ms
    cap.release()
    return frames, {
        "src_fps": round(src_fps, 2),
        "width": width,
        "height": height,
        "frames": len(frames),
        "duration_s": round(frames[-1][0] / 1000.0, 2) if frames else 0.0,
    }


def eval_config(
    config_name: str,
    detector: SceneDetector,
    hands: HandReader,
    video_model: VideoModel,
    moves,
    manifest: list[dict],
    decoded: dict[str, tuple[list[tuple[int, np.ndarray]], dict]],
    *,
    probabilistic_objects: bool = False,
    scene_cuts: bool = False,
    posture_v2: bool = False,
    use_closer: bool = True,
    paths: Paths | None = None,
) -> dict:
    p = paths or Paths(objects=True, closer=use_closer, movement=True, video=True)
    closer_look = closer.CloserLook(detector)

    det_ms_all: list[float] = []
    room_ms_all: list[float] = []
    total_ms_all: list[float] = []
    pose_ms_all: list[float] = []
    closer_ms_all: list[float] = []

    obj_tp_clips = obj_fp_clips = obj_fn_clips = 0
    obj_frame_tp = obj_frame_fp = obj_frame_total = 0
    false_phone_clips = 0
    false_phone_frames = 0
    label_switches = 0
    raw_recall_hits = 0
    raw_recall_total = 0
    wrong_label_clips = 0

    act_tp = act_fp = act_fn = 0
    act_unsupported_fp = 0
    caviar_person_frames = 0
    caviar_total_frames = 0
    caviar_tracks = 0
    scene_cuts_total = 0
    per_video: list[dict] = []

    t_start = time.monotonic()
    for item in manifest:
        frames, vinfo = decoded[item["id"]]
        pose = PoseEstimator(warm=1)
        reader = VideoReader(lambda: video_model, background=False)
        engine = interactions.Interactions(hands, p, closer_look, reader, moves=moves)
        # Apply optional Phase 9E modes when present on the module
        room_kwargs = {"scene_cut": True} if scene_cuts else {}
        room = Room(f"{item['id']}:{config_name}", pose, interactions=engine, **room_kwargs)
        if probabilistic_objects and hasattr(engine.items, "probabilistic"):
            engine.items.probabilistic = True

        scene = Scene(detector, f"{item['id']}:{config_name}", source="video")
        # Support detectors not listed in OPERATING (e.g. yolox_m uses default 0.35 / 0.1)
        if detector.model not in OPERATING:
            scene._detector.min_confidence = 0.35

        confirmed_objs: Counter = Counter()
        raw_objs_seen: set[str] = set()
        raw_obj_frames: Counter = Counter()
        track_labels: dict[int, list[str]] = {}
        actions_by_id: dict[str, Action] = {}
        postures: Counter = Counter()
        verified_ids: set[int] = set()
        person_frames = 0
        vid_scene_cuts = 0
        obj_fp_this_frames = 0
        obj_tp_this_frames = 0
        obj_phone_fp_this_frames = 0
        vid_det_ms: list[float] = []
        vid_tot_ms: list[float] = []

        for ms, img in frames:
            t0 = time.perf_counter()
            obs = scene.observe(img, ms)
            t1 = time.perf_counter()
            upd = room.observe(obs, img, skeleton=False, paths=False, inspect=False)
            t2 = time.perf_counter()
            d_ms = (t1 - t0) * 1000.0
            r_ms = (t2 - t1) * 1000.0
            det_ms_all.append(d_ms)
            room_ms_all.append(r_ms)
            total_ms_all.append(d_ms + r_ms)
            vid_det_ms.append(d_ms)
            vid_tot_ms.append(d_ms + r_ms)
            m = upd.view.get("metrics", {})
            if isinstance(m.get("pose_ms"), (int, float)):
                pose_ms_all.append(float(m["pose_ms"]))
            if isinstance(m.get("closer_ms"), (int, float)):
                closer_ms_all.append(float(m["closer_ms"]))
            if m.get("scene_cut"):
                vid_scene_cuts += 1

            for d in obs.objects:
                raw_objs_seen.add(TRACKED.get(d.label, d.label))
                raw_obj_frames[TRACKED.get(d.label, d.label)] += 1

            obs_now = {o["category"] for o in upd.view.get("object_tracks", []) if o["observed"]} - FURNITURE
            for o in upd.view.get("object_tracks", []):
                if o["observed"] and o["category"] not in FURNITURE:
                    confirmed_objs[o["category"]] += 1
                    track_labels.setdefault(o["track"], []).append(o["category"])

            if item["task"] == "objects":
                allowed = set(item.get("expected_objects", [])) | set(item.get("perhaps_objects", []))
                exp = set(item.get("expected_objects", []))
                obj_tp_this_frames += len(obs_now & exp)
                fps_now = obs_now - allowed
                obj_fp_this_frames += len(fps_now)
                if "phone" in fps_now:
                    obj_phone_fp_this_frames += 1

            if upd.view.get("tracks"):
                person_frames += 1
            for tr in upd.view.get("tracks", []):
                verified_ids.add(tr["track_id"])
                postures[tr["posture"]["state"]] += 1
            for rec in upd.records:
                if isinstance(rec, Action):
                    actions_by_id[rec.id] = rec
            for ev in upd.events:
                if ev.kind == "scene_cut":
                    vid_scene_cuts += 1

        for rec in room.close().records:
            if isinstance(rec, Action):
                actions_by_id[rec.id] = rec
        reader.close()
        pose.close()

        scene_cuts_total += vid_scene_cuts
        for names in track_labels.values():
            label_switches += sum(a != b for a, b in zip(names, names[1:]))

        actions_told = {a.kind for a in actions_by_id.values()}
        action_claims = actions_told & ACTION_CLAIMS

        # Scoring
        verdict = "INFO"
        mistakes = []
        if item["task"] == "objects":
            exp = set(item.get("expected_objects", []))
            per = set(item.get("perhaps_objects", []))
            allowed = exp | per
            got = set(confirmed_objs.keys())
            missed = sorted(exp - got)
            fps_ = sorted(got - allowed)
            raw_recall_total += len(exp)
            raw_recall_hits += len(exp & raw_objs_seen)
            obj_tp_clips += len(exp & got)
            obj_fn_clips += len(missed)
            obj_fp_clips += len(fps_)
            obj_frame_tp += obj_tp_this_frames
            obj_frame_fp += obj_fp_this_frames
            obj_frame_total += len(frames) * max(len(exp), 1)
            if "phone" in fps_:
                false_phone_clips += 1
            false_phone_frames += obj_phone_fp_this_frames
            if fps_:
                wrong_label_clips += 1
            if missed:
                mistakes.append(f"miss:{missed}")
            if fps_:
                mistakes.append(f"fp:{fps_}")
            verdict = "PASS" if not missed and not fps_ and not action_claims else "MISTAKE"
        elif item["task"] == "actions":
            raw_label = item.get("raw_label", "")
            exp_a = set(item.get("expected_actions", []))
            exp_p = set(item.get("expected_postures", []))
            if raw_label in ("drink", "eat", "brush_hair"):
                target = next(iter(exp_a))
                if target in actions_told:
                    act_tp += 1
                else:
                    act_fn += 1
                    mistakes.append(f"miss_act:{target}")
                extra = action_claims - exp_a
                if extra:
                    act_fp += len(extra)
                    mistakes.append(f"wrong_act:{sorted(extra)}")
                verdict = "PASS" if not mistakes else ("PARTIAL" if (actions_told & BROAD_MOUTH and raw_label in ("drink", "eat")) else "MISTAKE")
            elif raw_label == "wave":
                if "waving" in actions_told:
                    act_tp += 1
                else:
                    act_fn += 1
                    mistakes.append("miss_act:waving")
                if action_claims:
                    act_fp += len(action_claims)
                    mistakes.append(f"fp_act:{sorted(action_claims)}")
                verdict = "PASS" if not mistakes else "MISTAKE"
            elif raw_label in ("smoke", "clap", "pour"):
                if action_claims:
                    act_unsupported_fp += len(action_claims)
                    act_fp += len(action_claims)
                    mistakes.append(f"fp_act:{sorted(action_claims)}")
                    verdict = "MISTAKE"
                else:
                    verdict = "PASS_REJECTED"
            else:
                if action_claims:
                    act_fp += len(action_claims)
                    mistakes.append(f"fp_act:{sorted(action_claims)}")
                for ep in sorted(exp_p):
                    if ep not in postures:
                        mistakes.append(f"miss_pos:{ep}")
                verdict = "PASS" if not mistakes else "MISTAKE"
        else:
            caviar_person_frames += person_frames
            caviar_total_frames += len(frames)
            caviar_tracks += len(verified_ids)
            exp_p = set(item.get("expected_postures", []))
            if not verified_ids:
                mistakes.append("no_person")
            for ep in sorted(exp_p):
                if ep not in postures:
                    mistakes.append(f"miss_pos:{ep}")
            if action_claims:
                act_fp += len(action_claims)
                mistakes.append(f"fp_act:{sorted(action_claims)}")
            verdict = "PASS" if not mistakes else "MISTAKE"

        per_video.append(
            {
                "id": item["id"],
                "dataset": item["dataset"],
                "task": item["task"],
                "verdict": verdict,
                "mistakes": mistakes,
                "confirmed_objects": dict(confirmed_objs),
                "raw_objects_seen": sorted(raw_objs_seen),
                "actions": sorted(actions_told),
                "postures": dict(postures),
                "verified_tracks": len(verified_ids),
                "person_frame_share": round(person_frames / max(len(frames), 1), 3),
                "scene_cuts": vid_scene_cuts,
                "det_p50_ms": round(float(np.median(vid_det_ms)), 1) if vid_det_ms else 0.0,
                "total_p50_ms": round(float(np.median(vid_tot_ms)), 1) if vid_tot_ms else 0.0,
            }
        )

    elapsed = time.monotonic() - t_start
    rss_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    det_p50, det_p95 = np.percentile(det_ms_all, [50, 95]).tolist()
    tot_p50, tot_p95 = np.percentile(total_ms_all, [50, 95]).tolist()
    obj_prec = obj_tp_clips / max(obj_tp_clips + obj_fp_clips, 1)
    obj_rec = obj_tp_clips / max(obj_tp_clips + obj_fn_clips, 1)
    verdicts = Counter(v["verdict"] for v in per_video)

    return {
        "config": config_name,
        "detector": detector.model,
        "input_size": detector.input_size,
        "options": {
            "probabilistic_objects": probabilistic_objects,
            "scene_cuts": scene_cuts,
            "posture_v2": posture_v2,
            "use_closer": use_closer,
        },
        "elapsed_s": round(elapsed, 1),
        "max_rss_mb": round(rss_mb, 1),
        "verdicts": dict(verdicts),
        "passed_or_rejected": verdicts["PASS"] + verdicts["PASS_REJECTED"],
        "objects": {
            "clip_tp": obj_tp_clips,
            "clip_fp": obj_fp_clips,
            "clip_fn": obj_fn_clips,
            "clip_precision": round(obj_prec, 3),
            "clip_recall": round(obj_rec, 3),
            "raw_detector_recall": round(raw_recall_hits / max(raw_recall_total, 1), 3),
            "frame_tp_hits": obj_frame_tp,
            "frame_fp_hits": obj_frame_fp,
            "false_phone_clips": false_phone_clips,
            "false_phone_frames": false_phone_frames,
            "wrong_label_clips": wrong_label_clips,
            "label_switches": label_switches,
        },
        "actions": {
            "tp": act_tp,
            "fp": act_fp,
            "fn": act_fn,
            "unsupported_fp": act_unsupported_fp,
        },
        "caviar": {
            "person_frame_share": round(caviar_person_frames / max(caviar_total_frames, 1), 3),
            "total_verified_tracks": caviar_tracks,
        },
        "scene_cuts_detected": scene_cuts_total,
        "latency": {
            "det_p50_ms": round(det_p50, 1),
            "det_p95_ms": round(det_p95, 1),
            "pose_p50_ms": round(float(np.median(pose_ms_all)), 1) if pose_ms_all else 0.0,
            "closer_p50_ms": round(float(np.median(closer_ms_all)), 1) if closer_ms_all else 0.0,
            "total_p50_ms": round(tot_p50, 1),
            "total_p95_ms": round(tot_p95, 1),
            "end_to_end_fps": round(1000.0 / max(tot_p50, 1e-3), 2),
        },
        "per_video": per_video,
    }


def print_summary(rows: list[dict]) -> None:
    print("\n=== PHASE 9E BENCHMARK SUMMARY ===")
    hdr = f"{'Config':22} {'Pass':>5} {'ObjP/R':>11} {'RawRec':>7} {'PhFP':>5} {'Sw':>3} {'ActTP/FP/FN':>11} {'CAV%':>5} {'DetP50':>7} {'TotP50':>7} {'TotP95':>7} {'FPS':>5}"
    print(hdr)
    print("-" * len(hdr))
    for r in rows:
        o, a, l = r["objects"], r["actions"], r["latency"]
        print(
            f"{r['config']:22} {r['passed_or_rejected']:>2}/30 "
            f"{o['clip_precision']:.2f}/{o['clip_recall']:.2f}  "
            f"{o['raw_detector_recall']:>7.2f} {o['false_phone_clips']:>5} {o['label_switches']:>3} "
            f"{a['tp']:>2}/{a['fp']:>2}/{a['fn']:>2}     "
            f"{100*r['caviar']['person_frame_share']:>4.0f}% "
            f"{l['det_p50_ms']:>6.1f}  {l['total_p50_ms']:>6.1f}  {l['total_p95_ms']:>6.1f}  {l['end_to_end_fps']:>5.1f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--detectors", nargs="+", default=["dfine_n", "dfine_s", "rtdetr_v2_r18", "yolox_m"])
    parser.add_argument("--compare-9e", action="store_true", help="Also run Phase 9E modes on first detector")
    parser.add_argument("--out", default=str(OUT / "benchmark_9e_detectors.json"))
    args = parser.parse_args()

    cv2.setNumThreads(3)
    manifest = json.loads((OUT / "manifest.json").read_text())
    print(f"Decoding {len(manifest)} videos once into memory at {FPS} fps...", flush=True)
    decoded = {}
    for item in manifest:
        max_s = MAX_SECONDS_CAVIAR if item["task"] == "tracking_posture" else (MAX_SECONDS_HMDB if "HMDB51" in item["dataset"] else MAX_SECONDS_DEFAULT)
        decoded[item["id"]] = decode_video(ROOT / item["file"], FPS, max_s)
    total_frames = sum(len(v[0]) for v in decoded.values())
    print(f"Decoded {total_frames} total frames.", flush=True)

    hands = HandReader()
    video_model = VideoModel()
    moves = movement_model.shipped()

    results = []
    for det_name in args.detectors:
        print(f"\nRunning {det_name}...", flush=True)
        detector = SceneDetector(det_name)
        res = eval_config(det_name, detector, hands, video_model, moves, manifest, decoded)
        results.append(res)
        print(f"  done in {res['elapsed_s']}s | pass={res['passed_or_rejected']}/30 | det_p50={res['latency']['det_p50_ms']}ms | fps={res['latency']['end_to_end_fps']}", flush=True)
        if args.compare_9e and det_name == args.detectors[0]:
            label = f"{det_name}+9e"
            print(f"\nRunning {label}...", flush=True)
            res9e = eval_config(
                label, detector, hands, video_model, moves, manifest, decoded,
                probabilistic_objects=True, scene_cuts=True, posture_v2=True,
            )
            results.append(res9e)
            print(f"  done in {res9e['elapsed_s']}s | pass={res9e['passed_or_rejected']}/30 | det_p50={res9e['latency']['det_p50_ms']}ms | fps={res9e['latency']['end_to_end_fps']}", flush=True)

    print_summary(results)
    out_path = Path(args.out)
    out_path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nSaved benchmark report to {out_path}")


if __name__ == "__main__":
    main()
