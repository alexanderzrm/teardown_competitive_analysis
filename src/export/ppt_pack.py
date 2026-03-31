"""Minimal PPTX export pack builder."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from pptx import Presentation


def build_ppt_pack(output_path: Path, devices_df: pd.DataFrame, complexity_df: pd.DataFrame) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "Competitive Benchmark Pack"
    slide.placeholders[1].text = "Phase 1 Demo - Sample Data"

    slide2 = prs.slides.add_slide(prs.slide_layouts[1])
    slide2.shapes.title.text = "Summary"
    body = slide2.shapes.placeholders[1].text_frame
    body.text = f"Devices: {len(devices_df)}"
    p = body.add_paragraph()
    p.text = f"Avg Complexity: {complexity_df['complexity_index'].mean():.2f}"

    prs.save(str(output_path))
    return output_path
