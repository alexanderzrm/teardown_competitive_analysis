"""Dash callbacks – Phase 4 (3-tab PLM UI)."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

import dash_bootstrap_components as dbc
import pandas as pd
from dash import Input, Output, State, html, MATCH, ALL

from src.config import EXPORTS_DIR
from src.export import generate_benchmark_pack

from .charts import (
    price_vs_spec_scatter,
    price_vs_storage_scatter,
    steps_histogram,
    tci_bar_ranked,
    tci_distribution,
    top_deltas_bar,
    top_tools_bar,
    top_verbs_bar,
    tools_histogram,
)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _load(json_data: Any) -> pd.DataFrame:
    """Deserialize a DataFrame from dcc.Store JSON data."""
    if json_data is None:
        return pd.DataFrame()
    if isinstance(json_data, list):
        try:
            return pd.DataFrame(json_data)
        except Exception:
            return pd.DataFrame()
    if isinstance(json_data, dict):
        try:
            if {"data", "columns"}.issubset(json_data.keys()):
                return pd.DataFrame(json_data["data"], columns=json_data["columns"])
            return pd.DataFrame.from_dict(json_data)
        except Exception:
            return pd.DataFrame()
    if isinstance(json_data, str):
        if json_data in ("", "{}", "null"):
            return pd.DataFrame()
        try:
            return pd.read_json(json_data, orient="split")
        except Exception:
            try:
                return pd.read_json(json_data)
            except Exception:
                return pd.DataFrame()
    return pd.DataFrame()


def _to_list(value: Any) -> list[str]:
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


def _fmt(val: Any, prefix: str = "", suffix: str = "", ndigits: int = 1) -> str:
    try:
        return f"{prefix}{round(float(val), ndigits)}{suffix}"
    except (TypeError, ValueError):
        return "–"


def _generate_findings(
    devices_df: pd.DataFrame,
    manual_df: pd.DataFrame,
    top_deltas_df: pd.DataFrame,
) -> list:
    """Return a list of html.Li bullet points for the Key Findings box."""
    bullets: list[str] = []

    if not manual_df.empty and "TCI_per_manual" in manual_df.columns:
        idx = manual_df["TCI_per_manual"].idxmax()
        row = manual_df.loc[idx]
        label = str(row.get("title") or row.get("guide_id", "Unknown"))
        bullets.append(
            f"Highest complexity manual: {label} "
            f"(TCI {row['TCI_per_manual']:.1f} / 100)"
        )

    if not top_deltas_df.empty:
        row = top_deltas_df.iloc[0]
        bullets.append(
            f"Largest competitive gap: {row['left']} vs {row['right']} "
            f"({row['dimension']}, \u0394TCI = {row['delta_tci']:.2f})"
        )

    if not devices_df.empty and "price_usd" in devices_df.columns:
        price_num = pd.to_numeric(devices_df["price_usd"], errors="coerce")
        valid = devices_df.loc[price_num.notna()].copy()
        if not valid.empty:
            valid["_price_usd_num"] = price_num.loc[price_num.notna()]
            idx = valid["_price_usd_num"].idxmin()
            cheapest = valid.loc[idx]
            label = (
                f"{cheapest.get('brand', '')} {cheapest.get('model', cheapest.get('device_id', ''))}".strip()
            )
            bullets.append(f"Lowest-price device: {label} (${cheapest['_price_usd_num']:.0f})")

    if not devices_df.empty and "brand" in devices_df.columns:
        counts = devices_df["brand"].dropna().value_counts()
        if not counts.empty:
            top_brand = counts.idxmax()
            n = int(counts.iloc[0])
            bullets.append(
                f"Top brand by coverage: {top_brand} ({n} device{'s' if n > 1 else ''})"
            )

    if not manual_df.empty and "TCI_per_manual" in manual_df.columns:
        avg = manual_df["TCI_per_manual"].mean()
        std = manual_df["TCI_per_manual"].std()
        bullets.append(f"Portfolio TCI: avg {avg:.1f}, std {std:.1f} (scale 0–100)")

    if not bullets:
        return [html.P("Insufficient data to generate findings.", className="text-muted mb-0")]

    return [html.Li(b, className="mb-1") for b in bullets]


# ---------------------------------------------------------------------------
# Callback registration
# ---------------------------------------------------------------------------


def register_callbacks(app, *_args, **_kwargs) -> None:  # noqa: ANN001
    """Register all Dash callbacks. Data arrives via dcc.Store, not closures."""

    # -----------------------------------------------------------------------
    # Tab 1 – Executive Overview
    # -----------------------------------------------------------------------

    @app.callback(
        Output("kpi-devices", "children"),
        Output("kpi-manuals", "children"),
        Output("kpi-avg-tci", "children"),
        Output("kpi-median-price", "children"),
        Output("kpi-top-brand", "children"),
        Output("exec-tci-dist", "figure"),
        Output("exec-price-spec", "figure"),
        Output("exec-top-deltas", "figure"),
        Output("exec-findings", "children"),
        Input("store-devices", "data"),
        State("store-manual-tci", "data"),
        State("store-top-deltas", "data"),
    )
    def _update_executive(devices_json, manual_tci_json, top_deltas_json):
        devices = _load(devices_json)
        manual_tci = _load(manual_tci_json)
        top_deltas = _load(top_deltas_json)

        n_devices = str(len(devices)) if not devices.empty else "–"
        n_manuals = (
            str(int(manual_tci["guide_id"].nunique()))
            if not manual_tci.empty and "guide_id" in manual_tci.columns
            else "–"
        )
        avg_tci = (
            _fmt(manual_tci["TCI_per_manual"].mean())
            if not manual_tci.empty and "TCI_per_manual" in manual_tci.columns
            else "–"
        )
        if not devices.empty and "price_usd" in devices.columns:
            price_num = pd.to_numeric(devices["price_usd"], errors="coerce").dropna()
            med_price = f"${price_num.median():.0f}" if not price_num.empty else "–"
        else:
            med_price = "–"

        if not devices.empty and "brand" in devices.columns:
            brand_counts = devices["brand"].dropna().value_counts()
            top_brand = str(brand_counts.idxmax()) if not brand_counts.empty else "–"
        else:
            top_brand = "–"

        return (
            n_devices,
            n_manuals,
            avg_tci,
            med_price,
            top_brand,
            tci_distribution(manual_tci),
            price_vs_spec_scatter(devices, manual_tci),
            top_deltas_bar(top_deltas),
            _generate_findings(devices, manual_tci, top_deltas),
        )

    @app.callback(
        Output("exec-export-status", "children"),
        Input("exec-generate-pack-btn", "n_clicks"),
        State("store-devices", "data"),
        State("store-steps", "data"),
        State("store-manual-tci", "data"),
        State("store-top-deltas", "data"),
        State("cx-manual-select", "value"),
        prevent_initial_call=True,
    )
    def _generate_export_pack(
        _n_clicks,
        devices_json,
        steps_json,
        manual_json,
        top_deltas_json,
        selected_guide_id,
    ):
        devices = _load(devices_json)
        steps = _load(steps_json)
        manual_tci = _load(manual_json)
        top_deltas = _load(top_deltas_json)

        try:
            paths = generate_benchmark_pack(
                output_dir=Path(EXPORTS_DIR),
                devices_df=devices,
                steps_df=steps,
                manual_df=manual_tci,
                top_deltas_df=top_deltas,
                selected_guide_id=selected_guide_id,
            )
            export_dir = str(paths["export_dir"])
            xlsx_path = str(paths["xlsx"])
            pptx_path = str(paths["pptx"])
            onepager_path = str(paths["onepager"])

            return dbc.Alert(
                [
                    html.Strong("Export pack generated successfully."),
                    html.Br(),
                    html.Span(f"XLSX: {xlsx_path}"),
                    html.Br(),
                    html.Span(f"PPTX: {pptx_path}"),
                    html.Br(),
                    html.Span(f"One-pager: {onepager_path}"),
                    html.Br(),
                    html.Span(f"Open files from: {export_dir}"),
                ],
                color="success",
                className="py-2",
            )
        except Exception as exc:
            return dbc.Alert(
                [
                    html.Strong("Export failed."),
                    html.Br(),
                    html.Span(str(exc)),
                ],
                color="danger",
                className="py-2",
            )

    # -----------------------------------------------------------------------
    # Tab 2 – Complexity Explorer: charts + manual dropdown options
    # -----------------------------------------------------------------------

    @app.callback(
        Output("cx-steps-hist", "figure"),
        Output("cx-tools-hist", "figure"),
        Output("cx-top-tools", "figure"),
        Output("cx-top-verbs", "figure"),
        Output("cx-tci-ranked", "figure"),
        Output("cx-manual-select", "options"),
        Input("cx-filter-category", "value"),
        Input("cx-filter-keyword", "value"),
        Input("cx-filter-min-steps", "value"),
        Input("cx-filter-min-tools", "value"),
        Input("cx-filter-has-images", "value"),
        Input("cx-tci-top-n", "value"),
        State("store-steps", "data"),
        State("store-manual-tci", "data"),
    )
    def _update_complexity(
        category, keyword, min_steps, min_tools, need_images, top_n, steps_json, manual_json
    ):
        top_n = int(top_n) if top_n else 25
        steps = _load(steps_json)
        mf = _load(manual_json)

        # Apply guide-level filters on the manual TCI DataFrame
        if not mf.empty:
            if category and category != "ALL" and "category" in mf.columns:
                mf = mf[mf["category"].astype(str).str.lower() == str(category).lower()]

            if keyword:
                kw = keyword.strip().lower()
                if kw and "title" in mf.columns:
                    mf = mf[
                        mf["title"].astype(str).str.lower().str.contains(kw, na=False)
                    ]

            if min_steps and "steps_count" in mf.columns:
                mf = mf[mf["steps_count"] >= int(min_steps)]

            if min_tools and "tools_count_unique" in mf.columns:
                mf = mf[mf["tools_count_unique"] >= int(min_tools)]

            if need_images and "image_steps_ratio" in mf.columns:
                mf = mf[mf["image_steps_ratio"] > 0]

        # Filter raw steps to only those in matching guides
        sf = steps.copy() if not steps.empty else pd.DataFrame()
        if not mf.empty and not sf.empty and "guide_id" in sf.columns:
            sf = sf[sf["guide_id"].isin(mf["guide_id"])]
        elif mf.empty:
            sf = pd.DataFrame()

        # Build manual dropdown options
        opts: list[dict[str, str]] = []
        if not mf.empty and "guide_id" in mf.columns:
            label_col = "title" if "title" in mf.columns else "guide_id"
            opts = [
                {
                    "label": str(row[label_col]) or str(row["guide_id"]),
                    "value": str(row["guide_id"]),
                }
                for _, row in mf.iterrows()
            ]

        return (
            steps_histogram(sf),
            tools_histogram(sf),
            top_tools_bar(sf),
            top_verbs_bar(sf),
            tci_bar_ranked(mf, top_n=top_n),
            opts,
        )

    # -----------------------------------------------------------------------
    # Tab 2 – Manual Drill-down step summary
    # -----------------------------------------------------------------------

    @app.callback(
        Output("cx-step-summary", "children"),
        Input("cx-manual-select", "value"),
        State("store-steps", "data"),
        State("store-manual-tci", "data"),
    )
    def _update_step_summary(guide_id, steps_json, manual_json):
        if not guide_id:
            return html.P(
                "Select a manual above to inspect its steps.", className="text-muted"
            )

        steps = _load(steps_json)
        manual_tci = _load(manual_json)

        guide_steps = (
            steps[steps["guide_id"] == guide_id]
            if not steps.empty and "guide_id" in steps.columns
            else pd.DataFrame()
        )
        guide_meta = (
            manual_tci[manual_tci["guide_id"] == guide_id]
            if not manual_tci.empty and "guide_id" in manual_tci.columns
            else pd.DataFrame()
        )

        if guide_steps.empty:
            return html.P("No step data found for this manual.", className="text-muted")

        if "step_order" in guide_steps.columns:
            guide_steps = guide_steps.sort_values("step_order")

        # Header metadata
        header_parts: list[Any] = []
        if not guide_meta.empty:
            row = guide_meta.iloc[0]
            title = str(row.get("title") or guide_id)
            tci = f"{row['TCI_per_manual']:.1f}" if "TCI_per_manual" in row else "–"
            n_steps = int(row.get("steps_count", len(guide_steps)))
            n_tools = int(row.get("tools_count_unique", 0))
            header_parts = [
                html.H6(title, className="mb-1 fw-bold"),
                html.P(
                    f"TCI: {tci} / 100  ·  {n_steps} steps  ·  {n_tools} unique tools",
                    className="text-muted mb-2 small",
                ),
            ]

        img_count = (
            int(guide_steps["has_images"].sum())
            if "has_images" in guide_steps.columns
            else 0
        )
        header_parts.append(
            html.P(
                f"Steps with images: {img_count} / {len(guide_steps)}",
                className="small mb-3 text-info",
            )
        )

        # Per-step items
        step_items: list[Any] = []
        for _, step in guide_steps.iterrows():
            order = int(step.get("step_order", 0))
            text = str(step.get("text_raw", ""))[:250]
            tools = _to_list(step.get("tools_extracted", []))
            parts = _to_list(step.get("word_level_parts_clean", []))
            has_img = bool(step.get("has_images", False))
            img_urls = _to_list(step.get("images", []))

            badges: list[Any] = []
            if has_img:
                badges.append(dbc.Badge("image", color="info", className="me-1"))
            for t in tools[:4]:
                badges.append(dbc.Badge(t, color="secondary", className="me-1 small"))

            parts_text = ""
            if parts:
                shown = ", ".join(parts[:4])
                parts_text = shown + (f" +{len(parts) - 4} more" if len(parts) > 4 else "")

            # Image preview button + collapsible gallery
            img_section: list[Any] = []
            if has_img and img_urls:
                img_section = [
                    dbc.Button(
                        f"🖼 Preview {len(img_urls)} image{'s' if len(img_urls) != 1 else ''}",
                        id={"type": "step-img-toggle", "index": order},
                        size="sm",
                        color="info",
                        outline=True,
                        className="mt-1 mb-1",
                    ),
                    dbc.Collapse(
                        html.Div(
                            [
                                html.Img(
                                    src=url,
                                    style={
                                        "maxWidth": "180px",
                                        "maxHeight": "160px",
                                        "objectFit": "contain",
                                        "marginRight": "6px",
                                        "marginBottom": "4px",
                                        "border": "1px solid #dee2e6",
                                        "borderRadius": "4px",
                                    },
                                )
                                for url in img_urls
                            ],
                            className="d-flex flex-wrap mt-1 mb-2",
                        ),
                        id={"type": "step-img-collapse", "index": order},
                        is_open=False,
                    ),
                ]

            step_items.append(
                html.Div(
                    [
                        html.Strong(f"Step {order}: "),
                        html.Span(text),
                        html.Div(badges, className="mt-1"),
                        html.Small(
                            f"Parts: {parts_text}" if parts_text else "",
                            className="text-muted",
                        ),
                        *img_section,
                    ],
                    className="mb-2 pb-2 border-bottom",
                )
            )

        return html.Div(header_parts + step_items)

    # -----------------------------------------------------------------------
    # Image preview toggle (pattern-matching, per step)
    # -----------------------------------------------------------------------

    @app.callback(
        Output({"type": "step-img-collapse", "index": MATCH}, "is_open"),
        Input({"type": "step-img-toggle", "index": MATCH}, "n_clicks"),
        State({"type": "step-img-collapse", "index": MATCH}, "is_open"),
        prevent_initial_call=True,
    )
    def _toggle_step_images(_n_clicks: int | None, is_open: bool) -> bool:
        return not bool(is_open)

    # -----------------------------------------------------------------------
    # Tab 3 – Competitive Market Explorer
    # -----------------------------------------------------------------------

    @app.callback(
        Output("mkt-price-ram", "figure"),
        Output("mkt-price-storage", "figure"),
        Output("mkt-devices-table", "columns"),
        Output("mkt-devices-table", "data"),
        Input("mkt-filter-brand", "value"),
        Input("mkt-filter-year", "value"),
        Input("mkt-filter-price", "value"),
        State("store-devices", "data"),
        State("store-manual-tci", "data"),
    )
    def _update_market(brand, year_range, price_range, devices_json, manual_json):
        devices = _load(devices_json)
        manual_tci = _load(manual_json)

        df = devices.copy() if not devices.empty else pd.DataFrame()

        if not df.empty:
            if "release_year" in df.columns:
                df["release_year"] = pd.to_numeric(df["release_year"], errors="coerce")
            if "price_usd" in df.columns:
                df["price_usd"] = pd.to_numeric(df["price_usd"], errors="coerce")
            if "ram_gb" in df.columns:
                df["ram_gb"] = pd.to_numeric(df["ram_gb"], errors="coerce")
            if "storage_gb" in df.columns:
                df["storage_gb"] = pd.to_numeric(df["storage_gb"], errors="coerce")

            if brand and brand != "ALL" and "brand" in df.columns:
                df = df[df["brand"] == brand]

            if year_range and len(year_range) == 2 and "release_year" in df.columns:
                year_col = df["release_year"]
                if year_col.notna().any():
                    mask_year = year_col.isna() | year_col.between(
                        year_range[0], year_range[1], inclusive="both"
                    )
                    df = df[mask_year]

            if price_range and len(price_range) == 2 and "price_usd" in df.columns:
                price_col = df["price_usd"]
                if price_col.notna().any():
                    mask_price = price_col.isna() | price_col.between(
                        price_range[0], price_range[1], inclusive="both"
                    )
                    df = df[mask_price]

        # DataTable columns — preserve priority order, use only existing columns
        wanted = [
            "device_id", "brand", "model", "category",
            "release_year", "price_usd", "price_bucket",
            "ram_gb", "storage_gb", "chipset",
        ]
        table_cols = [c for c in wanted if c in df.columns]
        col_defs = [
            {"name": c.replace("_", " ").title(), "id": c} for c in table_cols
        ]
        table_data = (
            df[table_cols].round(2).to_dict("records") if not df.empty else []
        )

        return (
            price_vs_spec_scatter(df, manual_tci),
            price_vs_storage_scatter(df),
            col_defs,
            table_data,
        )
