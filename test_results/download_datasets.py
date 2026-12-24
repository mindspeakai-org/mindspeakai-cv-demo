"""Download 30 diverse, non-repeating videos across 5 common public video datasets:
  - 12 Mixkit indoor/object clips (from pipeline/evaluation/objects_clips.json test split)
  - 10 HMDB51 action clips (10 distinct classes streamed from Sina272/hmdb51-v4 test shard)
  -  3 UCF101 action clips (3 distinct classes from sayakpaul/ucf101-subset)
  -  3 CAVIAR multi-person tracking clips (from University of Edinburgh CAVIARDATA1)
  -  2 Kinetics-400 mini clips (2 distinct classes from nateraw/kinetics-mini val split)

Saves clips to test_results/raw/ and metadata to test_results/manifest.json.
"""

from __future__ import annotations

import json
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "test_results"
RAW = OUT / "raw"
RAW.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; mindspeakai-eval/1.0)"}

MIXKIT_PICKS = [
    ("247", "test"),
    ("808", "test"),
    ("4758", "test"),
    ("4793", "test"),
    ("4801", "test"),
    ("14648", "test"),
    ("17569", "test"),
    ("20766", "test"),
    ("36035", "test"),
    ("41638", "test"),
    ("43893", "test"),
    ("4533", "test"),  # hard/negative desk scene (no "there" objects, only "perhaps")
]

HMDB_TARGET_CLASSES = [
    "drink",
    "eat",
    "brush_hair",
    "smoke",
    "pour",
    "clap",
    "wave",
    "talk",
    "laugh",
    "fall_floor",
]

CAVIAR_PICKS = [
    ("Rest_InChair", "https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/Rest_InChair/Rest_InChair.mpg", ["sitting", "standing", "walking"]),
    ("Browse_WhileWaiting1", "https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/Browse_WhileWaiting1/Browse_WhileWaiting1.mpg", ["standing", "walking", "multi_person"]),
    ("LeftBag", "https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/LeftBag/LeftBag.mpg", ["walking", "multi_person", "abandoned_bag"]),
]


def download_file(url: str, dest: Path, timeout: int = 30) -> bool:
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"  [cached] {dest.name} ({dest.stat().st_size // 1024} KB)")
        return True
    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
        if len(data) < 5_000:
            print(f"  [skip tiny] {dest.name}: {len(data)} bytes")
            return False
        dest.write_bytes(data)
        print(f"  [ok] {dest.name} ({len(data) // 1024} KB)")
        return True
    except Exception as exc:
        print(f"  [err] {dest.name}: {exc}")
        return False


def fetch_mixkit() -> list[dict]:
    print("\n=== 1. Mixkit (12 clips) ===")
    clips_meta = json.loads((ROOT / "pipeline/evaluation/objects_clips.json").read_text())
    items: list[dict] = []
    for vid, split in MIXKIT_PICKS:
        url = f"https://assets.mixkit.co/videos/{vid}/{vid}-720.mp4"
        dest = RAW / f"mixkit_{vid}.mp4"
        if not download_file(url, dest):
            continue
        gt = clips_meta[split][vid]
        items.append(
            {
                "id": f"mixkit_{vid}",
                "dataset": "Mixkit (objects_clips.json)",
                "task": "objects",
                "file": str(dest.relative_to(ROOT)),
                "source_url": url,
                "split": split,
                "expected_objects": gt.get("there", []),
                "perhaps_objects": gt.get("perhaps", []),
                "expected_actions": [],
                "expected_postures": [],
                "notes": f"Ground-truth objects from objects_clips.json ({split})",
            }
        )
    return items


