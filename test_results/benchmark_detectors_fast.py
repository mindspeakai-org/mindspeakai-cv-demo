"""Fast, apples-to-apples detector benchmark (Phase 9E.2) across all 4 locally cached models:
dfine_n (512px), dfine_s (640px), rtdetr_v2_r18 (640px), yolox_m (640px).

Samples every video at 1 fps (exact same decoded frames & timestamps for every detector) so
all 4 detectors complete in ~1-2 minutes on CPU with exact P50/P95 latency, raw recall,
false phone predictions, and overhead CCTV person recall.
"""

from __future__ import annotations

import json
import sys
import time
from collections import Counter
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "pipeline/src"))

from cvpipeline.kinds import TRACKED
from cvpipeline.scene import OPERATING, SceneDetector

OUT = ROOT / "test_results"
FURNITURE = {"chair", "sofa", "table", "bed"}
DETECTORS = ["dfine_n", "dfine_s", "rtdetr_v2_r18", "yolox_m"]


def sample_1fps(path: Path, max_s: float) -> list[tuple[int, np.ndarray]]:
    cap = cv2.VideoCapture(str(path))
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 25.0)
    if fps <= 1 or fps > 240:
        fps = 25.0
    out = []
    sec = 0.0
    while sec <= max_s:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(sec * fps)))
        ok, img = cap.read()
        if not ok:
            break
        out.append((round(sec * 1000), img))
        sec += 1.0
    cap.release()
    return out


def main() -> None:
    cv2.setNumThreads(3)
    manifest = json.loads((OUT / "manifest.json").read_text())
    decoded = {}
    for item in manifest:
        max_s = 10.0 if item["task"] == "tracking_posture" else 7.0
        decoded[item["id"]] = sample_1fps(ROOT / item["file"], max_s)
    total_frames = sum(len(v) for v in decoded.values())
    print(f"Decoded {total_frames} identical frames across {len(manifest)} videos (1 fps).", flush=True)

    rows = []
    for name in DETECTORS:
        print(f"\nBenchmarking {name}...", flush=True)
        det = SceneDetector(name)
        min_conf, weak_p = OPERATING.get(name, (0.45, 0.25))
        times = []
        obj_tp = obj_fp = obj_fn = 0
        fp_phone_clips = 0
        fp_phone_frames = 0
        fp_scissors_clips = 0
        caviar_person_frames = caviar_total = 0
        caviar_big_obj_fp = 0
        hmdb_drink_bottle = hmdb_drink_phone = 0
        hmdb_eat_food = 0
        for item in manifest:
            frames = decoded[item["id"]]
            seen_non_furn: set[str] = set()
            seen_raw_all: set[str] = set()
            for _ms, img in frames:
                t0 = time.perf_counter()
                found = det.detect(img, weak_people=weak_p)
                times.append((time.perf_counter() - t0) * 1000.0)
                people = [d for d in found if d.label == "person"]
                kept = [d for d in found if d.label != "person" and d.confidence >= min_conf]
                for d in kept:
                    norm = TRACKED.get(d.label, d.label)
                    seen_raw_all.add(norm)
                    if d.label in TRACKED and norm not in FURNITURE:
                        seen_non_furn.add(norm)
                if item["id"] == "hmdb51_drink":
                    if any(d.label == "bottle" for d in kept):
                        hmdb_drink_bottle += 1
                    if any(d.label == "cell phone" for d in kept):
                        hmdb_drink_phone += 1
                if item["id"] == "hmdb51_eat":
                    if any(d.label in ("pizza", "sandwich", "apple", "banana", "cake", "donut", "hot dog") for d in kept):
                        hmdb_eat_food += 1
                if item["task"] == "objects":
                    allowed = set(item.get("expected_objects", [])) | set(item.get("perhaps_objects", []))
                    now_obj = {TRACKED[d.label] for d in kept if d.label in TRACKED and TRACKED[d.label] not in FURNITURE}
                    if "phone" in (now_obj - allowed):
                        fp_phone_frames += 1
                if item["task"] == "tracking_posture":
                    caviar_total += 1
                    if any(p.confidence >= min_conf for p in people):
                        caviar_person_frames += 1
                    h, w = img.shape[:2]
                    for d in kept:
                        bw, bh = d.bbox[2] - d.bbox[0], d.bbox[3] - d.bbox[1]
                        if (bw * bh) / max(w * h, 1) > 0.25 and d.label in TRACKED and TRACKED[d.label] not in FURNITURE:
                            caviar_big_obj_fp += 1
            if item["task"] == "objects":
                exp = set(item.get("expected_objects", []))
                per = set(item.get("perhaps_objects", []))
                allowed = exp | per
                fps = seen_non_furn - allowed
                obj_tp += len(exp & seen_non_furn)
                obj_fn += len(exp - seen_non_furn)
                obj_fp += len(fps)
                if "phone" in fps:
                    fp_phone_clips += 1
                if "scissors" in fps:
                    fp_scissors_clips += 1
        p50, p95 = np.percentile(times, [50, 95]).tolist()
        prec = obj_tp / max(obj_tp + obj_fp, 1)
        rec = obj_tp / max(obj_tp + obj_fn, 1)
        row = {
            "detector": name,
            "input_size": det.input_size,
            "min_conf": min_conf,
            "det_p50_ms": round(p50, 1),
            "det_p95_ms": round(p95, 1),
            "det_fps": round(1000.0 / max(p50, 1e-3), 2),
            "mixkit_obj_tp": obj_tp,
            "mixkit_obj_fp": obj_fp,
            "mixkit_obj_fn": obj_fn,
            "mixkit_precision": round(prec, 3),
            "mixkit_recall": round(rec, 3),
            "fp_phone_clips": fp_phone_clips,
            "fp_phone_frames": fp_phone_frames,
            "fp_scissors_clips": fp_scissors_clips,
            "caviar_person_frame_pct": round(100.0 * caviar_person_frames / max(caviar_total, 1), 1),
            "caviar_oversized_obj_fp": caviar_big_obj_fp,
            "hmdb51_drink_bottle_frames": hmdb_drink_bottle,
            "hmdb51_drink_phone_frames": hmdb_drink_phone,
            "hmdb51_eat_food_frames": hmdb_eat_food,
        }
        rows.append(row)
        print(
            f"  {name:14} ({det.input_size}px) | P50={p50:5.1f}ms P95={p95:5.1f}ms | "
            f"Mixkit P/R={prec:.2f}/{rec:.2f} PhFP={fp_phone_clips}c/{fp_phone_frames}f | "
            f"CAVIAR={row['caviar_person_frame_pct']:4.1f}% bigFP={caviar_big_obj_fp} | "
            f"drink bot/ph={hmdb_drink_bottle}/{hmdb_drink_phone} eat_food={hmdb_eat_food}",
            flush=True,
        )

    out_path = OUT / "benchmark_9e_detectors_1fps.json"
    out_path.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
