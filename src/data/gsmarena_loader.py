"""Load and normalize GSMArena CSV data for device analytics."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import pandas as pd

LOGGER = logging.getLogger(__name__)


def discover_gsmarena_csv(gsmarena_dir: Path, fallback_csv: Path) -> Path:
    """Pick first CSV in /data/gsmarena, otherwise fallback sample CSV."""
    files = sorted(gsmarena_dir.glob("*.csv")) if gsmarena_dir.exists() else []
    if files:
        LOGGER.info("Using GSMArena CSV from data dir: %s", files[0])
        return files[0]

    LOGGER.warning("No GSMArena CSV in %s, using fallback %s", gsmarena_dir, fallback_csv)
    return fallback_csv


def load_gsmarena_data(gsmarena_dir: Path, fallback_csv: Path) -> pd.DataFrame:
    """Load raw GSMArena data with real-data fallback behavior."""
    csv_path = discover_gsmarena_csv(gsmarena_dir, fallback_csv)
    if not csv_path.exists():
        raise FileNotFoundError(f"GSMArena CSV not found: {csv_path}")

    df = pd.read_csv(csv_path, low_memory=False)
    if df.empty:
        raise ValueError(f"GSMArena CSV is empty: {csv_path}")

    LOGGER.info("Loaded GSMArena rows: %s", len(df))
    return df


def _coalesce(row: pd.Series, keys: list[str], default: Any = None) -> Any:
    for key in keys:
        if key in row and pd.notna(row[key]):
            return row[key]
    return default


def _to_numeric_price(value: Any) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value)
    matches = re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))
    if not matches:
        return None
    try:
        return float(matches[0])
    except ValueError:
        return None


def _extract_year(value: Any) -> int | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value)
    m = re.search(r"(19|20)\d{2}", text)
    if not m:
        return None
    try:
        return int(m.group(0))
    except ValueError:
        return None


def _extract_ram_storage_from_memory(value: Any) -> tuple[float | None, float | None]:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None, None

    text = str(value)
    storage_match = re.search(r"(\d+(?:\.\d+)?)\s*GB", text, flags=re.IGNORECASE)
    ram_match = re.search(r"(\d+(?:\.\d+)?)\s*GB\s*RAM", text, flags=re.IGNORECASE)

    storage_gb = float(storage_match.group(1)) if storage_match else None
    ram_gb = float(ram_match.group(1)) if ram_match else None
    return ram_gb, storage_gb


def _price_bucket(price_usd: float | None) -> str:
    if price_usd is None:
        return "unknown"
    if price_usd < 300:
        return "budget"
    if price_usd < 700:
        return "mid"
    if price_usd < 1000:
        return "premium"
    return "ultra"


def normalize_device_table(gsmarena_raw_df: pd.DataFrame) -> pd.DataFrame:
    """Map raw GSMArena fields into standardized device table columns."""
    rows: list[dict[str, Any]] = []

    for idx, row in gsmarena_raw_df.iterrows():
        brand = str(_coalesce(row, ["brand", "oem", "maker"], "Unknown")).strip()
        model = str(_coalesce(row, ["model", "name", "device_name"], f"model-{idx}")).strip()

        release_year = _coalesce(
            row,
            ["release_year", "year", "launch_year", "launch_announced", "launch_status"],
            None,
        )
        try:
            release_year = int(release_year) if release_year is not None else None
        except (ValueError, TypeError):
            release_year = _extract_year(release_year)

        price_raw = _coalesce(
            row,
            ["price_usd", "price", "price_proxy", "launch_price", "misc_price"],
            None,
        )
        price_usd = _to_numeric_price(price_raw)

        chipset = str(_coalesce(row, ["chipset", "soc", "processor"], "")).strip()
        ram_gb = _coalesce(row, ["ram_gb", "ram", "memory_ram"], None)
        storage_gb = _coalesce(row, ["storage_gb", "storage", "memory_storage"], None)
        memory_internal = _coalesce(row, ["memory_internal", "memory"], None)

        def _num_or_none(v: Any) -> float | None:
            try:
                return float(v)
            except (TypeError, ValueError):
                return None

        ram_gb = _num_or_none(ram_gb)
        storage_gb = _num_or_none(storage_gb)

        if ram_gb is None or storage_gb is None:
            mem_ram, mem_storage = _extract_ram_storage_from_memory(memory_internal)
            if ram_gb is None:
                ram_gb = mem_ram
            if storage_gb is None:
                storage_gb = mem_storage

        category = str(_coalesce(row, ["category", "device_type"], "Smartphone")).strip()
        device_id = str(
            _coalesce(
                row,
                ["device_id", "slug", "id"],
                f"{brand.lower().replace(' ', '-')}-{model.lower().replace(' ', '-')}",
            )
        ).strip()

        rows.append(
            {
                "device_id": device_id,
                "brand": brand,
                "model": model,
                "category": category,
                "release_year": release_year,
                "price_usd": price_usd,
                "price_bucket": _price_bucket(price_usd),
                "chipset": chipset,
                "ram_gb": ram_gb,
                "storage_gb": storage_gb,
            }
        )

    devices = pd.DataFrame(rows).drop_duplicates(subset=["device_id"]).reset_index(drop=True)
    return devices
