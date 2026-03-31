"""Central project configuration and logging setup."""

from __future__ import annotations

import logging
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
DATA_DIR = ROOT_DIR / "data"
MYFIXIT_DATA_DIR = DATA_DIR / "myfixit"
GSMARENA_DATA_DIR = DATA_DIR / "gsmarena"
DATA_SOURCES_DIR = DATA_DIR / "_sources"
MYFIXIT_SOURCE_REPO_DIR = DATA_SOURCES_DIR / "myfixit_repo"
GSMARENA_SOURCE_DIR = DATA_SOURCES_DIR / "gsmarena_kaggle"
SAMPLE_DATA_DIR = ROOT_DIR / "sample_data"
ASSETS_DIR = ROOT_DIR / "assets"
EXPORTS_DIR = ROOT_DIR / "exports"
NORMALIZED_OUTPUT_DIR = EXPORTS_DIR / "normalized"
SCHEMAS_DIR = ROOT_DIR / "schemas"

GSM_ARENA_SAMPLE = SAMPLE_DATA_DIR / "gsmarena_tiny.csv"
MYFIXIT_SAMPLE = SAMPLE_DATA_DIR / "myfixit_tiny.jsonl"

MYFIXIT_FILE_PATTERN = "*.jsonl"
MYFIXIT_FILE_PATTERNS = ("*.jsonl", "*.json")
MYFIXIT_PREFERRED_FILES = ("Phone.jsonl", "Phone.json")
GSMARENA_EXPECTED_CSV = GSMARENA_DATA_DIR / "gsmarena.csv"

APP_TITLE = "Competitive Analysis Engineer Demo"
APP_PORT = 8050
DEBUG = True

# Teardown Complexity Index (TCI) default configuration.
TCI_SUBSCORE_WEIGHTS = {
    "procedure_complexity": 0.50,
    "tooling_complexity": 0.35,
    "evidence_richness": 0.15,
}

TCI_PROCEDURE_WEIGHTS = {
    "steps_count": 0.45,
    "verbs_count": 0.25,
    "parts_count": 0.30,
}

TCI_TOOLING_WEIGHTS = {
    "tools_count_unique": 0.50,
    "tools_count_total": 0.30,
    "tools_diversity": 0.20,
}

TCI_EVIDENCE_WEIGHTS = {
    "image_steps_ratio": 1.0,
}

TCI_NORMALIZATION_SCALES = {
    "steps_count": 20.0,
    "verbs_count": 30.0,
    "parts_count": 30.0,
    "tools_count_unique": 12.0,
    "tools_count_total": 30.0,
}


def setup_logging(level: int = logging.INFO) -> None:
    """Configure basic application logging once at startup."""
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
