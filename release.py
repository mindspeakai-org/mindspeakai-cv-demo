"""Write down exactly what this release candidate is, or check that it hasn't changed since.

  backend/.venv/bin/python release.py          # writes RELEASE_CANDIDATE.json
  backend/.venv/bin/python release.py --check  # says what differs from it now

It covers all four repositories, committed or not. It reads no recordings and no database, and
holds no names or folders.
"""

import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from cvpipeline import doctor, faces, posture_train, room, scene
from cvpipeline.models import MODELS, model_path
from cvpipeline.scenarios import SCENARIOS
from demo_api import config, diagnostics, history, household
from demo_api.store import SCHEMA_VERSION

ROOT = Path(__file__).parent
MANIFEST = ROOT / "RELEASE_CANDIDATE.json"
REPOSITORIES = {"parent": ".", "backend": "backend", "frontend": "frontend", "pipeline": "pipeline"}
LOCKS = ("backend/uv.lock", "pipeline/uv.lock", "frontend/pnpm-lock.yaml")
# What may differ on another day, or another computer, without the release being another one
VARIES = ("written_at", "hardware")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(*command: str) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True, cwd=ROOT).stdout


def repository(folder: str) -> dict:
    """The commit it stands on, and every file that differs from it."""
    git = ("git", "-C", folder)
    base = ROOT / folder
    changed = {}
    kinds = {"M": "changed", "D": "deleted", "A": "new"}
    for line in run(*git, "diff", "--name-status", "--no-renames", "HEAD").splitlines():
        kind, name = line.split("\t", 1)
        if (base / name).is_dir():
            continue  # a submodule: it has its own entry
        changed[name] = {"what": kinds.get(kind, kind)}
    for name in run(*git, "ls-files", "--others", "--exclude-standard").splitlines():
        changed[name] = {"what": "new"}
    changed.pop(MANIFEST.name, None)
    for name, entry in changed.items():
        if (base / name).exists():
            entry["sha256"] = sha256(base / name)
    return {
        "commit": run(*git, "rev-parse", "HEAD").strip(),
        "branch": run(*git, "branch", "--show-current").strip(),
        "uncommitted": dict(sorted(changed.items())),
    }


def manifest() -> dict:
    hardware = diagnostics.machine()
    hardware.pop("load_average")
    settings = (ROOT / "frontend/package.json").read_text()
    detector = scene.OPERATING.get(
        scene.DEFAULT_DETECTOR, (scene.MIN_CONFIDENCE, scene.WEAK_PERSON)
    )
    return {
        "release_candidate": "9B",
        "written_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "repositories": {name: repository(folder) for name, folder in REPOSITORIES.items()},
        "dependencies": {
            "python_packages": diagnostics.versions()["packages"],
            "node": run("node", "--version").strip(),
            "pnpm": run("pnpm", "--version").strip(),
            "ffmpeg": run("ffmpeg", "-version").split()[2],
            "dashboard_packages": json.loads(settings)["dependencies"],
            "lock_files": {name: sha256(ROOT / name) for name in LOCKS},
        },
        "models": {
            name: {
                "file": model_path(name).name,
                "source": MODELS[name][0],
                "sha256": MODELS[name][1],
                "here_and_matches": model_path(name).exists()
                and sha256(model_path(name)) == MODELS[name][1],
            }
            for name in doctor.NEEDED
        }
        | {"posture (shipped)": {"sha256": sha256(posture_train.BUILTIN_MODEL_PATH)}},
        "configuration": {
            "detector": scene.DEFAULT_DETECTOR,
            "detector_thresholds": dict(zip(("person", "weak_person"), detector, strict=True)),
            "detector_schedule": "always",
            "pose_every_seconds": {"fast": room.POSE_FAST, "slow": room.POSE_SLOW},
            "names_from_faces": {
                "looks_needed": room.KNOWN_VOTES,
                "least_likeness": faces.MATCH,
                "a_stranger_is_below": room.UNLIKE,
                "least_face_width": room.FACE_LEAST,
                "seconds_missing_before_a_name_ends": room.ABSENT_KEEP,
            },
            "probably_from_clothes": {
                "least_likeness": {"elsewhere": room.ALIKE, "same_track": room.ALIKE_SAME_TRACK},
                "seconds_since_known": room.LIKELY_WITHIN,
                "seconds_believed": room.LIKELY_FOR,
            },
            "history_days": history.RETENTION_DAYS,
            "longest_recording_seconds": config.MAX_RECORDING_SECONDS,
            "least_free_disk_gb": config.MIN_FREE_BYTES / 2**30,
            "settings_that_change_it": list(diagnostics.SETTINGS),
        },
        "database_schema_version": SCHEMA_VERSION,
        "evaluation": {
            "scenarios": len(SCENARIOS),
            "hours_between_sittings": household.SAME_SITTING.total_seconds() / 3600,
            "test_footage": "recorded for testing only; a model that learned from it, from its"
            " session, or from footage since deleted is refused",
            "a_new_model_must": "pass every check in posture_train.evaluate_promotion_gates,"
            " including doing no worse than the active model",
            "used_up": ["CAUCAFall", "Phase 9A held-out set (CAVIAR and GMDCSA24 subjects 3, 4)"],
            "never_opened": ["stage8-holdout", "stage9-holdout"],
        },
        "hardware": hardware,
    }


def differences(before, now, where="") -> list[str]:
    if isinstance(before, dict) and isinstance(now, dict):
        found = []
        for key in sorted({*before, *now}):
            if not where and key in VARIES:
                continue
            found += differences(before.get(key), now.get(key), f"{where}/{key}".lstrip("/"))
        return found
    return [] if before == now else [where]


def main() -> None:
    now = manifest()
    if "--check" not in sys.argv:
        MANIFEST.write_text(json.dumps(now, indent=2) + "\n")
        changed = {name: len(r["uncommitted"]) for name, r in now["repositories"].items()}
        print(f"Wrote {MANIFEST.name}. Files not committed: {changed}")
        return
    found = differences(json.loads(MANIFEST.read_text()), now)
    print("\n".join(["Different from the release candidate:", *found]) if found else "Unchanged.")
    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
