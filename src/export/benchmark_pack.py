"""Phase 5 export pack generator: XLSX + PPTX + one-pager markdown."""

from __future__ import annotations

import ast
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import pandas as pd
import plotly.io as pio
from pptx import Presentation
from pptx.util import Inches

from src.viz.charts import price_vs_spec_scatter, tci_distribution, top_deltas_bar


def _to_list(value: Any) -> list[str]:
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str) and value.startswith("["):
        try:
            parsed = ast.literal_eval(value)
            if isinstance(parsed, list):
                return [str(v) for v in parsed]
        except (ValueError, SyntaxError):
            return []
    return []


def _safe_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)


def _build_toolbox_table(steps_df: pd.DataFrame) -> pd.DataFrame:
    if steps_df.empty:
        return pd.DataFrame(columns=["guide_id", "step_order", "tool"])

    records: list[dict[str, Any]] = []
    for _, row in steps_df.iterrows():
        tools = _to_list(row.get("tools_extracted", []))
        if not tools:
            continue
        for tool in tools:
            records.append(
                {
                    "guide_id": row.get("guide_id", ""),
                    "step_order": row.get("step_order", 0),
                    "tool": tool,
                }
            )

    if not records:
        return pd.DataFrame(columns=["guide_id", "step_order", "tool"])

    toolbox_df = pd.DataFrame(records)
    return toolbox_df.drop_duplicates().sort_values(["guide_id", "step_order", "tool"])


def _build_derived_metrics_table(manual_df: pd.DataFrame) -> pd.DataFrame:
    preferred = [
        "guide_id",
        "device_id",
        "title",
        "category",
        "TCI_per_manual",
        "procedure_complexity",
        "tooling_complexity",
        "evidence_richness",
        "steps_count",
        "tools_count_total",
        "tools_count_unique",
        "tools_diversity",
        "verbs_count",
        "parts_count",
        "image_steps_ratio",
    ]

    if manual_df.empty:
        return pd.DataFrame(columns=preferred)

    cols = [c for c in preferred if c in manual_df.columns]
    if not cols:
        return manual_df.copy()
    return manual_df[cols].copy()


def _save_plotly_image(fig: Any, output_path: Path) -> bool:
    try:
        fig.write_image(str(output_path), format="png", width=1280, height=720, scale=2)
        return True
    except Exception:
        try:
            png_bytes = pio.to_image(fig, format="png", width=1280, height=720, scale=2)
            output_path.write_bytes(png_bytes)
            return True
        except Exception:
            return False


