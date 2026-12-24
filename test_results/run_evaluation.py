"""Run the shipped MindSpeakAI Monitor pipeline across all 30 diverse dataset videos,
render annotated H.264 MP4 videos with bounding boxes, skeleton, hands, closer-look crops,
predicted actions/objects, and highlighted mistakes, and save full JSON results.

Usage (from repo root):
  pipeline/.venv/bin/python test_results/run_evaluation.py
  pipeline/.venv/bin/python test_results/run_evaluation.py --only mixkit_247 hmdb51_drink
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/mpl-mindspeak-eval")
os.environ.setdefault("GLOG_minloglevel", "3")
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline/src"))
sys.path.insert(0, str(ROOT / "pipeline/evaluation"))

from cvpipeline import closer, interactions, movement_model, objects
from cvpipeline.fusion import Paths
from cvpipeline.hands import HandReader
from cvpipeline.kinds import KINDS, TRACKED
from cvpipeline.pose import VISIBLE, PoseEstimator
from cvpipeline.room import Action, Room
from cvpipeline.scene import Scene, SceneDetector
from cvpipeline.video_actions import VideoModel, VideoReader

OUT = ROOT / "test_results"
ANNOTATED = OUT / "annotated"
ANNOTATED.mkdir(parents=True, exist_ok=True)

FPS = 10
MAX_SECONDS_DEFAULT = 8.0
MAX_SECONDS_CAVIAR = 12.0
MAX_SECONDS_HMDB = 10.0

# Tracked non-furniture kinds we score on Mixkit object videos (matching objects_compare.py)
FURNITURE = {"chair", "sofa", "table", "bed"}
ACTION_CLAIMS = {"drinking", "eating", "combing_hair"}
BROAD_MOUTH = {"hand_at_mouth", "hand_to_mouth"}

# MediaPipe 33-point upper/full body skeleton edges
POSE_EDGES = [
    (11, 12), (11, 13), (13, 15), (12, 14), (14, 16),  # shoulders & arms
    (15, 17), (15, 19), (16, 18), (16, 20),  # hands rough
    (11, 23), (12, 24), (23, 24),  # torso
    (23, 25), (25, 27), (24, 26), (26, 28),  # legs
    (0, 7), (0, 8), (9, 10),  # head cues
]

# Colors in BGR
COL_PERSON = (70, 220, 90)
COL_CANDIDATE = (160, 160, 160)
COL_OBJ_OK = (0, 220, 255)
COL_OBJ_MEM = (0, 165, 210)
COL_OBJ_UNSURE = (175, 175, 175)
COL_OBJ_IGNORED = (65, 65, 240)
COL_CROP = (255, 210, 120)
COL_POSE = (80, 255, 180)
COL_HAND_L = (255, 160, 50)
COL_HAND_R = (255, 90, 200)
COL_GREEN = (60, 175, 60)
COL_AMBER = (0, 165, 245)
COL_RED = (45, 45, 215)


def sample_frames(video_path: Path, target_fps: int, max_seconds: float) -> tuple[list[tuple[int, np.ndarray]], dict]:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {video_path}")
    src_fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    if src_fps <= 1.0 or src_fps > 240.0:
        src_fps = 25.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    src_duration = total_frames / src_fps if total_frames > 0 else 0.0

    frames: list[tuple[int, np.ndarray]] = []
    step_ms = 1000.0 / target_fps
    next_ms = 0.0
    max_ms = max_seconds * 1000.0
    frame_idx = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        ms = (frame_idx / src_fps) * 1000.0
        frame_idx += 1
        if ms > max_ms:
            break
        if ms + 1e-3 >= next_ms:
            frames.append((round(ms), img))
            next_ms += step_ms
    cap.release()
    info = {
        "src_fps": round(src_fps, 2),
        "src_width": width,
        "src_height": height,
        "src_duration_s": round(src_duration if src_duration > 0 else (frame_idx / src_fps), 2),
        "analysed_frames": len(frames),
        "analysed_duration_s": round(frames[-1][0] / 1000.0, 2) if frames else 0.0,
    }
    return frames, info


def compute_scale(width: int, height: int) -> tuple[float, int, int]:
    """Upscale tiny videos (HMDB51 320x240, CAVIAR 384x288) so annotations are crisp, cap HD at 1280."""
    target_w = width
    if width < 768:
        target_w = 768
    elif width > 1280:
        target_w = 1280
    scale = target_w / max(width, 1)
    out_w = int(round(width * scale / 2) * 2)
    out_h = int(round(height * scale / 2) * 2)
    return scale, out_w, out_h


def draw_dashed_rect(img: np.ndarray, p1: tuple[int, int], p2: tuple[int, int], color: tuple[int, int, int], thickness: int = 2, dash: int = 10) -> None:
    x1, y1 = p1
    x2, y2 = p2
    for x in range(x1, x2, dash * 2):
        cv2.line(img, (x, y1), (min(x + dash, x2), y1), color, thickness)
        cv2.line(img, (x, y2), (min(x + dash, x2), y2), color, thickness)
    for y in range(y1, y2, dash * 2):
        cv2.line(img, (x1, y), (x1, min(y + dash, y2)), color, thickness)
        cv2.line(img, (x2, y), (x2, min(y + dash, y2)), color, thickness)


def put_label(img: np.ndarray, text: str, x: int, y: int, bg: tuple[int, int, int], fg: tuple[int, int, int] = (255, 255, 255), font_scale: float = 0.48, thickness: int = 1) -> None:
    font = cv2.FONT_HERSHEY_SIMPLEX
    (tw, th), baseline = cv2.getTextSize(text, font, font_scale, thickness)
    h, w = img.shape[:2]
    x = max(2, min(x, w - tw - 8))
    y = max(th + 8, min(y, h - 6))
    cv2.rectangle(img, (x - 2, y - th - 5), (x + tw + 4, y + baseline + 2), bg, -1)
    cv2.putText(img, text, (x + 1, y - 1), font, font_scale, fg, thickness, cv2.LINE_AA)


def render_frame(
    orig: np.ndarray,
    view: dict,
    ms: int,
    item: dict,
    scale: float,
    out_w: int,
    out_h: int,
    banner_status: tuple[str, str],
) -> np.ndarray:
    canvas = cv2.resize(orig, (out_w, out_h), interpolation=cv2.INTER_LINEAR)
    top_bar = 54
    bot_bar = 52
    full = np.zeros((out_h + top_bar + bot_bar, out_w, 3), dtype=np.uint8)
    full[top_bar:top_bar + out_h, :] = canvas
    frame_view = full[top_bar:top_bar + out_h, :]

    def sc_box(bbox):
        return (
            max(0, min(out_w - 1, int(round(bbox[0] * scale)))),
            max(0, min(out_h - 1, int(round(bbox[1] * scale)))),
            max(0, min(out_w - 1, int(round(bbox[2] * scale)))),
            max(0, min(out_h - 1, int(round(bbox[3] * scale)))),
        )

    insp = view.get("inspection", {})

    # 1. Closer-look crops (pale blue dashed)
    for crop in insp.get("crops", []):
        x1, y1, x2, y2 = sc_box(crop["bbox"])
        draw_dashed_rect(frame_view, (x1, y1), (x2, y2), COL_CROP, 2, 8)
        put_label(frame_view, f"closer:{crop.get('why', '')}", x1, y1 - 3, (120, 80, 30), font_scale=0.4)

    # 2. Ignored / unsure object detections (thin red / grey)
    for cand in insp.get("candidates", []):
        state = cand.get("state")
        if state == "confirmed":
            continue
        x1, y1, x2, y2 = sc_box(cand["bbox"])
        names = cand.get("names") or []
        top_txt = f"{names[0][0]} {names[0][1]:.2f}" if names else "?"
        if state == "ignored":
            draw_dashed_rect(frame_view, (x1, y1), (x2, y2), COL_OBJ_IGNORED, 1, 5)
            put_label(frame_view, f"ignored: {top_txt}", x1, y2 + 16, (30, 30, 120), font_scale=0.38)
        else:
            draw_dashed_rect(frame_view, (x1, y1), (x2, y2), COL_OBJ_UNSURE, 1, 6)
            put_label(frame_view, f"unsure: {top_txt}", x1, y2 + 16, (70, 70, 70), font_scale=0.38)

    # 3. Confirmed tracked objects (yellow solid / dashed)
    for obj in view.get("object_tracks", []):
        x1, y1, x2, y2 = sc_box(obj["bbox"])
        col = COL_OBJ_OK if obj["observed"] else COL_OBJ_MEM
        if obj["observed"]:
            cv2.rectangle(frame_view, (x1, y1), (x2, y2), col, 2)
        else:
            draw_dashed_rect(frame_view, (x1, y1), (x2, y2), col, 2, 7)
        srcs = "+".join(obj.get("sources", []))
        tag = f"#{obj['number']:02d} {obj['category']} {obj['confidence']:.2f}"
        if srcs:
            tag += f" [{srcs}]"
        if not obj["observed"]:
            tag += " (mem)"
        put_label(frame_view, tag, x1, y1 - 4, (0, 110, 130), font_scale=0.44)

    # 4. Unverified person candidates
    for cand in view.get("candidates", []):
        x1, y1, x2, y2 = sc_box(cand["bbox"])
        draw_dashed_rect(frame_view, (x1, y1), (x2, y2), COL_CANDIDATE, 1, 6)
        conf_txt = f"{cand['confidence']:.2f}" if cand.get("confidence") is not None else "lost"
        put_label(frame_view, f"cand P{cand['track_id']} {conf_txt}", x1, y1 - 3, (65, 65, 65), font_scale=0.38)

    # 5. Verified people + pose skeleton + active actions
    active_actions_hud = []
    for tr in view.get("tracks", []):
        x1, y1, x2, y2 = sc_box(tr["bbox"])
        cv2.rectangle(frame_view, (x1, y1), (x2, y2), COL_PERSON, 2)
        posture = tr["posture"]["state"]
        act_list = [f"{a['kind']}({a['quality']})" for a in tr.get("actions", [])]
        active_actions_hud.extend(act_list)
        label = f"P{tr['track_id']} | {posture}"
        if tr.get("crowded"):
            label += " [crowded]"
        put_label(frame_view, label, x1, y1 - 4, (25, 110, 35), font_scale=0.46)
        if act_list:
            put_label(frame_view, " | ".join(act_list[:2]), x1, y1 + 18, (140, 75, 15), font_scale=0.44)

        pose = tr.get("pose", {})
        if pose.get("available") and pose.get("points"):
            pts = pose["points"]
            for a, b in POSE_EDGES:
                if pts[a][2] >= VISIBLE and pts[b][2] >= VISIBLE:
                    pa = (int(round(pts[a][0] * scale)), int(round(pts[a][1] * scale)))
                    pb = (int(round(pts[b][0] * scale)), int(round(pts[b][1] * scale)))
                    cv2.line(frame_view, pa, pb, COL_POSE, 2, cv2.LINE_AA)
            for idx, (px, py, vis) in enumerate(pts):
                if vis >= VISIBLE and idx in (0, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28):
                    p = (int(round(px * scale)), int(round(py * scale)))
                    cv2.circle(frame_view, p, 3, (255, 255, 255), -1)

    # 6. Hand L/R markers
    for hand_info in insp.get("hands", []):
        if isinstance(hand_info, dict) and hand_info.get("at"):
            pos = hand_info["at"]
            side = hand_info.get("hand", "?")
            col = COL_HAND_L if side == "left" else COL_HAND_R
            cx = int(round(pos[0] * scale))
            cy = int(round(pos[1] * scale))
            cv2.circle(frame_view, (cx, cy), 10, col, 2)
            cv2.putText(frame_view, side[0].upper(), (cx - 4, cy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, col, 1, cv2.LINE_AA)

    # Top HUD bar
    full[:top_bar, :] = (24, 24, 28)
    gt_text = format_gt(item)
    line1 = f"{item['dataset']}  |  {item['id']}  |  t={ms/1000:.1f}s"
    objs_now = sorted({o["category"] for o in view.get("object_tracks", []) if o["observed"]})
    line2 = f"GT: {gt_text}   |   Objs now: {', '.join(objs_now) or '-'}   |   Acts: {', '.join(active_actions_hud) or '-'}"
    cv2.putText(full, line1, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (240, 240, 245), 1, cv2.LINE_AA)
    cv2.putText(full, line2[:115], (10, 42), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (190, 220, 255), 1, cv2.LINE_AA)

    # Bottom status / mistake bar
    level, verdict_text = banner_status
    bg = COL_GREEN if level == "ok" else COL_AMBER if level == "warn" else COL_RED
    full[top_bar + out_h:, :] = bg
    # Wrap up to 2 lines cleanly
    max_chars = max(55, out_w // 8)
    if len(verdict_text) <= max_chars:
        cv2.putText(full, verdict_text, (10, top_bar + out_h + 32), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 255, 255), 1, cv2.LINE_AA)
    else:
        cut = verdict_text.rfind(" ", 0, max_chars)
        if cut <= 0:
            cut = max_chars
        cv2.putText(full, verdict_text[:cut], (10, top_bar + out_h + 21), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(full, verdict_text[cut:].strip()[:max_chars], (10, top_bar + out_h + 41), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)

    return full


def format_gt(item: dict) -> str:
    if item["task"] == "objects":
        exp = item.get("expected_objects", [])
        per = item.get("perhaps_objects", [])
        s = ", ".join(exp) if exp else "(none required)"
        if per:
            s += f" [perhaps: {', '.join(per)}]"
        return s
    raw = item.get("raw_label", item["id"])
    exp_a = item.get("expected_actions", [])
    exp_p = item.get("expected_postures", [])
    parts = [raw]
    if exp_a:
        parts.append(f"act:{','.join(exp_a)}")
    if exp_p:
        parts.append(f"pos:{','.join(exp_p)}")
    return " | ".join(parts)


def evaluate_mistakes(item: dict, summary: dict) -> dict:
    mistakes: list[dict] = []
    confirmed_objs = set(summary["confirmed_objects"]) - FURNITURE
    raw_seen = set(summary["raw_seen_labels"])
    actions_told = {a["kind"] for a in summary["actions"]}
    action_claims_told = actions_told & ACTION_CLAIMS
    postures_seen = set(summary["postures_seen"])
    people_found = summary["unique_verified_tracks"] > 0

    task = item["task"]
    if task == "objects":
        expected = set(item.get("expected_objects", []))
        perhaps = set(item.get("perhaps_objects", []))
        allowed = expected | perhaps
        missed = sorted(expected - confirmed_objs)
        false_pos = sorted(confirmed_objs - allowed)
        for obj in missed:
            # Diagnose why it was missed
            why = "never detected at all"
            if obj in raw_seen:
                why = f"detected by dfine_n but filtered out / unsure ({summary['ignored_reasons'].get(obj, 'did not reach threshold')})"
            elif obj in summary["raw_coco_aliases"]:
                why = f"seen as another detector label ({summary['raw_coco_aliases'][obj]})"
            mistakes.append({"type": "missed_object", "expected": obj, "detail": why})
        for obj in false_pos:
            mistakes.append({"type": "false_positive_object", "predicted": obj, "detail": f"shown as confirmed track '{obj}' (max conf {summary['object_max_conf'].get(obj, 0):.2f})"})
        for act in sorted(action_claims_told):
            mistakes.append({"type": "false_positive_action", "predicted": act, "detail": f"claimed '{act}' in an object-focused stock clip"})
        if not missed and not false_pos and not action_claims_told:
            verdict = "PASS"
        elif not missed and false_pos:
            verdict = "MISTAKE_FP"
        elif missed and not false_pos:
            verdict = "MISTAKE_MISS"
        else:
            verdict = "MISTAKE_MIXED"

    elif task == "actions":
        raw_label = item.get("raw_label", "")
        expected_actions = set(item.get("expected_actions", []))
        expected_postures = set(item.get("expected_postures", []))

        if not people_found:
            mistakes.append({"type": "no_person_tracked", "detail": "0 verified person tracks in clip (pose/action pipeline never ran)"})

        # Special handling for HMDB51 supported vs unsupported classes
        if raw_label in ("drink", "eat", "brush_hair"):
            target = list(expected_actions)[0]
            if target not in actions_told:
                if actions_told & BROAD_MOUTH and raw_label in ("drink", "eat"):
                    mistakes.append({"type": "broad_only", "expected": target, "predicted": sorted(actions_told & BROAD_MOUTH), "detail": f"only said {sorted(actions_told & BROAD_MOUTH)} instead of '{target}'"})
                else:
                    mistakes.append({"type": "missed_action", "expected": target, "detail": f"expected '{target}', got {sorted(actions_told) or ['nothing']}"})
            wrong_claims = sorted(action_claims_told - expected_actions)
            for wc in wrong_claims:
                mistakes.append({"type": "wrong_action", "expected": target, "predicted": wc, "detail": f"confused '{raw_label}' with '{wc}'"})
            verdict = "PASS" if not mistakes else ("PARTIAL" if all(m["type"] == "broad_only" for m in mistakes) else "MISTAKE")

        elif raw_label == "wave":
            if "waving" not in actions_told:
                mistakes.append({"type": "missed_action", "expected": "waving", "detail": f"expected 'waving', got {sorted(actions_told) or ['nothing']}"})
            for wc in sorted(action_claims_told):
                mistakes.append({"type": "false_positive_action", "predicted": wc, "detail": f"wrongly claimed '{wc}' during waving"})
            verdict = "PASS" if not mistakes else "MISTAKE"

        elif raw_label == "smoke":
            # Shipped model intentionally never claims 'smoking'
            for wc in sorted(action_claims_told):
                mistakes.append({"type": "false_positive_action", "predicted": wc, "detail": f"confused 'smoke' with '{wc}' (smoke is intentionally unsupported)"})
            if not mistakes:
                verdict = "PASS" if (actions_told & BROAD_MOUTH) else "PARTIAL_UNSUPPORTED"
            else:
                verdict = "MISTAKE_FP"

        elif raw_label in ("clap", "pour"):
            # Intentionally NOT claimed by shipped Monitor model (pour trained as negative for drinking)
            for wc in sorted(action_claims_told):
                mistakes.append({"type": "false_positive_action", "predicted": wc, "detail": f"confused '{raw_label}' with '{wc}'"})
            verdict = "PASS_REJECTED" if not mistakes else "MISTAKE_FP"

        else:
            # talk, laugh, fall_floor, UCF101, Kinetics-400 out-of-distribution checks
            for wc in sorted(action_claims_told):
                mistakes.append({"type": "false_positive_action", "predicted": wc, "detail": f"false alarm '{wc}' during '{raw_label}'"})
            for ep in sorted(expected_postures):
                if ep not in postures_seen:
                    mistakes.append({"type": "missed_posture", "expected": ep, "detail": f"expected posture '{ep}', saw {sorted(postures_seen) or ['none']}"})
            verdict = "PASS" if not mistakes else "MISTAKE"

    else:  # tracking_posture (CAVIAR)
        expected_postures = set(item.get("expected_postures", []))
        if not people_found:
            mistakes.append({"type": "no_person_tracked", "detail": "0 verified person tracks"})
        for ep in sorted(expected_postures):
            if ep not in postures_seen:
                mistakes.append({"type": "missed_posture", "expected": ep, "detail": f"expected posture '{ep}', saw {sorted(postures_seen) or ['none']}"})
        for wc in sorted(action_claims_told):
            mistakes.append({"type": "false_positive_action", "predicted": wc, "detail": f"spurious '{wc}' in surveillance video"})
        if summary["unique_verified_tracks"] >= 10:
            mistakes.append({"type": "track_fragmentation", "detail": f"high track count ({summary['unique_verified_tracks']} verified tracks) — possible ID switches/fragmentation"})
        verdict = "PASS" if not mistakes else "MISTAKE"

    # Compose bottom banner string
    if verdict in ("PASS", "PASS_REJECTED"):
        if verdict == "PASS_REJECTED":
            banner = ("ok", f"OK (unsupported class '{item.get('raw_label')}' correctly not misclassified)")
        else:
            banner = ("ok", "OK: Matched expected output with no mistakes")
    elif verdict.startswith("PARTIAL"):
        msg = "; ".join(m["detail"] for m in mistakes) if mistakes else "unsupported class; broadly handled"
        banner = ("warn", f"PARTIAL: {msg}")
    else:
        msg = " | ".join(f"{m['type']}: {m.get('predicted') or m.get('expected') or ''} ({m['detail']})" for m in mistakes[:2])
        banner = ("err", f"MISTAKE: {msg}")

    return {"verdict": verdict, "mistakes": mistakes, "banner": banner}


def run_one(item: dict, detector: SceneDetector, hands: HandReader, closer_look: closer.CloserLook, video_model: VideoModel, moves) -> dict:
    vid_path = ROOT / item["file"]
    max_s = MAX_SECONDS_CAVIAR if item["task"] == "tracking_posture" else (MAX_SECONDS_HMDB if "HMDB51" in item["dataset"] else MAX_SECONDS_DEFAULT)
    frames, vinfo = sample_frames(vid_path, FPS, max_s)
    if not frames:
        raise RuntimeError(f"No frames decoded from {vid_path}")

    scale, out_w, out_h = compute_scale(vinfo["src_width"], vinfo["src_height"])
    paths = Paths(objects=True, closer=True, movement=True, video=True)
    pose = PoseEstimator(warm=1)
    reader = VideoReader(lambda: video_model, background=False)
    engine = interactions.Interactions(hands, paths, closer_look, reader, moves=moves)
    room = Room(item["id"], pose, interactions=engine)
    scene = Scene(detector, item["id"], source="video")

    t0 = time.monotonic()
    recorded_frames: list[tuple[int, np.ndarray, dict]] = []
    actions_by_id: dict[str, Action] = {}
    events: list[dict] = []
    confirmed_objects: Counter = Counter()
    obj_max_conf: dict[str, float] = {}
    obj_sources: dict[str, set[str]] = {}
    raw_seen_labels: set[str] = set()
    ignored_reasons: dict[str, str] = {}
    raw_coco_aliases: dict[str, str] = {}
    postures_seen: Counter = Counter()
    verified_track_ids: set[int] = set()
    max_people_in_frame = 0
    closer_looks_total = 0
    frame_times_ms: list[float] = []
    max_video_scores: dict[str, float] = {}
    max_move_scores: dict[str, float] = {}
    video_answers = 0

    for ms, img in frames:
        ft0 = time.perf_counter()
        obs = scene.observe(img, ms)
        upd = room.observe(obs, img, skeleton=True, paths=True, inspect=True)
        frame_times_ms.append((time.perf_counter() - ft0) * 1000.0)
        view = upd.view
        recorded_frames.append((ms, img, view))

        closer_looks_total += int(view.get("metrics", {}).get("closer_looks", 0))
        max_people_in_frame = max(max_people_in_frame, len(view.get("tracks", [])))

        for tr in view.get("tracks", []):
            verified_track_ids.add(tr["track_id"])
            postures_seen[tr["posture"]["state"]] += 1
            pinfo = tr.get("paths", {})
            if isinstance(pinfo, dict):
                vinfo_p = pinfo.get("video", {})
                if isinstance(vinfo_p, dict):
                    scores = vinfo_p.get("scores") or {}
                    if isinstance(scores, dict):
                        for k, v in scores.items():
                            if isinstance(v, (int, float)):
                                max_video_scores[k] = max(max_video_scores.get(k, 0.0), float(v))
                minfo_p = pinfo.get("movement", {})
                if isinstance(minfo_p, dict):
                    scores = minfo_p.get("scores") or {}
                    if isinstance(scores, dict):
                        for k, v in scores.items():
                            if isinstance(v, (int, float)):
                                max_move_scores[k] = max(max_move_scores.get(k, 0.0), float(v))

        for obj in view.get("object_tracks", []):
            cat = obj["category"]
            if obj["observed"]:
                confirmed_objects[cat] += 1
                obj_max_conf[cat] = max(obj_max_conf.get(cat, 0.0), float(obj["confidence"]))
                obj_sources.setdefault(cat, set()).update(obj.get("sources", []))

        insp = view.get("inspection", {})
        for cand in insp.get("candidates", []):
            for label, score in cand.get("names", []):
                norm = TRACKED.get(label, label)
                raw_seen_labels.add(norm)
                if cand["state"] != "confirmed" and norm not in ignored_reasons:
                    ignored_reasons[norm] = f"{cand['state']} ({score:.2f}): {cand.get('reason', '')}"

        for ev in upd.events:
            events.append({"kind": ev.kind, "at_s": round(ev.at / 1000.0, 2), "told_s": round(ms / 1000.0, 2), "detail": {k: v for k, v in ev.detail.items() if k in ("category", "quality", "action", "posture")}})
        for rec in upd.records:
            if isinstance(rec, Action):
                actions_by_id[rec.id] = rec

    for rec in room.close().records:
        if isinstance(rec, Action):
            actions_by_id[rec.id] = rec
    video_answers = reader.shown
    reader.close()
    pose.close()

    actions_list = [
        {
            "kind": a.kind,
            "category": a.category,
            "quality": a.quality,
            "source": a.source,
            "began_s": round(a.started_at / 1000.0, 2),
            "ended_s": round(a.ended_at / 1000.0, 2),
            "hand": a.hand,
            "signs": a.signs,
        }
        for a in sorted(actions_by_id.values(), key=lambda x: x.started_at)
    ]

    summary = {
        "confirmed_objects": sorted(confirmed_objects.keys()),
        "confirmed_object_frames": dict(confirmed_objects),
        "object_max_conf": {k: round(v, 2) for k, v in obj_max_conf.items()},
        "object_sources": {k: sorted(v) for k, v in obj_sources.items()},
        "raw_seen_labels": sorted(raw_seen_labels),
        "ignored_reasons": ignored_reasons,
        "raw_coco_aliases": raw_coco_aliases,
        "actions": actions_list,
        "postures_seen": dict(postures_seen),
        "unique_verified_tracks": len(verified_track_ids),
        "max_people_simultaneous": max_people_in_frame,
        "closer_looks": closer_looks_total,
        "video_pictures_shown": video_answers,
        "events": events,
        "max_video_scores": {k: round(v, 3) for k, v in sorted(max_video_scores.items(), key=lambda x: -x[1])[:5]},
        "max_move_scores": {k: round(v, 3) for k, v in sorted(max_move_scores.items(), key=lambda x: -x[1])[:5]},
        "median_frame_ms": round(float(np.median(frame_times_ms)), 1) if frame_times_ms else 0.0,
        "total_eval_s": round(time.monotonic() - t0, 1),
    }

    eval_out = evaluate_mistakes(item, summary)
    banner = eval_out["banner"]

    # Render annotated MP4 via temp mp4v -> ffmpeg H.264
    out_mp4 = ANNOTATED / f"{item['id']}.mp4"
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
        tmp_path = Path(tmp.name)
    try:
        sample_rendered = render_frame(recorded_frames[0][1], recorded_frames[0][2], recorded_frames[0][0], item, scale, out_w, out_h, banner)
        rh, rw = sample_rendered.shape[:2]
        writer = cv2.VideoWriter(str(tmp_path), cv2.VideoWriter_fourcc(*"mp4v"), FPS, (rw, rh))
        writer.write(sample_rendered)
        for ms, img, view in recorded_frames[1:]:
            writer.write(render_frame(img, view, ms, item, scale, out_w, out_h, banner))
        writer.release()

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
        "video_info": vinfo,
        "annotated_video": str(out_mp4.relative_to(ROOT)),
        "verdict": eval_out["verdict"],
        "mistakes": eval_out["mistakes"],
        "summary": summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", nargs="*", help="Only run specific clip IDs")
    args = parser.parse_args()

    cv2.setNumThreads(3)
    manifest = json.loads((OUT / "manifest.json").read_text())
    if args.only:
        wanted = set(args.only)
        manifest = [m for m in manifest if m["id"] in wanted]

    print(f"Loading shipped Monitor pipeline models for {len(manifest)} videos...", flush=True)
    detector = SceneDetector("dfine_n")
    hands = HandReader()
    closer_look = closer.CloserLook(detector)
    video_model = VideoModel()
    moves = movement_model.shipped()

    results_path = OUT / "results.json"
    existing: dict[str, dict] = {}
    if args.only and results_path.exists():
        for r in json.loads(results_path.read_text()):
            existing[r["id"]] = r

    results: list[dict] = []
    for idx, item in enumerate(manifest, 1):
        print(f"[{idx:02d}/{len(manifest):02d}] {item['id']} ({item['dataset']})...", end=" ", flush=True)
        try:
            res = run_one(item, detector, hands, closer_look, video_model, moves)
            results.append(res)
            existing[item["id"]] = res
            m_txt = "; ".join(f"{m['type']}:{m.get('predicted') or m.get('expected') or ''}" for m in res["mistakes"]) or "-"
            print(f"{res['verdict']} | tracks={res['summary']['unique_verified_tracks']} objs={res['summary']['confirmed_objects']} acts={[a['kind'] for a in res['summary']['actions']]} | mistakes=[{m_txt}] ({res['summary']['total_eval_s']}s)", flush=True)
        except Exception as exc:
            import traceback
            print(f"ERROR: {exc}", flush=True)
            traceback.print_exc(file=sys.stdout)
            err_res = {**item, "verdict": "ERROR", "mistakes": [{"type": "runtime_error", "detail": str(exc)}], "summary": {}}
            results.append(err_res)
            existing[item["id"]] = err_res

    final = list(existing.values()) if args.only else results
    results_path.write_text(json.dumps(final, indent=2) + "\n")
    print(f"\nSaved results for {len(final)} videos to {results_path}")
    counts = Counter(r["verdict"] for r in final)
    print("Verdict breakdown:", dict(counts))


if __name__ == "__main__":
    main()
