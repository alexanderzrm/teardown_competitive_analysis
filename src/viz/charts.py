"""Reusable Plotly chart builders – Phase 4."""

from __future__ import annotations

import ast
from collections import Counter
from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

_TEMPLATE = "plotly_white"


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _to_list(value: Any) -> list[str]:
    """Coerce a cell value (list or JSON-serialised list string) to list[str]."""
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value.startswith("["):
        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, list):
                return [str(v) for v in parsed]
        except (ValueError, SyntaxError):
            pass
    return []


def _empty_fig(title: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        template=_TEMPLATE,
        title=title,
        annotations=[
            {
                "text": "No data available",
                "x": 0.5,
                "y": 0.5,
                "xref": "paper",
                "yref": "paper",
                "showarrow": False,
                "font": {"color": "#aaa", "size": 14},
            }
        ],
    )
    return fig


# ---------------------------------------------------------------------------
# Phase 4 chart factories
# ---------------------------------------------------------------------------

def tci_distribution(manual_df: pd.DataFrame) -> go.Figure:
    """Histogram of TCI_per_manual scores across all guides."""
    if manual_df.empty or "TCI_per_manual" not in manual_df.columns:
        return _empty_fig("TCI Score Distribution")
    color_col = "category" if "category" in manual_df.columns else None
    fig = px.histogram(
        manual_df,
        x="TCI_per_manual",
        nbins=20,
        color=color_col,
        title="TCI Score Distribution",
        labels={"TCI_per_manual": "TCI Score (0–100)", "count": "Manuals"},
        template=_TEMPLATE,
    )
    fig.update_layout(bargap=0.05, legend_title_text="Category")
    return fig


def price_vs_spec_scatter(devices_df: pd.DataFrame, manual_tci_df: pd.DataFrame) -> go.Figure:
    """Price vs ram_gb (preferred) or storage_gb, bubble sized by average TCI."""
    if devices_df.empty:
        return _empty_fig("Price vs Spec")
    df = devices_df.copy()
    if (
        not manual_tci_df.empty
        and "device_id" in manual_tci_df.columns
        and "TCI_per_manual" in manual_tci_df.columns
    ):
        tci_mean = (
            manual_tci_df.groupby("device_id")["TCI_per_manual"]
            .mean()
            .reset_index()
            .rename(columns={"TCI_per_manual": "_tci"})
        )
        df = df.merge(tci_mean, on="device_id", how="left")
        df["_tci"] = df["_tci"].fillna(df["_tci"].mean())
        if df["_tci"].isna().all():
            df = df.drop(columns=["_tci"])

    y_col = next((c for c in ["ram_gb", "storage_gb"] if c in df.columns), None)
    if y_col is None or "price_usd" not in df.columns:
        return _empty_fig("Price vs Spec (columns unavailable)")

    label_col = "model" if "model" in df.columns else "device_id"
    size_col = "_tci" if "_tci" in df.columns and df["_tci"].notna().any() else None
    hover_extras = {
        c: True
        for c in ["brand", "release_year", "price_usd", y_col, "price_bucket"]
        if c in df.columns
    }
    if size_col:
        hover_extras[size_col] = ":.1f"

    fig = px.scatter(
        df,
        x="price_usd",
        y=y_col,
        color="brand" if "brand" in df.columns else None,
        size=size_col,
        size_max=40,
        hover_name=label_col,
        hover_data=hover_extras,
        title=f"Price vs {y_col.replace('_', ' ').title()} (bubble = avg TCI)",
        labels={
            "price_usd": "Price (USD)",
            y_col: y_col.replace("_", " ").title(),
            "_tci": "Avg TCI",
        },
        template=_TEMPLATE,
    )
    return fig