def _add_chart_slide(prs: Presentation, title: str, image_path: Path | None, fallback_text: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = title
    if image_path and image_path.exists():
        slide.shapes.add_picture(str(image_path), Inches(0.5), Inches(1.2), Inches(9.0), Inches(5.8))
        return

    body = slide.shapes.add_textbox(Inches(0.7), Inches(1.5), Inches(8.6), Inches(2.0))
    body.text_frame.text = fallback_text


def _pick_drilldown_manual(manual_df: pd.DataFrame, selected_guide_id: str | None) -> pd.Series | None:
    if manual_df.empty:
        return None

    if selected_guide_id and "guide_id" in manual_df.columns:
        chosen = manual_df[manual_df["guide_id"] == selected_guide_id]
        if not chosen.empty:
            return chosen.iloc[0]

    if "TCI_per_manual" in manual_df.columns:
        return manual_df.sort_values("TCI_per_manual", ascending=False).iloc[0]

    return manual_df.iloc[0]


def generate_benchmark_pack(
    output_dir: Path,
    devices_df: pd.DataFrame,
    steps_df: pd.DataFrame,
    manual_df: pd.DataFrame,
    top_deltas_df: pd.DataFrame,
    selected_guide_id: str | None = None,
) -> dict[str, Path]:
    """Generate timestamped XLSX + PPTX + one-pager markdown export files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_name = f"competitive_benchmark_pack_{ts}"

    xlsx_path = output_dir / f"{base_name}.xlsx"
    pptx_path = output_dir / f"{base_name}.pptx"
    md_path = output_dir / f"{base_name}_onepager.md"

    toolbox_df = _build_toolbox_table(steps_df)
    derived_metrics_df = _build_derived_metrics_table(manual_df)

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        devices_df.to_excel(writer, sheet_name="device_table", index=False)
        steps_df.to_excel(writer, sheet_name="procedure_steps", index=False)
        toolbox_df.to_excel(writer, sheet_name="toolbox", index=False)
        derived_metrics_df.to_excel(writer, sheet_name="derived_metrics", index=False)

    with TemporaryDirectory(prefix="benchmark_pack_") as tmp_dir:
        chart_dir = Path(tmp_dir)

        market_fig = price_vs_spec_scatter(devices_df, manual_df)
        tci_fig = tci_distribution(manual_df)
        deltas_fig = top_deltas_bar(top_deltas_df)

        market_img = chart_dir / "market_snapshot.png"
        tci_img = chart_dir / "tci_snapshot.png"
        deltas_img = chart_dir / "top_deltas.png"

        market_ok = _save_plotly_image(market_fig, market_img)
        tci_ok = _save_plotly_image(tci_fig, tci_img)
        deltas_ok = _save_plotly_image(deltas_fig, deltas_img)

        prs = Presentation()

        slide1 = prs.slides.add_slide(prs.slide_layouts[1])
        slide1.shapes.title.text = "Competitive Benchmark Pack"
        slide1.placeholders[1].text = (
            "Scope: GSMArena market dataset + MyFixit teardown procedures\n"
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        )

        _add_chart_slide(
            prs,
            "Market Snapshot",
            market_img if market_ok else None,
            "Market chart image could not be rendered. Install kaleido for static Plotly exports.",
        )

        slide3 = prs.slides.add_slide(prs.slide_layouts[5])
        slide3.shapes.title.text = "Teardown Complexity Snapshot"
        if tci_ok:
            slide3.shapes.add_picture(str(tci_img), Inches(0.5), Inches(1.2), Inches(6.2), Inches(5.0))
        else:
            box = slide3.shapes.add_textbox(Inches(0.6), Inches(1.3), Inches(6.0), Inches(1.2))
            box.text_frame.text = "TCI distribution image unavailable (kaleido missing)."

        manual_count = int(manual_df["guide_id"].nunique()) if not manual_df.empty and "guide_id" in manual_df.columns else 0
        avg_tci = float(manual_df["TCI_per_manual"].mean()) if not manual_df.empty and "TCI_per_manual" in manual_df.columns else 0.0
        avg_steps = float(manual_df["steps_count"].mean()) if not manual_df.empty and "steps_count" in manual_df.columns else 0.0
        kpi_box = slide3.shapes.add_textbox(Inches(6.9), Inches(1.5), Inches(2.6), Inches(3.6))
        tf = kpi_box.text_frame
        tf.text = f"Manuals: {manual_count}"
        tf.add_paragraph().text = f"Avg TCI: {avg_tci:.1f}"
        tf.add_paragraph().text = f"Avg Steps: {avg_steps:.1f}"

        _add_chart_slide(
            prs,
            "Top Deltas",
            deltas_img if deltas_ok else None,
            "Top-deltas chart image could not be rendered. Install kaleido for static Plotly exports.",
        )

        selected = _pick_drilldown_manual(manual_df, selected_guide_id)
        slide5 = prs.slides.add_slide(prs.slide_layouts[1])
        slide5.shapes.title.text = "Drill-down Example"
        detail_lines: list[str] = []
        if selected is not None:
            gid = _safe_text(selected.get("guide_id", ""))
            title = _safe_text(selected.get("title", gid))
            guide_steps = (
                steps_df[steps_df["guide_id"] == gid]
                if not steps_df.empty and "guide_id" in steps_df.columns
                else pd.DataFrame()
            )
            tools = sorted(set(toolbox_df[toolbox_df["guide_id"] == gid]["tool"].astype(str).tolist())) if not toolbox_df.empty else []
            n_img_steps = int(guide_steps["has_images"].sum()) if not guide_steps.empty and "has_images" in guide_steps.columns else 0

            detail_lines = [
                f"Manual: {title}",
                f"Guide ID: {gid}",
                f"Steps: {len(guide_steps)}",
                f"Unique tools: {len(tools)}",
                f"Evidence (steps with images): {n_img_steps}",
            ]
            if tools:
                detail_lines.append("Top tools: " + ", ".join(tools[:8]))
        else:
            detail_lines = ["No manual data available for drill-down summary."]

        slide5.placeholders[1].text = "\n".join(detail_lines)

        slide6 = prs.slides.add_slide(prs.slide_layouts[1])
        slide6.shapes.title.text = "Implications & Next Actions"
        tf6 = slide6.placeholders[1].text_frame
        tf6.text = "Implications"
        tf6.add_paragraph().text = "Complexity and tooling intensity indicate serviceability risk pockets by category."
        tf6.add_paragraph().text = "Price-to-spec and TCI trends can guide competitive positioning decisions."
        tf6.add_paragraph().text = ""
        tf6.add_paragraph().text = "Next Actions"
        tf6.add_paragraph().text = "Map derived metrics into PLM data marts for release planning and BOM/service strategy."
        tf6.add_paragraph().text = "Schema mapping: device_table, procedure_steps, toolbox, derived_metrics."

        prs.save(str(pptx_path))

    manual_count = int(manual_df["guide_id"].nunique()) if not manual_df.empty and "guide_id" in manual_df.columns else 0
    avg_tci = float(manual_df["TCI_per_manual"].mean()) if not manual_df.empty and "TCI_per_manual" in manual_df.columns else 0.0

    top_gap = "n/a"
    if not top_deltas_df.empty and {"left", "right", "delta_tci"}.issubset(top_deltas_df.columns):
        row = top_deltas_df.iloc[0]
        top_gap = f"{row['left']} vs {row['right']} (delta TCI {float(row['delta_tci']):.2f})"

    schema_rel_link = "../schemas/plm_schema.md"
    md_path.write_text(
        "\n".join(
            [
                f"# Competitive Benchmark Pack ({ts})",
                "",
                f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "",
                "## Key Findings",
                f"- Devices analyzed: {len(devices_df)}",
                f"- Manuals analyzed: {manual_count}",
                f"- Average TCI: {avg_tci:.1f}",
                f"- Leading competitive gap: {top_gap}",
                "",
                "## Exported Files",
                f"- {xlsx_path.name}",
                f"- {pptx_path.name}",
                f"- {md_path.name}",
                "",
                "## PLM Schema Link",
                f"- [PLM schema documentation]({schema_rel_link})",
                "",
                "## Recommended PLM Mapping",
                "- device_table -> Product master + market attributes",
                "- procedure_steps -> Service procedures",
                "- toolbox -> Tooling requirements",
                "- derived_metrics -> Complexity KPIs and prioritization",
            ]
        ),
        encoding="utf-8",
    )

    return {
        "xlsx": xlsx_path,
        "pptx": pptx_path,
        "onepager": md_path,
        "export_dir": output_dir,
    }
