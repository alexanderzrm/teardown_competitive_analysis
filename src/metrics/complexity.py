"""Teardown Complexity Index (TCI) and supporting analytics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.config import (
    TCI_EVIDENCE_WEIGHTS,
    TCI_NORMALIZATION_SCALES,
    TCI_PROCEDURE_WEIGHTS,
    TCI_SUBSCORE_WEIGHTS,
    TCI_TOOLING_WEIGHTS,
)


def _safe_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    return []


def _norm_0_100(series: pd.Series, scale: float) -> pd.Series:
    scale = max(float(scale), 1.0)
    return (series.astype(float) / scale * 100.0).clip(lower=0.0, upper=100.0)


def _score_from_weights(input_scores: dict[str, pd.Series], weights: dict[str, float]) -> pd.Series:
    total_weight = sum(weights.values())
    if total_weight <= 0:
        raise ValueError("Weights must sum to a positive value")

    out = None
    for key, weight in weights.items():
        contrib = input_scores[key] * float(weight)
        out = contrib if out is None else (out + contrib)
    return out / total_weight


def _manual_features(df_steps: pd.DataFrame) -> pd.DataFrame:
    if df_steps.empty:
        return pd.DataFrame(
            columns=[
                "guide_id",
                "device_id",
                "title",
                "category",
                "steps_count",
                "tools_count_total",
                "tools_count_unique",
                "tools_diversity",
                "verbs_count",
                "parts_count",
                "image_steps_ratio",
            ]
        )

    rows: list[dict[str, Any]] = []
    for guide_id, part in df_steps.groupby("guide_id"):
        tools_all: list[str] = []
        for tools in part.get("tools_extracted", []):
            tools_all.extend(_safe_list(tools))

        total_tools = int(part.get("num_tools_step", pd.Series(dtype=float)).sum())
        unique_tools = len(set(tools_all))
        steps_count = int(part["step_order"].count())

        rows.append(
            {
                "guide_id": guide_id,
                "device_id": str(part["device_id"].iloc[0]),
                "title": str(part.get("title", pd.Series([""])).iloc[0]),
                "category": str(part.get("category", pd.Series([""])).iloc[0]),
                "steps_count": steps_count,
                "tools_count_total": total_tools,
                "tools_count_unique": unique_tools,
                "tools_diversity": (unique_tools / total_tools) if total_tools > 0 else 0.0,
                "verbs_count": int(part.get("verbs_count", pd.Series(dtype=float)).sum()),
                "parts_count": int(part.get("num_parts_step", pd.Series(dtype=float)).sum()),
                "image_steps_ratio": float(part.get("has_images", pd.Series(dtype=float)).mean() or 0.0),
            }
        )

    return pd.DataFrame(rows)


def compute_tci_steps(
    df_steps: pd.DataFrame,
    *,
    subscore_weights: dict[str, float] | None = None,
    procedure_weights: dict[str, float] | None = None,
    tooling_weights: dict[str, float] | None = None,
    evidence_weights: dict[str, float] | None = None,
    scales: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Compute TCI per manual/guide with interpretable sub-scores.

    Returns one row per guide/manual with:
    - TCI_per_manual (0-100)
    - procedure_complexity
    - tooling_complexity
    - evidence_richness
    plus raw feature columns.
    """
    subscore_weights = subscore_weights or TCI_SUBSCORE_WEIGHTS
    procedure_weights = procedure_weights or TCI_PROCEDURE_WEIGHTS
    tooling_weights = tooling_weights or TCI_TOOLING_WEIGHTS
    evidence_weights = evidence_weights or TCI_EVIDENCE_WEIGHTS
    scales = scales or TCI_NORMALIZATION_SCALES

    manual = _manual_features(df_steps)
    if manual.empty:
        return manual.assign(
            procedure_complexity=pd.Series(dtype=float),
            tooling_complexity=pd.Series(dtype=float),
            evidence_richness=pd.Series(dtype=float),
            TCI_per_manual=pd.Series(dtype=float),
        )

    procedure_inputs = {
        "steps_count": _norm_0_100(manual["steps_count"], scales["steps_count"]),
        "verbs_count": _norm_0_100(manual["verbs_count"], scales["verbs_count"]),
        "parts_count": _norm_0_100(manual["parts_count"], scales["parts_count"]),
    }
    manual["procedure_complexity"] = _score_from_weights(procedure_inputs, procedure_weights)

    tooling_inputs = {
        "tools_count_unique": _norm_0_100(manual["tools_count_unique"], scales["tools_count_unique"]),
        "tools_count_total": _norm_0_100(manual["tools_count_total"], scales["tools_count_total"]),
        "tools_diversity": (manual["tools_diversity"] * 100.0).clip(lower=0.0, upper=100.0),
    }
    manual["tooling_complexity"] = _score_from_weights(tooling_inputs, tooling_weights)

    evidence_inputs = {
        "image_steps_ratio": (manual["image_steps_ratio"] * 100.0).clip(lower=0.0, upper=100.0),
    }
    manual["evidence_richness"] = _score_from_weights(evidence_inputs, evidence_weights)

    manual["TCI_per_manual"] = _score_from_weights(
        {
            "procedure_complexity": manual["procedure_complexity"],
            "tooling_complexity": manual["tooling_complexity"],
            "evidence_richness": manual["evidence_richness"],
        },
        subscore_weights,
    ).round(2)

    manual["TCI_per_manual"] = manual["TCI_per_manual"].clip(lower=0.0, upper=100.0)
    return manual


