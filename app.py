"""Entrypoint for the Competitive Teardown Analyst demo app."""

from __future__ import annotations

import logging

import dash
import dash_bootstrap_components as dbc

from src.config import (
    APP_PORT,
    APP_TITLE,
    DEBUG,
    GSMARENA_EXPECTED_CSV,
    GSMARENA_DATA_DIR,
    GSM_ARENA_SAMPLE,
    MYFIXIT_FILE_PATTERNS,
    MYFIXIT_DATA_DIR,
    MYFIXIT_SAMPLE,
    NORMALIZED_OUTPUT_DIR,
    setup_logging,
)
from src.data.gsmarena_loader import load_gsmarena_data, normalize_device_table
from src.data.gsmarena_loader import discover_gsmarena_csv
from src.data.myfixit_loader import load_myfixit_guides, to_teardown_procedure_table
from src.data.myfixit_loader import discover_myfixit_jsonl_files
from src.data.normalize import build_normalized_tables, write_normalized_tables_csv
from src.metrics.complexity import aggregate_tci, compute_top_deltas, run_tci_invariant_checks
from src.viz.callbacks import register_callbacks
from src.viz.layout import build_layout

LOGGER = logging.getLogger(__name__)


def _using_sample_data() -> bool:
    """Return True when no real dataset files are present on disk."""
    myfixit_files: list = []
    if MYFIXIT_DATA_DIR.exists():
        for pattern in MYFIXIT_FILE_PATTERNS:
            myfixit_files.extend(MYFIXIT_DATA_DIR.glob(pattern))
    gsmarena_files = list(GSMARENA_DATA_DIR.glob("*.csv")) if GSMARENA_DATA_DIR.exists() else []
    return len(myfixit_files) == 0 and len(gsmarena_files) == 0


def _build_data_status() -> dict[str, object]:
    myfixit_files = discover_myfixit_jsonl_files(MYFIXIT_DATA_DIR, MYFIXIT_SAMPLE)
    myfixit_real_files: list = []
    if MYFIXIT_DATA_DIR.exists():
        for pattern in MYFIXIT_FILE_PATTERNS:
            myfixit_real_files.extend(sorted(MYFIXIT_DATA_DIR.glob(pattern)))
    gsmarena_file = discover_gsmarena_csv(GSMARENA_DATA_DIR, GSM_ARENA_SAMPLE)
    gsmarena_real_files = sorted(GSMARENA_DATA_DIR.glob("*.csv")) if GSMARENA_DATA_DIR.exists() else []

    return {
        "myfixit": {
            "present": len(myfixit_real_files) > 0,
            "count": len(myfixit_files),
            "source": ", ".join(str(p) for p in myfixit_files),
        },
        "gsmarena": {
            "present": len(gsmarena_real_files) > 0,
            "count": 1 if gsmarena_file else 0,
            "source": str(gsmarena_file),
            "expected": str(GSMARENA_EXPECTED_CSV),
        },
    }


