"""Offline Phase 9E.3 benchmark: evaluate MobileCLIP & SigLIP on hard object crops
from the 30-video regression set using onnxruntime in the local evaluation venv.

Note: This is an offline experiment ONLY. Production code in
`pipeline/src/cvpipeline/verifier.py` never references `/tmp`.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from tokenizers import Tokenizer
import onnxruntime as ort

ROOT = Path(__file__).resolve().parent.parent
TMP_SIGLIP = Path("/tmp/ms-siglip.HS3tRy")

VOCAB = [
    "mobile phone",
    "remote control",
    "computer mouse",
    "computer keyboard",
    "laptop computer",
    "bottle",
    "cup or mug",
    "wine glass",
    "bowl",
    "spoon",
    "book",
    "clock",
    "handbag",
    "backpack",
    "suitcase",
    "pair of scissors",
    "makeup brush or eyeliner",
    "perfume bottle",
    "pizza or food",
    "bare human hand",
    "potted plant leaf",
    "background wall or furniture",
]

# Short-name mapping to compare against ground truth
CANON = {
    "mobile phone": "phone",
    "remote control": "remote",
    "computer mouse": "mouse",
    "computer keyboard": "keyboard",
    "laptop computer": "laptop",
    "bottle": "bottle",
    "cup or mug": "cup",
    "wine glass": "glass",
    "bowl": "bowl",
    "spoon": "spoon",
    "book": "book",
    "clock": "clock",
    "handbag": "handbag",
    "backpack": "backpack",
    "suitcase": "suitcase",
    "pair of scissors": "scissors",
    "makeup brush or eyeliner": "makeup_brush",
    "perfume bottle": "bottle",
    "pizza or food": "food",
    "bare human hand": "hand",
    "potted plant leaf": "plant",
    "background wall or furniture": "background",
}

# Ground-truth hard crops sampled from mid-frame of our 30 videos (representative boxes)
CASES = [
    ("mixkit_14648", "remote", "test_results/raw/mixkit_14648.mp4", 2.5),
    ("mixkit_17569", "mouse", "test_results/raw/mixkit_17569.mp4", 2.5),
    ("mixkit_20766", "bottle", "test_results/raw/mixkit_20766.mp4", 2.5),
    ("mixkit_247", "phone", "test_results/raw/mixkit_247.mp4", 2.5),
    ("mixkit_4533", "keyboard", "test_results/raw/mixkit_4533.mp4", 2.5),
    ("mixkit_808", "cup", "test_results/raw/mixkit_808.mp4", 2.5),
    ("mixkit_4793", "book", "test_results/raw/mixkit_4793.mp4", 2.5),
    ("mixkit_4801", "laptop", "test_results/raw/mixkit_4801.mp4", 2.5),
    ("hmdb51_drink", "bottle", "test_results/raw/hmdb51_drink_test-0000300.avi", 1.2),
    ("hmdb51_eat", "food", "test_results/raw/hmdb51_eat_test-0000330.avi", 0.6),
    ("ucf101_ApplyEyeMakeup", "makeup_brush", "test_results/raw/ucf101_extra_ApplyEyeMakeup_v_ApplyEyeMakeup_g10_c05.avi", 2.0),
]


def grab_frame(path: Path, _sec: float) -> Image.Image:
    return Image.open(path).convert("RGB")


def unit(x: np.ndarray) -> np.ndarray:
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


def run_model(name: str, folder: Path, pad_token: str, pad_id: int, max_len: int, norm_mode: str, frames: list[tuple[str, str, np.ndarray]]) -> dict:
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    ort.disable_telemetry_events()
    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tok.enable_padding(length=max_len, pad_id=pad_id, pad_token=pad_token)
    text_sess = ort.InferenceSession(str(folder / "text_model_quantized.onnx"), opts, providers=["CPUExecutionProvider"])
    prompts = [f"a photo of a {w}" for w in VOCAB]
    enc = tok.encode_batch(prompts)
    ids = np.asarray([e.ids for e in enc], dtype=np.int64)
    in_names = [i.name for i in text_sess.get_inputs()]
    out_names = [o.name for o in text_sess.get_outputs()]
    out_key = "pooler_output" if "pooler_output" in out_names else ("text_embeds" if "text_embeds" in out_names else out_names[0])
    vecs = []
    for i in range(len(ids)):
        feed = {"input_ids": ids[i:i+1]}
        if "attention_mask" in in_names:
            feed["attention_mask"] = np.asarray([enc[i].attention_mask], dtype=np.int64)
        vecs.append(text_sess.run([out_key], feed)[0])
    text_vecs = unit(np.concatenate(vecs, axis=0))
    del text_sess

    vis_sess = ort.InferenceSession(str(folder / "vision_model_quantized.onnx"), opts, providers=["CPUExecutionProvider"])
    v_out = [o.name for o in vis_sess.get_outputs()]
    v_key = "pooler_output" if "pooler_output" in v_out else ("image_embeds" if "image_embeds" in v_out else v_out[0])
    v_in = vis_sess.get_inputs()[0].name
    shape = vis_sess.get_inputs()[0].shape
    sz = int(shape[-1]) if isinstance(shape[-1], int) else 224

    def embed(img_pil: Image.Image) -> tuple[np.ndarray, float]:
        t0 = time.perf_counter()
        pil = img_pil.resize((sz, sz), Image.Resampling.BICUBIC)
        arr = np.asarray(pil, dtype=np.float32) / 255.0
        if norm_mode == "siglip":
            arr = (arr - 0.5) / 0.5
        arr = np.transpose(arr, (2, 0, 1))[None].copy()
        vec = unit(vis_sess.run([v_key], {v_in: arr})[0])
        return vec, (time.perf_counter() - t0) * 1000.0

    # Warmup
    embed(Image.new("RGB", (224, 224)))

    rows = []
    times = []
    correct = 0
    for cid, gt, img in frames:
        # Use central 70% crop representing object-in-context proposal
        w, h = img.size
        crop = img.crop((int(w * 0.15), int(h * 0.1), int(w * 0.85), int(h * 0.9)))
        vec, ms = embed(crop)
        times.append(ms)
        sims = (text_vecs @ vec.T).ravel()
        order = np.argsort(-sims)[:3]
        top3 = [(CANON[VOCAB[i]], round(float(sims[i]), 3)) for i in order]
        hit = top3[0][0] == gt
        correct += int(hit)
        rows.append({"id": cid, "gt": gt, "top3": top3, "hit": hit, "ms": round(ms, 1)})
    return {
        "model": name,
        "input_size": sz,
        "correct_top1": correct,
        "total": len(frames),
        "p50_ms": round(float(np.percentile(times, 50)), 1),
        "p95_ms": round(float(np.percentile(times, 95)), 1),
        "rows": rows,
    }


def main() -> None:
    frames = []
    for cid, gt, _rel, sec in CASES:
        p = ROOT / "test_results" / "scratch_crops" / f"{cid}.png"
        if p.is_file():
            frames.append((cid, gt, grab_frame(p, sec)))
    results = []
    for cfg in [
        ("siglip-base-p16-224-q", TMP_SIGLIP, "</s>", 1, 64, "siglip"),
        ("mobileclip-q", TMP_SIGLIP / "mobile", "<|endoftext|>", 0, 77, "clip01"),
    ]:
        try:
            r = run_model(*cfg, frames=frames)
            results.append(r)
            print(f"\n=== {r['model']} ({r['input_size']}px): {r['correct_top1']}/{r['total']} top-1 | p50={r['p50_ms']}ms p95={r['p95_ms']}ms ===")
            for row in r["rows"]:
                mark = "OK " if row["hit"] else "ERR"
                print(f"  [{mark}] {row['id']:22} gt={row['gt']:12} top3={row['top3']} ({row['ms']}ms)")
        except Exception as exc:
            print(f"ERR running {cfg[0]}: {exc}")

    out_path = ROOT / "test_results" / "benchmark_9e_verifiers.json"
    out_path.write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nSaved {out_path}")


if __name__ == "__main__":
    main()
