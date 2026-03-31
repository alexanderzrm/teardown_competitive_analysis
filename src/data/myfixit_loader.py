"""Load and normalize MyFixit JSONL guides for analytics."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

from src.config import MYFIXIT_FILE_PATTERNS, MYFIXIT_PREFERRED_FILES

LOGGER = logging.getLogger(__name__)


def _safe_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return []


def _slugify(value: Any) -> str:
    text = str(value or "").strip().lower()
    if not text:
        return ""
    return "-".join(text.replace("_", " ").split())


def _extract_toolbox_names(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        if isinstance(item, dict):
            name = item.get("Name") or item.get("name")
            if name:
                out.append(str(name).strip())
        elif isinstance(item, str) and item.strip():
            out.append(item.strip())
    return out


def _pick_first(raw: dict[str, Any], keys: list[str], default: Any = "") -> Any:
    for key in keys:
        if key in raw and raw[key] is not None:
            return raw[key]
    return default


def discover_myfixit_files(data_dir: Path, fallback_file: Path) -> list[Path]:
    """Return JSONL/JSON files from /data/myfixit or sample fallback file."""
    files: list[Path] = []
    if data_dir.exists():
        preferred = [data_dir / name for name in MYFIXIT_PREFERRED_FILES if (data_dir / name).exists()]
        if preferred:
            LOGGER.info("Using preferred MyFixit files from data dir: %s", len(preferred))
            return preferred

        for pattern in MYFIXIT_FILE_PATTERNS:
            files.extend(sorted(data_dir.glob(pattern)))

    # Keep deterministic order and avoid duplicates.
    files = sorted(set(files), key=lambda p: str(p))

    if files:
        LOGGER.info("Using MyFixit JSON/JSONL from data dir: %s files", len(files))
        return files

    LOGGER.warning("No MyFixit JSON/JSONL in %s, using fallback %s", data_dir, fallback_file)
    return [fallback_file]


def discover_myfixit_jsonl_files(data_dir: Path, fallback_file: Path) -> list[Path]:
    """Backward-compatible wrapper for legacy callers."""
    return discover_myfixit_files(data_dir, fallback_file)


def _extract_steps(raw_steps: Any) -> list[dict[str, Any]]:
    steps = raw_steps if isinstance(raw_steps, list) else []
    extracted: list[dict[str, Any]] = []
    for idx, step in enumerate(steps):
        if not isinstance(step, dict):
            continue

        images = _pick_first(step, ["images", "Images", "image_urls", "media"], [])
        images_list = _safe_list(images)

        tools_annotated = _safe_list(_pick_first(step, ["tools_annotated", "Tools_annotated", "tools"], []))
        tools_extracted = _safe_list(
            _pick_first(step, ["tools_extracted", "Tools_extracted", "tools_detected", "tools"], [])
        )
        parts_clean = _safe_list(
            _pick_first(
                step,
                ["word_level_parts_clean", "Word_level_parts_clean", "parts_clean", "parts"],
                [],
            )
        )
        removal_verbs = _safe_list(_pick_first(step, ["removal_verbs", "Removal_verbs", "verbs"], []))

        extracted.append(
            {
                "order": int(_pick_first(step, ["order", "Order", "step_num", "number"], idx + 1)),
                "text_raw": str(_pick_first(step, ["text_raw", "Text_raw", "text", "body"], "")),
                "images": images_list,
                "tools_annotated": tools_annotated,
                "tools_extracted": tools_extracted,
                "word_level_parts_clean": parts_clean,
                "removal_verbs": removal_verbs,
            }
        )
    return extracted


def _normalize_guide(raw: dict[str, Any]) -> dict[str, Any]:
    category = _pick_first(raw, ["category", "Category", "primary_category"], "")
    ancestors = _pick_first(raw, ["ancestors", "Ancestors", "category_ancestors"], [])

    toolbox_raw = _pick_first(raw, ["toolbox_tools", "Toolbox", "tools", "required_tools", "toolbox"], [])
    toolbox_tools = _extract_toolbox_names(toolbox_raw)

    steps = _extract_steps(_pick_first(raw, ["steps", "Steps", "guide_steps"], []))

    guide_id = str(_pick_first(raw, ["guide_id", "Guidid", "id", "guideid"], "")).strip()
    title = str(_pick_first(raw, ["title", "Title", "name"], "")).strip()
    category_text = str(category).strip()

    raw_device_id = _pick_first(raw, ["device_id", "slug", "device_slug"], "")
    device_id = str(raw_device_id).strip()
    if not device_id:
        # MyFixit-Dataset often has category but no explicit device_id.
        device_id = _slugify(category_text) or _slugify(title) or f"guide-{guide_id}"

    return {
        "guide_id": guide_id,
        "device_id": device_id,
        "title": title,
        "category": category_text,
        "ancestors": _safe_list(ancestors),
        "guide_url": str(_pick_first(raw, ["guide_url", "Url", "url", "web_url"], "")),
        "toolbox_tools": toolbox_tools,
        "steps": steps,
    }


def load_myfixit_guides(myfixit_dir: Path, fallback_jsonl: Path) -> pd.DataFrame:
    """Load one or many MyFixit JSONL files with fallback support."""
    files = discover_myfixit_files(myfixit_dir, fallback_jsonl)

    guides: list[dict[str, Any]] = []
    for file_path in files:
        if not file_path.exists():
            LOGGER.warning("Skipping missing MyFixit file: %s", file_path)
            continue

        parsed_any = False
        line_parse_failed = False
        with file_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    raw = json.loads(line)
                except json.JSONDecodeError:
                    line_parse_failed = True
                    break
                guides.append(_normalize_guide(raw))
                parsed_any = True

        # Fallback parser for JSON arrays/objects that are not line-delimited.
        if line_parse_failed and not parsed_any:
            with file_path.open("r", encoding="utf-8") as f:
                payload = json.load(f)
            if isinstance(payload, list):
                for raw in payload:
                    if isinstance(raw, dict):
                        guides.append(_normalize_guide(raw))
            elif isinstance(payload, dict):
                guides.append(_normalize_guide(payload))

    df = pd.DataFrame(guides)
    if df.empty:
        raise ValueError("No MyFixit guides found in data or fallback files")

    LOGGER.info("Loaded MyFixit guides: %s", len(df))
    return df


def to_teardown_procedure_table(myfixit_guides_df: pd.DataFrame) -> pd.DataFrame:
    """Create one-row-per-step teardown_procedure table with derived columns."""
    rows: list[dict[str, Any]] = []

    for _, guide in myfixit_guides_df.iterrows():
        for step in guide.get("steps", []):
            tools = _safe_list(step.get("tools_extracted", []))
            parts = _safe_list(step.get("word_level_parts_clean", []))
            verbs = _safe_list(step.get("removal_verbs", []))
            images = _safe_list(step.get("images", []))

            rows.append(
                {
                    "guide_id": guide.get("guide_id", ""),
                    "device_id": guide.get("device_id", ""),
                    "title": guide.get("title", ""),
                    "category": guide.get("category", ""),
                    "ancestors": guide.get("ancestors", []),
                    "guide_url": guide.get("guide_url", ""),
                    "step_order": int(step.get("order", 0)),
                    "text_raw": step.get("text_raw", ""),
                    "images": images,
                    "tools_annotated": _safe_list(step.get("tools_annotated", [])),
                    "tools_extracted": tools,
                    "word_level_parts_clean": parts,
                    "removal_verbs": verbs,
                    "num_tools_step": len(tools),
                    "num_parts_step": len(parts),
                    "has_images": len(images) > 0,
                    "verbs_count": len(verbs),
                }
            )

    table = pd.DataFrame(rows)
    if table.empty:
        return pd.DataFrame(
            columns=[
                "guide_id",
                "device_id",
                "title",
                "category",
                "ancestors",
                "guide_url",
                "step_order",
                "text_raw",
                "images",
                "tools_annotated",
                "tools_extracted",
                "word_level_parts_clean",
                "removal_verbs",
                "num_tools_step",
                "num_parts_step",
                "has_images",
                "verbs_count",
            ]
        )

    table = table.sort_values(["guide_id", "step_order"]).reset_index(drop=True)
    return table