def build_app() -> dash.Dash:
    setup_logging()

    data_status = _build_data_status()

    gsmarena_raw = load_gsmarena_data(GSMARENA_DATA_DIR, GSM_ARENA_SAMPLE)
    myfixit_guides = load_myfixit_guides(MYFIXIT_DATA_DIR, MYFIXIT_SAMPLE)

    device_table = normalize_device_table(gsmarena_raw)
    procedure_steps_table = to_teardown_procedure_table(myfixit_guides)
    tables = build_normalized_tables(device_table, procedure_steps_table, myfixit_guides)

    run_tci_invariant_checks()
    tci_agg = aggregate_tci(
        tables["procedure_steps_table"],
        tables["toolbox_table"],
        tables["device_table"],
    )
    top_deltas = compute_top_deltas(tci_agg, top_n=5)

    # Merge TCI back into derived_metrics_table
    derived_tci = tci_agg["by_device"].rename(columns={"TCI_mean": "complexity_index"})
    if not derived_tci.empty and {"device_id", "complexity_index"}.issubset(derived_tci.columns):
        tables["derived_metrics_table"] = tables["derived_metrics_table"].merge(
            derived_tci[["device_id", "complexity_index"]],
            on="device_id",
            how="left",
        )
    elif "complexity_index" not in tables["derived_metrics_table"].columns:
        tables["derived_metrics_table"]["complexity_index"] = 0.0
    tables["derived_metrics_table"]["complexity_index"] = tables["derived_metrics_table"][
        "complexity_index"
    ].fillna(tables["derived_metrics_table"].get("complexity_proxy", 0.0))

    write_normalized_tables_csv(tables, NORMALIZED_OUTPUT_DIR)

    LOGGER.info(
        "Loaded devices=%s guides=%s steps=%s",
        len(tables["device_table"]),
        len(myfixit_guides),
        len(tables["procedure_steps_table"]),
    )
    if not top_deltas.empty:
        LOGGER.info("Top deltas (TCI): %s", top_deltas.to_dict("records"))

    # ------------------------------------------------------------------
    # Derive layout parameters from data
    # ------------------------------------------------------------------
    dev = tables["device_table"]
    manual_tci = tci_agg["manual"]

    brands = sorted(dev["brand"].dropna().unique().tolist())
    categories = sorted(
        (
            manual_tci["category"].dropna().unique().tolist()
            if not manual_tci.empty and "category" in manual_tci.columns
            else dev["category"].dropna().unique().tolist()
        )
    )

    year_min, year_max = 2020, 2024
    if "release_year" in dev.columns and dev["release_year"].notna().any():
        year_min = int(dev["release_year"].dropna().min())
        year_max = int(dev["release_year"].dropna().max())

    price_min, price_max = 0.0, 2000.0
    if "price_usd" in dev.columns and dev["price_usd"].notna().any():
        price_min = float(dev["price_usd"].dropna().min())
        price_max = float(dev["price_usd"].dropna().max())

    # ------------------------------------------------------------------
    # Prepare compact payloads for dcc.Store to keep frontend callbacks stable
    # ------------------------------------------------------------------
    device_store_cols = [
        "device_id",
        "brand",
        "model",
        "category",
        "release_year",
        "price_usd",
        "price_bucket",
        "chipset",
        "ram_gb",
        "storage_gb",
    ]
    manual_store_cols = [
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
        "procedure_complexity",
        "tooling_complexity",
        "evidence_richness",
        "TCI_per_manual",
    ]
    steps_store_cols = [
        "guide_id",
        "device_id",
        "title",
        "category",
        "guide_url",
        "step_order",
        "text_raw",
        "images",
        "tools_extracted",
        "word_level_parts_clean",
        "removal_verbs",
        "num_tools_step",
        "num_parts_step",
        "has_images",
        "verbs_count",
    ]

    device_store_df = tables["device_table"][[c for c in device_store_cols if c in tables["device_table"].columns]].copy()
    manual_store_df = manual_tci[[c for c in manual_store_cols if c in manual_tci.columns]].copy()
    steps_store_df = tables["procedure_steps_table"][[c for c in steps_store_cols if c in tables["procedure_steps_table"].columns]].copy()

    store_data = {
        "store-devices": device_store_df.to_dict("records"),
        "store-steps": steps_store_df.to_dict("records"),
        "store-manual-tci": manual_store_df.to_dict("records"),
        "store-top-deltas": top_deltas.to_dict("records"),
    }

    # ------------------------------------------------------------------
    # Build Dash app
    # ------------------------------------------------------------------
    app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
    app.title = APP_TITLE

    app.layout = build_layout(
        brands=brands,
        categories=categories,
        year_min=year_min,
        year_max=year_max,
        price_min=price_min,
        price_max=price_max,
        store_data=store_data,
        using_sample_data=_using_sample_data(),
        data_status=data_status,
    )

    register_callbacks(app)

    return app


if __name__ == "__main__":
    dash_app = build_app()
    dash_app.run(debug=DEBUG, port=APP_PORT)
