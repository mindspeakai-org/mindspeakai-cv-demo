"""Annotate 6 longer open-source GMDCSA24 (MIT license) real-home videos with the
Phase 9E Monitor pipeline (dfine_n + Pose + Hands + CloserLook + Movement + MoViNet +
SceneCutDetector) and save playable H.264 MP4s + JSON summary in test_results/long_open_source/.

Also renders a side-by-side comparison for hmdb51_wave (9D vs 9E scene_cut) in test_results/annotated/.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl-mindspeak-long")
os.environ.setdefault("GLOG_minloglevel", "3")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline/src"))
sys.path.insert(0, str(ROOT / "test_results"))

from cvpipeline import closer, interactions, movement_model
from cvpipeline.fusion import Paths
from cvpipeline.hands import HandReader
from cvpipeline.pose import PoseEstimator
from cvpipeline.room import Action, Room
from cvpipeline.scene import Scene, SceneDetector
from cvpipeline.video_actions import VideoModel, VideoReader
from run_evaluation import compute_scale, render_frame, sample_frames

LONG_DIR = ROOT / "test_results" / "long_open_source"
RAW = LONG_DIR / "raw"
ANN = LONG_DIR / "annotated"
ANN.mkdir(parents=True, exist_ok=True)

FPS = 8
MAX_SECONDS = 40.0  # preserve full longer continuous video!

VIDEOS = [
    ("gmdcsa24_s3_adl_01", "ADL", "GMDCSA24 Subject 3 ADL 01 (MIT)"),
    ("gmdcsa24_s3_adl_04", "ADL", "GMDCSA24 Subject 3 ADL 04 (MIT)"),
    ("gmdcsa24_s3_fall_05", "Fall", "GMDCSA24 Subject 3 Fall 05 (MIT)"),
    ("gmdcsa24_s4_adl_01", "ADL", "GMDCSA24 Subject 4 ADL 01 (MIT)"),
    ("gmdcsa24_s4_adl_04", "ADL", "GMDCSA24 Subject 4 ADL 04 (MIT)"),
    ("gmdcsa24_s4_fall_05", "Fall", "GMDCSA24 Subject 4 Fall 05 (MIT)"),
]


def run_video(item: dict, vid_path: Path, out_mp4: Path, detector, hands, closer_look, video_model, moves, *, scene_cut: bool = True, max_s: float = MAX_SECONDS, fps: int = FPS) -> dict:
    frames, vinfo = sample_frames(vid_path, fps, max_s)
    scale, out_w, out_h = compute_scale(vinfo["src_width"], vinfo["src_height"])
    paths = Paths(objects=True, closer=True, movement=True, video=True)
    pose = PoseEstimator(warm=1)
    reader = VideoReader(lambda: video_model, background=False)
    engine = interactions.Interactions(hands, paths, closer_look, reader, moves=moves)
    room = Room(item["id"], pose, interactions=engine, scene_cut=scene_cut)
    scene = Scene(detector, item["id"], source="video")

    t0 = time.monotonic()
    postures: Counter = Counter()
    objs: Counter = Counter()
    actions_by_id: dict[str, Action] = {}
    verified_ids: set[int] = set()
    cuts = 0
    posture_timeline: list[tuple[float, str]] = []
    last_posture = None

    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        writer = None
        for ms, img in frames:
            obs = scene.observe(img, ms)
            upd = room.observe(obs, img, skeleton=True, paths=True, inspect=True)
            view = upd.view
            if view["metrics"].get("scene_cut"):
                cuts += 1
            for tr in view.get("tracks", []):
                verified_ids.add(tr["track_id"])
                p = tr["posture"]["state"]
                postures[p] += 1
                if p != last_posture:
                    posture_timeline.append((round(ms / 1000.0, 2), p))
                    last_posture = p
            for obj in view.get("object_tracks", []):
                if obj["observed"]:
                    objs[obj["category"]] += 1
            for rec in upd.records:
                if isinstance(rec, Action):
                    actions_by_id[rec.id] = rec

            # Status banner
            pos_str = ", ".join(f"{k}:{v}" for k, v in postures.most_common(3)) or "none"
            act_str = ", ".join(sorted({a.kind for a in actions_by_id.values()})) or "-"
            if item["raw_label"] == "Fall":
                level = "ok" if "lying" in postures else "warn"
                banner = (level, f"Fall clip | lying seen: {'YES' if 'lying' in postures else 'NO'} | postures: {pos_str} | cuts={cuts}")
            else:
                level = "ok" if verified_ids else "err"
                banner = (level, f"ADL clip | tracks={len(verified_ids)} | postures: {pos_str} | acts: {act_str} | cuts={cuts}")

            rendered = render_frame(img, view, ms, item, scale, out_w, out_h, banner)
            if writer is None:
                rh, rw = rendered.shape[:2]
                writer = cv2.VideoWriter(str(tmp_path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (rw, rh))
            writer.write(rendered)
        if writer is not None:
            writer.release()

        for rec in room.close().records:
            if isinstance(rec, Action):
                actions_by_id[rec.id] = rec
        reader.close()
        pose.close()

        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(tmp_path),
                "-c:v", "libx264", "-preset", "fast", "-crf", "23",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out_mp4),
            ],
            check=True,
        )
    finally:
        tmp_path.unlink(missing_ok=True)

    return {
        **item,
        "annotated_video": str(out_mp4.relative_to(ROOT)),
        "video_info": vinfo,
        "verified_tracks": len(verified_ids),
        "postures_seen": dict(postures),
        "posture_transitions": posture_timeline[:25],
        "confirmed_objects": dict(objs),
        "actions": [
            {"kind": a.kind, "category": a.category, "quality": a.quality, "began_s": round(a.started_at / 1000, 2), "ended_s": round(a.ended_at / 1000, 2)}
            for a in sorted(actions_by_id.values(), key=lambda x: x.started_at)
        ],
        "scene_cuts": cuts,
        "elapsed_s": round(time.monotonic() - t0, 1),
    }


def main() -> None:
    cv2.setNumThreads(3)
    detector = SceneDetector("dfine_n")
    hands = HandReader()
    closer_look = closer.CloserLook(detector)
    video_model = VideoModel()
    moves = movement_model.shipped()

    results = []
    for vid_id, label, desc in VIDEOS:
        src = RAW / f"{vid_id}.mp4"
        if not src.is_file():
            print(f"[skip missing] {src}")
            continue
        item = {
            "id": vid_id,
            "dataset": "GMDCSA24 (MIT)",
            "task": "actions",
            "raw_label": label,
            "expected_actions": [],
            "expected_postures": ["lying"] if label == "Fall" else [],
            "notes": desc,
        }
        print(f"Annotating {vid_id} ({label})...", end=" ", flush=True)
        res = run_video(item, src, ANN / f"{vid_id}.mp4", detector, hands, closer_look, video_model, moves, scene_cut=True)
        results.append(res)
        print(f"dur={res['video_info']['src_duration_s']}s | tracks={res['verified_tracks']} | postures={res['postures_seen']} | objs={list(res['confirmed_objects'])} | acts={[a['kind'] for a in res['actions']]} | cuts={res['scene_cuts']} ({res['elapsed_s']}s)", flush=True)

    # Also render hmdb51_wave with Phase 9E scene_cut=True so user can compare!
    wave_src = ROOT / "test_results/raw/hmdb51_wave_test-0001500.avi"
    if wave_src.is_file():
        wave_item = {
            "id": "hmdb51_wave_9e_scenecut",
            "dataset": "HMDB51 (Phase 9E)",
            "task": "actions",
            "raw_label": "wave",
            "expected_actions": ["waving"],
            "expected_postures": [],
            "notes": "Phase 9E scene-cut reset verification",
        }
        print("Annotating hmdb51_wave_9e_scenecut...", end=" ", flush=True)
        res_w = run_video(wave_item, wave_src, ROOT / "test_results/annotated/hmdb51_wave_9e_scenecut.mp4", detector, hands, closer_look, video_model, moves, scene_cut=True, max_s=10.0, fps=10)
        results.append(res_w)
        print(f"tracks={res_w['verified_tracks']} | objs={list(res_w['confirmed_objects'])} | cuts={res_w['scene_cuts']} ({res_w['elapsed_s']}s)", flush=True)

    out_json = LONG_DIR / "results.json"
    out_json.write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nSaved {out_json}")


if __name__ == "__main__":
    main()
