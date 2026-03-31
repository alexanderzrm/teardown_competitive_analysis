"""Schema mapping layer that produces normalized analytics tables."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
from typing import Any

import pandas as pd


def _safe_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    return []


def build_toolbox_table(myfixit_guides_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for _, guide in myfixit_guides_df.iterrows():
        for tool in _safe_list(guide.get("toolbox_tools", [])):
            rows.append(
                {
                    "guide_id": guide.get("guide_id", ""),
                    "device_id": guide.get("device_id", ""),
                    "tool_name": tool,
                }
            )
    if not rows:
        return pd.DataFrame(columns=["guide_id", "device_id", "tool_name"])
    return pd.DataFrame(rows)


def build_derived_metrics_table(
    procedure_steps_table: pd.DataFrame,
    toolbox_table: pd.DataFrame,
) -> pd.DataFrame:
    if procedure_steps_table.empty:
        return pd.DataFrame(
            columns=[
                "device_id",
                "guides_count",
                "steps_count",
                "avg_tools_per_step",
                "avg_parts_per_step",
                "avg_verbs_per_step",
                "steps_with_images_ratio",
                "unique_tools_step_level",
                "unique_tools_toolbox_level",
                "complexity_proxy",
            ]
        )

    grouped = (
        procedure_steps_table.groupby("device_id", as_index=False)
        .agg(
            guides_count=("guide_id", "nunique"),
            steps_count=("step_order", "count"),
            avg_tools_per_step=("num_tools_step", "mean"),
            avg_parts_per_step=("num_parts_step", "mean"),
            avg_verbs_per_step=("verbs_count", "mean"),
            steps_with_images_ratio=("has_images", "mean"),
        )
        .fillna(0.0)
    )

    step_tool_uniques: list[dict[str, Any]] = []
    for device_id, part in procedure_steps_table.groupby("device_id"):
        all_tools: Counter[str] = Counter()
        for tools in part["tools_extracted"]:
            all_tools.update(_safe_list(tools))
        step_tool_uniques.append(
            {
                "device_id": device_id,
                "unique_tools_step_level": len(all_tools),
            }
        )

    toolbox_uniques = (
        toolbox_table.groupby("device_id", as_index=False)["tool_name"]
        .nunique()
        .rename(columns={"tool_name": "unique_tools_toolbox_level"})
    )

    derived = grouped.merge(pd.DataFrame(step_tool_uniques), on="device_id", how="left")
    derived = derived.merge(toolbox_uniques, on="device_id", how="left")
    derived = derived.fillna({"unique_tools_step_level": 0, "unique_tools_toolbox_level": 0})

    max_steps = max(float(derived["steps_count"].max()), 1.0)

    # Lightweight complexity proxy from normalized step-level behavior.
    derived["complexity_proxy"] = (
        0.40 * (derived["steps_count"] / max_steps * 100)
        + 0.30 * (derived["avg_tools_per_step"] / 4.0 * 100).clip(upper=100)
        + 0.20 * (derived["avg_parts_per_step"] / 5.0 * 100).clip(upper=100)
        + 0.10 * (derived["avg_verbs_per_step"] / 4.0 * 100).clip(upper=100)
    ).round(2)

    return derived


def build_normalized_tables(
    device_table: pd.DataFrame,
    procedure_steps_table: pd.DataFrame,
    myfixit_guides_df: pd.DataFrame,
) -> dict[str, pd.DataFrame]:
    """Build all normalized outputs required by Phase 2."""
    toolbox_table = build_toolbox_table(myfixit_guides_df)
    derived_metrics_table = build_derived_metrics_table(procedure_steps_table, toolbox_table)

    return {
        "device_table": device_table,
        "procedure_steps_table": procedure_steps_table,
        "toolbox_table": toolbox_table,
        "derived_metrics_table": derived_metrics_table,
    }


def write_normalized_tables_csv(tables: dict[str, pd.DataFrame], output_dir: Path) -> dict[str, Path]:
    """Write normalized tables to CSV files and return paths."""
    output_dir.mkdir(parents=True, exist_ok=True)

    filenames = {
        "device_table": "device_table.csv",
        "procedure_steps_table": "procedure_steps_table.csv",
        "toolbox_table": "toolbox_table.csv",
        "derived_metrics_table": "derived_metrics_table.csv",
    }

    paths: dict[str, Path] = {}
    for key, filename in filenames.items():
        path = output_dir / filename
        tables[key].to_csv(path, index=False)
        paths[key] = path

    return paths