def aggregate_tci(
    df_steps: pd.DataFrame,
    df_tools: pd.DataFrame,
    df_devices: pd.DataFrame | None = None,
) -> dict[str, pd.DataFrame]:
    """Aggregate TCI by available business dimensions.

    Returns dict with keys:
    - manual
    - by_device
    - by_category
    - by_brand (if brand available)
    - by_release_year (if year available)
    """
    manual = compute_tci_steps(df_steps)
    if manual.empty:
        empty = pd.DataFrame()
        return {
            "manual": manual,
            "by_device": empty,
            "by_category": empty,
            "by_brand": empty,
            "by_release_year": empty,
        }

    merged = manual.copy()
    if df_devices is not None and not df_devices.empty:
        keep_cols = [c for c in ["device_id", "brand", "release_year", "category"] if c in df_devices.columns]
        merged = merged.merge(df_devices[keep_cols].drop_duplicates(), on="device_id", how="left", suffixes=("", "_dev"))
        if "category_dev" in merged.columns:
            merged["category"] = np.where(
                merged["category"].astype(str).str.len() > 0,
                merged["category"],
                merged["category_dev"],
            )
            merged = merged.drop(columns=["category_dev"])

    by_device = (
        merged.groupby("device_id", as_index=False)
        .agg(
            guides_count=("guide_id", "nunique"),
            TCI_mean=("TCI_per_manual", "mean"),
            TCI_min=("TCI_per_manual", "min"),
            TCI_max=("TCI_per_manual", "max"),
        )
        .round(2)
    )

    by_category = pd.DataFrame()
    if "category" in merged.columns:
        by_category = (
            merged.groupby("category", as_index=False)
            .agg(
                guides_count=("guide_id", "nunique"),
                TCI_mean=("TCI_per_manual", "mean"),
                TCI_std=("TCI_per_manual", "std"),
            )
            .fillna({"TCI_std": 0.0})
            .round(2)
            .sort_values("TCI_mean", ascending=False)
        )

    by_brand = pd.DataFrame()
    if "brand" in merged.columns:
        by_brand = (
            merged.groupby("brand", as_index=False)
            .agg(guides_count=("guide_id", "nunique"), TCI_mean=("TCI_per_manual", "mean"))
            .round(2)
            .sort_values("TCI_mean", ascending=False)
        )

    by_release_year = pd.DataFrame()
    if "release_year" in merged.columns:
        by_release_year = (
            merged.dropna(subset=["release_year"])
            .groupby("release_year", as_index=False)
            .agg(guides_count=("guide_id", "nunique"), TCI_mean=("TCI_per_manual", "mean"))
            .round(2)
            .sort_values("release_year")
        )

    # Touch df_tools so function signature remains meaningful and future-proof.
    if df_tools is not None and not df_tools.empty and "guide_id" in df_tools.columns:
        tool_counts = df_tools.groupby("guide_id", as_index=False).size().rename(columns={"size": "toolbox_tools_count"})
        merged = merged.merge(tool_counts, on="guide_id", how="left")

    return {
        "manual": merged,
        "by_device": by_device,
        "by_category": by_category,
        "by_brand": by_brand,
        "by_release_year": by_release_year,
    }