def fetch_hmdb51() -> list[dict]:
    print("\n=== 2. HMDB51 test shard (10 distinct classes) ===")
    # Stream Sina272/hmdb51-v4 test shard (contains metadata + avi files)
    tar_url = "https://huggingface.co/datasets/Sina272/hmdb51-v4/resolve/main/shards/test-000000.tar"
    # First read metadata_test.csv to map clip basename -> class
    meta_url = "https://huggingface.co/datasets/Sina272/hmdb51-v4/resolve/main/metadata_test.csv"
    label_by_stem: dict[str, str] = {}
    with urllib.request.urlopen(urllib.request.Request(meta_url, headers=HEADERS), timeout=20) as r:
        for line in r.read().decode("utf-8", "replace").splitlines()[1:]:
            if "," not in line:
                continue
            fname, label = line.split(",", 1)
            stem = Path(fname.strip()).stem
            label_by_stem[stem] = label.strip()

    wanted = set(HMDB_TARGET_CLASSES)
    got: dict[str, dict] = {}
    seen_stems: set[str] = set()

    # Check already downloaded
    for cls in list(wanted):
        matches = list(RAW.glob(f"hmdb51_{cls}_*.avi"))
        if matches:
            dest = matches[0]
            stem = dest.stem.removeprefix(f"hmdb51_{cls}_")
            got[cls] = _hmdb_entry(cls, stem, dest, tar_url)
            wanted.discard(cls)

    if wanted:
        print(f"  Streaming {tar_url} until classes found: {sorted(wanted)}")
        req = urllib.request.Request(tar_url, headers=HEADERS)
        entries_seen = 0
        pending_avi: dict[str, bytes] = {}
        pending_meta: dict[str, dict] = {}
        sample_printed = False

        def _try_save(key: str) -> bool:
            if key not in pending_avi or key not in pending_meta:
                return False
            data = pending_avi.pop(key)
            meta = pending_meta.pop(key)
            if not sample_printed:
                print(f"  [meta sample] {meta}")
            raw_cls = str(meta.get("label") or meta.get("class") or meta.get("category") or "").strip()
            orig_path = str(meta.get("file_name") or meta.get("path") or meta.get("video") or key)
            stem = Path(orig_path).stem
            if not raw_cls:
                raw_cls = label_by_stem.get(stem, "")
            if not raw_cls:
                for c in wanted:
                    if f"_{c}_" in stem:
                        raw_cls = c
                        break
            if raw_cls not in wanted or stem in seen_stems or len(data) < 20_000:
                return False
            short_stem = stem[:40]
            dest = RAW / f"hmdb51_{raw_cls}_{short_stem}.avi"
            dest.write_bytes(data)
            seen_stems.add(stem)
            got[raw_cls] = _hmdb_entry(raw_cls, stem, dest, tar_url)
            wanted.discard(raw_cls)
            print(f"  [ok] hmdb51 {raw_cls}: {dest.name} ({len(data) // 1024} KB, after {entries_seen} tar entries)")
            return True

        with urllib.request.urlopen(req, timeout=180) as resp:
            with tarfile.open(fileobj=resp, mode="r|") as tf:
                for member in tf:
                    entries_seen += 1
                    if not member.isfile():
                        continue
                    name = Path(member.name).name
                    key = Path(name).stem
                    ext = Path(name).suffix.lower()
                    if ext == ".avi":
                        fobj = tf.extractfile(member)
                        if fobj is not None:
                            pending_avi[key] = fobj.read()
                            _try_save(key)
                            if not wanted:
                                break
                    elif ext == ".json":
                        fobj = tf.extractfile(member)
                        if fobj is not None:
                            try:
                                pending_meta[key] = json.loads(fobj.read().decode("utf-8", "replace"))
                            except Exception:
                                pending_meta[key] = {}
                            _try_save(key)
                            sample_printed = True
                            if not wanted:
                                break
                    # Prevent unbounded memory growth while skipping unwanted classes
                    if len(pending_avi) > 8:
                        oldest = next(iter(pending_avi))
                        if oldest not in pending_meta:
                            pending_avi.pop(oldest, None)
    if wanted:
        print(f"  [warn] missing HMDB51 classes in shard: {sorted(wanted)}")
    return [got[c] for c in HMDB_TARGET_CLASSES if c in got]


def _hmdb_entry(cls: str, stem: str, dest: Path, tar_url: str) -> dict:
    action_map = {
        "drink": ["drinking"],
        "eat": ["eating"],
        "brush_hair": ["combing_hair"],
        "wave": ["waving"],
        "clap": ["clapping"],
        "pour": ["pouring"],
        "smoke": ["smoking"],
        "talk": [],
        "laugh": [],
        "fall_floor": [],
    }
    posture_map = {
        "fall_floor": ["lying"],
    }
    return {
        "id": f"hmdb51_{cls}",
        "dataset": "HMDB51 (test split)",
        "task": "actions",
        "file": str(dest.relative_to(ROOT)),
        "source_url": tar_url,
        "split": "test",
        "original_name": stem,
        "expected_objects": [],
        "perhaps_objects": [],
        "expected_actions": action_map.get(cls, []),
        "expected_postures": posture_map.get(cls, []),
        "raw_label": cls,
        "notes": f"HMDB51 class '{cls}' ({stem})",
    }