def top_deltas_bar(top_deltas_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart of top TCI competitive gaps."""
    if top_deltas_df is None or top_deltas_df.empty:
        return _empty_fig("Top TCI Competitive Gaps")
    df = top_deltas_df.copy()
    df["label"] = (
        df["dimension"] + ": " + df["left"].astype(str) + " vs " + df["right"].astype(str)
    )
    fig = px.bar(
        df,
        x="delta_tci",
        y="label",
        orientation="h",
        color="dimension",
        title="Top TCI Competitive Gaps",
        labels={"delta_tci": "TCI Gap", "label": ""},
        text="delta_tci",
        template=_TEMPLATE,
    )
    fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
    fig.update_layout(
        yaxis={"categoryorder": "total ascending"},
        showlegend=False,
        margin={"r": 80},
    )
    return fig


def steps_histogram(steps_df: pd.DataFrame) -> go.Figure:
    """Steps-per-manual distribution histogram."""
    if steps_df.empty or "guide_id" not in steps_df.columns:
        return _empty_fig("Steps per Manual")
    per_manual = (
        steps_df.groupby("guide_id")["step_order"]
        .count()
        .reset_index()
        .rename(columns={"step_order": "steps_count"})
    )
    fig = px.histogram(
        per_manual,
        x="steps_count",
        nbins=15,
        title="Steps per Manual",
        labels={"steps_count": "Number of Steps", "count": "Manuals"},
        template=_TEMPLATE,
    )
    fig.update_layout(bargap=0.05)
    return fig


def tools_histogram(steps_df: pd.DataFrame) -> go.Figure:
    """Tools-per-step distribution histogram."""
    if steps_df.empty or "num_tools_step" not in steps_df.columns:
        return _empty_fig("Tools per Step")
    fig = px.histogram(
        steps_df,
        x="num_tools_step",
        nbins=10,
        title="Tools per Step",
        labels={"num_tools_step": "Tools per Step", "count": "Steps"},
        template=_TEMPLATE,
    )
    fig.update_layout(bargap=0.05)
    return fig


def top_tools_bar(steps_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """Most frequently mentioned teardown tools."""
    counter: Counter[str] = Counter()
    col = "tools_extracted" if "tools_extracted" in steps_df.columns else "tools"
    for val in steps_df.get(col, pd.Series(dtype=object)):
        counter.update(_to_list(val))
    top = counter.most_common(top_n)
    if not top:
        return _empty_fig("Top Teardown Tools")
    data = pd.DataFrame(top, columns=["tool", "count"])
    fig = px.bar(
        data,
        x="count",
        y="tool",
        orientation="h",
        title="Top Teardown Tools",
        labels={"count": "Frequency", "tool": "Tool"},
        template=_TEMPLATE,
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig


def top_verbs_bar(steps_df: pd.DataFrame, top_n: int = 10) -> go.Figure:
    """Most frequently used removal / action verbs."""
    counter: Counter[str] = Counter()
    for val in steps_df.get("removal_verbs", pd.Series(dtype=object)):
        counter.update(_to_list(val))
    top = counter.most_common(top_n)
    if not top:
        return _empty_fig("Top Teardown Verbs")
    data = pd.DataFrame(top, columns=["verb", "count"])
    fig = px.bar(
        data,
        x="count",
        y="verb",
        orientation="h",
        title="Top Teardown Verbs",
        labels={"count": "Frequency", "verb": "Verb"},
        template=_TEMPLATE,
    )
    fig.update_layout(yaxis={"categoryorder": "total ascending"})
    return fig


def tci_bar_ranked(manual_df: pd.DataFrame, top_n: int = 25) -> go.Figure:
    """Horizontal bar chart of top-N manuals ranked by TCI score."""
    if manual_df.empty or "TCI_per_manual" not in manual_df.columns:
        return _empty_fig("Manuals Ranked by TCI")
    total = len(manual_df)
    df = (
        manual_df.copy()
        .sort_values("TCI_per_manual", ascending=False)
        .head(top_n)
        .sort_values("TCI_per_manual", ascending=True)
    )
    label_col = "title" if "title" in df.columns else "guide_id"
    color_col = "category" if "category" in df.columns else None
    shown = len(df)
    subtitle = f"Showing top {shown} of {total}" if total > shown else f"{total} manuals"
    fig = px.bar(
        df,
        x="TCI_per_manual",
        y=label_col,
        orientation="h",
        color=color_col,
        title=f"Manuals Ranked by TCI Score<br><sup>{subtitle}</sup>",
        labels={"TCI_per_manual": "TCI (0–100)", label_col: ""},
        text="TCI_per_manual",
        template=_TEMPLATE,
    )
    fig.update_traces(texttemplate="%{text:.1f}", textposition="outside")
    fig.update_layout(
        height=max(320, shown * 30 + 80),
        margin={"r": 60, "t": 60},
        legend_title_text="Category",
        showlegend=True,
    )
    return fig


def price_vs_storage_scatter(devices_df: pd.DataFrame) -> go.Figure:
    """Price vs storage capacity scatter."""
    if (
        devices_df.empty
        or "storage_gb" not in devices_df.columns
        or "price_usd" not in devices_df.columns
    ):
        return _empty_fig("Price vs Storage")
    label_col = "model" if "model" in devices_df.columns else "device_id"
    fig = px.scatter(
        devices_df,
        x="price_usd",
        y="storage_gb",
        color="brand" if "brand" in devices_df.columns else None,
        hover_name=label_col,
        title="Price vs Storage (GB)",
        labels={"price_usd": "Price (USD)", "storage_gb": "Storage (GB)"},
        template=_TEMPLATE,
    )
    return fig


# ---------------------------------------------------------------------------
# Legacy wrappers – backward-compatible with old app.py references
# ---------------------------------------------------------------------------

def market_scatter(devices_df: pd.DataFrame, complexity_df: pd.DataFrame) -> go.Figure:
    return price_vs_spec_scatter(devices_df, complexity_df)


def complexity_bar(devices_df: pd.DataFrame, complexity_df: pd.DataFrame) -> go.Figure:
    if devices_df.empty:
        return _empty_fig("Complexity by Device")
    merged = devices_df.merge(
        complexity_df[["device_id", "complexity_index"]], on="device_id", how="left"
    )
    merged["label"] = merged["brand"].fillna("") + " " + merged["model"].fillna("")
    fig = px.bar(
        merged.sort_values("complexity_index", ascending=False),
        x="label",
        y="complexity_index",
        color="category" if "category" in merged.columns else None,
        title="Complexity by Device",
        labels={"label": "Device", "complexity_index": "Complexity Index"},
        template=_TEMPLATE,
    )
    fig.update_layout(xaxis_tickangle=-30)
    return fig
