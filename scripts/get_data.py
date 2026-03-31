"""Automated data acquisition for MyFixit + GSMArena datasets.

This script may use network access. The Dash app itself remains offline-first.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
MYFIXIT_DIR = DATA_DIR / "myfixit"
GSMARENA_DIR = DATA_DIR / "gsmarena"
SOURCES_DIR = DATA_DIR / "_sources"
MYFIXIT_REPO_DIR = SOURCES_DIR / "myfixit_repo"
MYFIXIT_JSONS_DIR = MYFIXIT_REPO_DIR / "jsons"
MYFIXIT_SUBSETS_DIR = MYFIXIT_DIR / "subsets"
GSMARENA_SOURCE_DIR = SOURCES_DIR / "gsmarena_kaggle"

MYFIXIT_REPO_URL = "https://github.com/rub-ksv/MyFixit-Dataset"
KAGGLE_DATASET = "msainani/gsmarena-mobile-devices"


def _run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(f"$ {' '.join(cmd)}")
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=check, text=True)


def _ensure_dirs() -> None:
    for p in [MYFIXIT_DIR, GSMARENA_DIR, SOURCES_DIR, MYFIXIT_SUBSETS_DIR, GSMARENA_SOURCE_DIR]:
        p.mkdir(parents=True, exist_ok=True)


def _has_kaggle_credentials() -> bool:
    if os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"):
        return True
    home = Path.home()
    kaggle_json = home / ".kaggle" / "kaggle.json"
    return kaggle_json.exists()


def _clone_or_pull_myfixit() -> None:
    if not shutil.which("git"):
        raise RuntimeError("git is required but not found in PATH")

    if MYFIXIT_REPO_DIR.exists() and (MYFIXIT_REPO_DIR / ".git").exists():
        print("Updating existing MyFixit source repository...")
        _run(["git", "pull", "--ff-only"], cwd=MYFIXIT_REPO_DIR)
        return

    if MYFIXIT_REPO_DIR.exists() and not (MYFIXIT_REPO_DIR / ".git").exists():
        raise RuntimeError(f"{MYFIXIT_REPO_DIR} exists but is not a git repository")

    print("Cloning MyFixit source repository...")
    _run(["git", "clone", MYFIXIT_REPO_URL, str(MYFIXIT_REPO_DIR)])


def _copy_myfixit_jsonl(limit_files: int | None = None) -> int:
    if not MYFIXIT_JSONS_DIR.exists():
        raise RuntimeError(f"Expected jsons directory not found: {MYFIXIT_JSONS_DIR}")

    files = sorted(MYFIXIT_JSONS_DIR.glob("*.json"))
    if not files:
        files = sorted(MYFIXIT_JSONS_DIR.glob("*.jsonl"))
    if not files:
        raise RuntimeError(f"No JSON or JSONL files found in {MYFIXIT_JSONS_DIR}")

    if limit_files and limit_files > 0:
        files = files[:limit_files]

    copied = 0
    for src in files:
        dst_name = src.stem + ".jsonl"
        dst = MYFIXIT_DIR / dst_name

        # Normalize into JSONL (1 object per line) to match loader expectations.
        if src.suffix.lower() == ".jsonl":
            shutil.copy2(src, dst)
            copied += 1
            continue

        with src.open("r", encoding="utf-8") as f_in, dst.open("w", encoding="utf-8") as f_out:
            content = json.load(f_in)
            if isinstance(content, list):
                for obj in content:
                    f_out.write(json.dumps(obj, ensure_ascii=False) + "\n")
            elif isinstance(content, dict):
                f_out.write(json.dumps(content, ensure_ascii=False) + "\n")
            else:
                continue
        copied += 1

    print(f"MyFixit copied/normalized files: {copied} -> {MYFIXIT_DIR}")
    return copied


def _run_optional_myfixit_search(search_args: list[str]) -> None:
    search_script = MYFIXIT_REPO_DIR / "search.py"
    if not search_script.exists():
        print("MyFixit search.py not found; skipping subset generation.")
        return

    if not search_args:
        print("No --search-arg provided; skipping subset generation.")
        return

    output_hint = MYFIXIT_SUBSETS_DIR / "subset.jsonl"
    resolved_args = [a.replace("{output}", str(output_hint)) for a in search_args]

    print("Running optional MyFixit subset search...")
    cmd = [sys.executable, str(search_script), *resolved_args]
    _run(cmd, cwd=MYFIXIT_REPO_DIR, check=False)

    produced = list(MYFIXIT_REPO_DIR.glob("*.json")) + list(MYFIXIT_REPO_DIR.glob("*.jsonl"))
    for src in produced:
        if src.name.lower().startswith("subset") or src.name.lower().startswith("search"):
            shutil.copy2(src, MYFIXIT_SUBSETS_DIR / src.name)

    print(f"Subset artifacts (if any) available under: {MYFIXIT_SUBSETS_DIR}")


def _download_gsmarena_kaggle() -> Path | None:
    if not _has_kaggle_credentials():
        return None

    kaggle_cli = shutil.which("kaggle")
    if not kaggle_cli:
        print("Kaggle CLI not found. Install with: pip install kaggle")
        return None

    GSMARENA_SOURCE_DIR.mkdir(parents=True, exist_ok=True)
    print("Downloading GSMArena dataset from Kaggle...")
    _run(
        [
            kaggle_cli,
            "datasets",
            "download",
            "-d",
            KAGGLE_DATASET,
            "-p",
            str(GSMARENA_SOURCE_DIR),
            "--unzip",
            "-f",
            "archive.zip",
        ],
        check=False,
    )

    # Retry without explicit -f archive.zip if Kaggle uses different archive naming.
    csvs = sorted(GSMARENA_SOURCE_DIR.glob("*.csv"))
    if not csvs:
        _run(
            [
                kaggle_cli,
                "datasets",
                "download",
                "-d",
                KAGGLE_DATASET,
                "-p",
                str(GSMARENA_SOURCE_DIR),
                "--unzip",
            ],
            check=False,
        )
        csvs = sorted(GSMARENA_SOURCE_DIR.glob("*.csv"))

    if not csvs:
        return None

    chosen = csvs[0]
    dst = GSMARENA_DIR / "gsmarena.csv"
    shutil.copy2(chosen, dst)
    print(f"GSMArena CSV copied: {chosen} -> {dst}")
    return dst


def _print_gsmarena_manual_instructions() -> None:
    print("\nGSMArena automatic download was skipped or failed.")
    print("Manual fallback:")
    print("1) Download dataset: https://www.kaggle.com/datasets/msainani/gsmarena-mobile-devices")
    print(f"2) Place a CSV file in: {GSMARENA_DIR}")
    print("3) Optionally rename it to: gsmarena.csv")


def main() -> int:
    parser = argparse.ArgumentParser(description="Acquire demo datasets for teardown app")
    parser.add_argument(
        "--myfixit-limit-files",
        type=int,
        default=4,
        help="Maximum MyFixit source files to copy/normalize into data/myfixit (default: 4)",
    )
    parser.add_argument(
        "--skip-myfixit",
        action="store_true",
        help="Skip MyFixit acquisition",
    )
    parser.add_argument(
        "--skip-gsmarena",
        action="store_true",
        help="Skip GSMArena acquisition",
    )
    parser.add_argument(
        "--search-arg",
        action="append",
        default=[],
        help=(
            "Optional argument forwarded to MyFixit search.py. "
            "Use multiple times for multiple args. "
            "Use {output} placeholder to target data/myfixit/subsets/subset.jsonl"
        ),
    )

    args = parser.parse_args()
    _ensure_dirs()

    if not args.skip_myfixit:
        _clone_or_pull_myfixit()
        _copy_myfixit_jsonl(limit_files=args.myfixit_limit_files)
        _run_optional_myfixit_search(args.search_arg)

    if not args.skip_gsmarena:
        out = _download_gsmarena_kaggle()
        if out is None:
            _print_gsmarena_manual_instructions()

    print("\nData acquisition step completed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