def fetch_ucf101() -> list[dict]:
    print("\n=== 3. UCF101 (3 distinct classes) ===")
    items: list[dict] = []
    # Two direct standalone files at repo root of sayakpaul/ucf101-subset
    direct = [
        ("BabyCrawling", "v_BabyCrawling_g19_c02.avi"),
        ("BasketballDunk", "v_BasketballDunk_g14_c06.avi"),
    ]
    base = "https://huggingface.co/datasets/sayakpaul/ucf101-subset/resolve/main"
    for cls, fname in direct:
        url = f"{base}/{fname}"
        dest = RAW / f"ucf101_{cls}_{fname}"
        if download_file(url, dest):
            items.append(
                {
                    "id": f"ucf101_{cls}",
                    "dataset": "UCF101 (subset)",
                    "task": "actions",
                    "file": str(dest.relative_to(ROOT)),
                    "source_url": url,
                    "split": "subset",
                    "raw_label": cls,
                    "expected_objects": [],
                    "perhaps_objects": [],
                    "expected_actions": [],
                    "expected_postures": ["lying"] if cls == "BabyCrawling" else ["standing"],
                    "notes": f"UCF101 class '{cls}' — out-of-distribution action check (should not falsely trigger drink/eat/comb)",
                }
            )
    # Grab 1 more distinct indoor action class by streaming UCF101_subset.tar.gz
    tar_url = f"{base}/UCF101_subset.tar.gz"
    preferred = ("ApplyEyeMakeup", "ApplyLipstick", "Haircut", "BrushTeeth", "BrushingTeeth", "Typing", "BlowDryHair")
    existing = list(RAW.glob("ucf101_extra_*.avi"))
    if existing:
        dest = existing[0]
        cls = dest.stem.split("_")[2]
        items.append(
            {
                "id": f"ucf101_{cls}",
                "dataset": "UCF101 (subset)",
                "task": "actions",
                "file": str(dest.relative_to(ROOT)),
                "source_url": tar_url,
                "split": "subset",
                "raw_label": cls,
                "expected_objects": [],
                "perhaps_objects": [],
                "expected_actions": [],
                "expected_postures": [],
                "notes": f"UCF101 class '{cls}' — indoor upper-body action test",
            }
        )
    else:
        print(f"  Streaming {tar_url} for one indoor upper-body class...")
        req = urllib.request.Request(tar_url, headers=HEADERS)
        fallback = None
        with urllib.request.urlopen(req, timeout=120) as resp:
            with tarfile.open(fileobj=resp, mode="r|") as tf:
                for member in tf:
                    if not member.isfile() or not member.name.lower().endswith(".avi"):
                        continue
                    fname = Path(member.name).name
                    cls = Path(member.name).parent.name
                    if cls in ("BabyCrawling", "BasketballDunk"):
                        continue
                    if cls in preferred or (fallback is None and cls not in ("train", "val", "test")):
                        fobj = tf.extractfile(member)
                        if fobj is None:
                            continue
                        data = fobj.read()
                        if len(data) < 20_000:
                            continue
                        if cls in preferred:
                            dest = RAW / f"ucf101_extra_{cls}_{fname}"
                            dest.write_bytes(data)
                            print(f"  [ok] ucf101 {cls}: {dest.name} ({len(data) // 1024} KB)")
                            items.append(
                                {
                                    "id": f"ucf101_{cls}",
                                    "dataset": "UCF101 (subset)",
                                    "task": "actions",
                                    "file": str(dest.relative_to(ROOT)),
                                    "source_url": tar_url,
                                    "split": "subset",
                                    "raw_label": cls,
                                    "expected_objects": [],
                                    "perhaps_objects": [],
                                    "expected_actions": [],
                                    "expected_postures": [],
                                    "notes": f"UCF101 class '{cls}' — indoor upper-body action test",
                                }
                            )
                            fallback = None
                            break
                        elif fallback is None:
                            fallback = (cls, fname, data)
                if fallback is not None:
                    cls, fname, data = fallback
                    dest = RAW / f"ucf101_extra_{cls}_{fname}"
                    dest.write_bytes(data)
                    print(f"  [ok] ucf101 fallback {cls}: {dest.name} ({len(data) // 1024} KB)")
                    items.append(
                        {
                            "id": f"ucf101_{cls}",
                            "dataset": "UCF101 (subset)",
                            "task": "actions",
                            "file": str(dest.relative_to(ROOT)),
                            "source_url": tar_url,
                            "split": "subset",
                            "raw_label": cls,
                            "expected_objects": [],
                            "perhaps_objects": [],
                            "expected_actions": [],
                            "expected_postures": [],
                            "notes": f"UCF101 class '{cls}' — out-of-distribution action check",
                        }
                    )
    return items