def compute_top_deltas(agg: dict[str, pd.DataFrame], top_n: int = 5) -> pd.DataFrame:
    """Compute largest TCI gaps across category/brand/year aggregates."""
    candidates: list[dict[str, Any]] = []

    def _pairwise_deltas(df: pd.DataFrame, label_col: str, metric_col: str, dimension: str) -> None:
        if df is None or df.empty or len(df) < 2:
            return
        rows = df[[label_col, metric_col]].dropna().to_dict("records")
        for i in range(len(rows)):
            for j in range(i + 1, len(rows)):
                a = rows[i]
                b = rows[j]
                delta = abs(float(a[metric_col]) - float(b[metric_col]))
                candidates.append(
                    {
                        "dimension": dimension,
                        "left": str(a[label_col]),
                        "right": str(b[label_col]),
                        "delta_tci": round(delta, 2),
                    }
                )

    _pairwise_deltas(agg.get("by_category", pd.DataFrame()), "category", "TCI_mean", "category")
    _pairwise_deltas(agg.get("by_brand", pd.DataFrame()), "brand", "TCI_mean", "brand")
    _pairwise_deltas(agg.get("by_release_year", pd.DataFrame()), "release_year", "TCI_mean", "release_year")

    if not candidates:
        return pd.DataFrame(columns=["dimension", "left", "right", "delta_tci"])

    return pd.DataFrame(candidates).sort_values("delta_tci", ascending=False).head(top_n).reset_index(drop=True)


def run_tci_invariant_checks() -> None:
    """Simple assertion-based invariants for deterministic metric behavior."""
    base = pd.DataFrame(
        [
            {
                "guide_id": "g1",
                "device_id": "d1",
                "title": "A",
                "category": "Phone",
                "step_order": 1,
                "text_raw": "x",
                "images": [],
                "tools_annotated": ["tool_a"],
                "tools_extracted": ["tool_a"],
                "word_level_parts_clean": ["part_a"],
                "removal_verbs": ["remove"],
                "num_tools_step": 1,
                "num_parts_step": 1,
                "has_images": False,
                "verbs_count": 1,
            }
        ]
    )

    more_steps = pd.concat(
        [
            base,
            pd.DataFrame(
                [
                    {
                        **base.iloc[0].to_dict(),
                        "step_order": 2,
                        "tools_extracted": ["tool_b", "tool_c"],
                        "word_level_parts_clean": ["part_b", "part_c"],
                        "removal_verbs": ["unscrew", "disconnect"],
                        "num_tools_step": 2,
                        "num_parts_step": 2,
                        "verbs_count": 2,
                    }
                ]
            ),
        ],
        ignore_index=True,
    )

    tci_base = compute_tci_steps(base).iloc[0]["TCI_per_manual"]
    tci_more_steps = compute_tci_steps(more_steps).iloc[0]["TCI_per_manual"]

    assert 0 <= tci_base <= 100, "TCI must be within [0, 100]"
    assert 0 <= tci_more_steps <= 100, "TCI must be within [0, 100]"
    assert tci_more_steps >= tci_base, "TCI should be monotonic non-decreasing with steps_count"