def fetch_caviar() -> list[dict]:
    print("\n=== 4. CAVIAR (3 multi-person surveillance clips) ===")
    items: list[dict] = []
    for name, url, tags in CAVIAR_PICKS:
        dest = RAW / f"caviar_{name}.mpg"
        if not download_file(url, dest, timeout=60):
            continue
        items.append(
            {
                "id": f"caviar_{name}",
                "dataset": "CAVIAR (Edinburgh)",
                "task": "tracking_posture",
                "file": str(dest.relative_to(ROOT)),
                "source_url": url,
                "split": "public",
                "raw_label": name,
                "expected_objects": [],
                "perhaps_objects": ["handbag", "backpack", "suitcase"] if "Bag" in name else [],
                "expected_actions": [],
                "expected_postures": ["sitting", "walking"] if "Chair" in name else ["walking", "standing"],
                "notes": f"CAVIAR surveillance sequence: {', '.join(tags)}",
            }
        )
    return items


def fetch_kinetics() -> list[dict]:
    print("\n=== 5. Kinetics-400 mini (2 distinct classes) ===")
    items: list[dict] = []
    for cls in ("bowling", "marching"):
        api_url = f"https://huggingface.co/api/datasets/nateraw/kinetics-mini/tree/main/val/{cls}"
        try:
            with urllib.request.urlopen(urllib.request.Request(api_url, headers=HEADERS), timeout=15) as r:
                files = [it for it in json.loads(r.read()) if it.get("type") == "file" and it["path"].endswith(".mp4")]
        except Exception as exc:
            print(f"  [err] kinetics {cls} list: {exc}")
            continue
        if not files:
            continue
        # Pick smallest/cleanest file
        files.sort(key=lambda it: it.get("size") or 9_999_999)
        chosen = files[0]
        fname = Path(chosen["path"]).name
        url = f"https://huggingface.co/datasets/nateraw/kinetics-mini/resolve/main/{chosen['path']}"
        dest = RAW / f"kinetics400_{cls}_{fname}"
        if download_file(url, dest, timeout=60):
            items.append(
                {
                    "id": f"kinetics400_{cls}",
                    "dataset": "Kinetics-400 (mini val)",
                    "task": "actions",
                    "file": str(dest.relative_to(ROOT)),
                    "source_url": url,
                    "split": "val",
                    "raw_label": cls,
                    "expected_objects": [],
                    "perhaps_objects": [],
                    "expected_actions": [],
                    "expected_postures": ["walking"] if cls == "marching" else ["standing"],
                    "notes": f"Kinetics-400 class '{cls}' — out-of-distribution action & posture check",
                }
            )
    return items


def main() -> None:
    manifest: list[dict] = []
    manifest.extend(fetch_mixkit())
    manifest.extend(fetch_hmdb51())
    manifest.extend(fetch_ucf101())
    manifest.extend(fetch_caviar())
    manifest.extend(fetch_kinetics())

    # Deduplicate by id just in case
    seen: set[str] = set()
    unique: list[dict] = []
    for item in manifest:
        if item["id"] not in seen:
            seen.add(item["id"])
            unique.append(item)

    out_path = OUT / "manifest.json"
    out_path.write_text(json.dumps(unique, indent=2) + "\n")
    print(f"\nSaved {len(unique)} unique videos to {out_path}")
    by_ds: dict[str, int] = {}
    for item in unique:
        by_ds[item["dataset"]] = by_ds.get(item["dataset"], 0) + 1
    for ds, count in by_ds.items():
        print(f"  - {ds}: {count}")


if __name__ == "__main__":
    main()
