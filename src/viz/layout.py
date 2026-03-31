"""Dash page layout – Phase 4 (3-tab PLM UI)."""

from __future__ import annotations

from typing import Any

import dash_bootstrap_components as dbc
from dash import dash_table, dcc, html


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _kpi_card(title: str, value_id: str, color: str) -> dbc.Col:
    return dbc.Col(
        dbc.Card(
            dbc.CardBody(
                [
                    html.P(title, className="card-text text-muted small mb-1"),
                    html.H4("–", id=value_id, className="card-title mb-0 fw-bold"),
                ]
            ),
            color=color,
            outline=True,
            className="h-100 shadow-sm",
        ),
        md=True,
        className="mb-3",
    )


def _section(text: str) -> html.H5:
    return html.H5(text, className="mt-4 mb-2 text-secondary border-bottom pb-1")


# ---------------------------------------------------------------------------
# Tab 1 – Executive Overview
# ---------------------------------------------------------------------------


def _tab_executive() -> dbc.Tab:
    kpi_row = dbc.Row(
        [
            _kpi_card("Devices", "kpi-devices", "primary"),
            _kpi_card("Manuals", "kpi-manuals", "success"),
            _kpi_card("Avg TCI", "kpi-avg-tci", "warning"),
            _kpi_card("Median Price", "kpi-median-price", "info"),
            _kpi_card("Top Brand", "kpi-top-brand", "secondary"),
        ],
        className="g-2 mt-2",
    )
    charts_row = dbc.Row(
        [
            dbc.Col(dcc.Graph(id="exec-tci-dist"), md=6),
            dbc.Col(dcc.Graph(id="exec-price-spec"), md=6),
        ],
        className="mb-3",
    )
    export_row = dbc.Row(
        dbc.Col(
            [
                dbc.Button(
                    "Generate Competitive Benchmark Pack (PPTX + XLSX)",
                    id="exec-generate-pack-btn",
                    color="primary",
                    className="mb-2",
                ),
                html.Div(id="exec-export-status"),
            ],
            md=12,
        ),
        className="mb-2",
    )
    bottom_row = dbc.Row(
        [
            dbc.Col(dcc.Graph(id="exec-top-deltas"), md=8),
            dbc.Col(
                [
                    _section("Key Findings"),
                    html.Ul(
                        id="exec-findings",
                        className="list-unstyled p-3 bg-light rounded border small",
                        style={"minHeight": "180px"},
                    ),
                ],
                md=4,
            ),
        ],
        className="mb-3",
    )
    return dbc.Tab(
        label="Executive Overview",
        tab_id="tab-executive",
        children=[
            _section("Portfolio KPIs"),
            kpi_row,
            charts_row,
            export_row,
            bottom_row,
        ],
    )


# ---------------------------------------------------------------------------
# Tab 2 – Teardown Complexity Explorer
# ---------------------------------------------------------------------------


def _tab_complexity(categories: list[str]) -> dbc.Tab:
    filter_card = dbc.Card(
        dbc.CardBody(
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Category", className="small fw-bold"),
                            dcc.Dropdown(
                                id="cx-filter-category",
                                options=[{"label": "All", "value": "ALL"}]
                                + [{"label": c, "value": c} for c in categories],
                                value="ALL",
                                clearable=False,
                            ),
                        ],
                        md=3,
                    ),
                    dbc.Col(
                        [
                            html.Label("Device / keyword", className="small fw-bold"),
                            dbc.Input(
                                id="cx-filter-keyword",
                                type="text",
                                placeholder="e.g. iPhone…",
                                debounce=True,
                            ),
                        ],
                        md=3,
                    ),
                    dbc.Col(
                        [
                            html.Label("Min steps", className="small fw-bold"),
                            dcc.Slider(
                                id="cx-filter-min-steps",
                                min=0,
                                max=50,
                                step=1,
                                value=0,
                                marks={0: "0", 10: "10", 20: "20", 50: "50"},
                                tooltip={"placement": "bottom", "always_visible": True},
                            ),
                        ],
                        md=3,
                    ),
                    dbc.Col(
                        [
                            html.Label("Min unique tools", className="small fw-bold"),
                            dcc.Slider(
                                id="cx-filter-min-tools",
                                min=0,
                                max=20,
                                step=1,
                                value=0,
                                marks={0: "0", 5: "5", 10: "10", 20: "20"},
                                tooltip={"placement": "bottom", "always_visible": True},
                            ),
                        ],
                        md=2,
                    ),
                    dbc.Col(
                        [
                            html.Label("Has images", className="small fw-bold"),
                            dbc.Switch(
                                id="cx-filter-has-images",
                                label="Required",
                                value=False,
                                className="mt-1",
                            ),
                        ],
                        md=1,
                    ),
                ],
                className="g-2",
            )
        ),
        className="mb-3 shadow-sm",
    )

    hist_row = dbc.Row(
        [
            dbc.Col(dcc.Graph(id="cx-steps-hist"), md=6),
            dbc.Col(dcc.Graph(id="cx-tools-hist"), md=6),
        ],
        className="mb-3",
    )
    freq_row = dbc.Row(
        [
            dbc.Col(dcc.Graph(id="cx-top-tools"), md=6),
            dbc.Col(dcc.Graph(id="cx-top-verbs"), md=6),
        ],
        className="mb-3",
    )
    tci_drill_row = dbc.Row(
        [
            dbc.Col(
                [
                    dbc.Row(
                        dbc.Col(
                            dbc.RadioItems(
                                id="cx-tci-top-n",
                                options=[
                                    {"label": "Top 15", "value": 15},
                                    {"label": "Top 25", "value": 25},
                                    {"label": "Top 50", "value": 50},
                                    {"label": "Top 100", "value": 100},
                                ],
                                value=25,
                                inline=True,
                                inputClassName="me-1",
                                labelClassName="me-3 small",
                                className="mb-1",
                            )
                        )
                    ),
                    dcc.Graph(id="cx-tci-ranked"),
                ],
                md=6,
            ),
            dbc.Col(
                [
                    _section("Manual Drill-down"),
                    dcc.Dropdown(
                        id="cx-manual-select",
                        placeholder="Select a manual to inspect its steps…",
                        clearable=True,
                    ),
                    _section("Step Summary"),
                    html.Div(
                        id="cx-step-summary",
                        className="p-2 bg-light rounded border small",
                        style={"maxHeight": "520px", "overflowY": "auto"},
                    ),
                ],
                md=6,
            ),
        ],
        className="mb-3",
    )
    return dbc.Tab(
        label="Teardown Complexity Explorer",
        tab_id="tab-complexity",
        children=[filter_card, hist_row, freq_row, tci_drill_row],
    )


# ---------------------------------------------------------------------------
# Tab 3 – Competitive Market Explorer
# ---------------------------------------------------------------------------


def _tab_market(
    brands: list[str],
    year_min: int,
    year_max: int,
    price_min: float,
    price_max: float,
) -> dbc.Tab:
    # Ensure valid slider ranges even with single-value data
    year_max = max(year_max, year_min + 1)
    price_max = max(price_max, price_min + 50.0)

    year_marks = {y: str(y) for y in range(year_min, year_max + 1)}
    pm_mid = int((price_min + price_max) / 2)
    price_marks = {
        int(price_min): f"${int(price_min)}",
        pm_mid: f"${pm_mid}",
        int(price_max): f"${int(price_max)}",
    }

    filter_card = dbc.Card(
        dbc.CardBody(
            dbc.Row(
                [
                    dbc.Col(
                        [
                            html.Label("Brand", className="small fw-bold"),
                            dcc.Dropdown(
                                id="mkt-filter-brand",
                                options=[{"label": "All", "value": "ALL"}]
                                + [{"label": b, "value": b} for b in brands],
                                value="ALL",
                                clearable=False,
                            ),
                        ],
                        md=3,
                    ),
                    dbc.Col(
                        [
                            html.Label("Release year", className="small fw-bold"),
                            dcc.RangeSlider(
                                id="mkt-filter-year",
                                min=year_min,
                                max=year_max,
                                step=1,
                                value=[year_min, year_max],
                                marks=year_marks,
                                tooltip={"placement": "bottom", "always_visible": True},
                            ),
                        ],
                        md=4,
                    ),
                    dbc.Col(
                        [
                            html.Label("Price range (USD)", className="small fw-bold"),
                            dcc.RangeSlider(
                                id="mkt-filter-price",
                                min=price_min,
                                max=price_max,
                                step=50,
                                value=[price_min, price_max],
                                marks=price_marks,
                                tooltip={"placement": "bottom", "always_visible": True},
                            ),
                        ],
                        md=5,
                    ),
                ],
                className="g-2",
            )
        ),
        className="mb-3 shadow-sm",
    )

    scatter_row = dbc.Row(
        [
            dbc.Col(dcc.Graph(id="mkt-price-ram"), md=6),
            dbc.Col(dcc.Graph(id="mkt-price-storage"), md=6),
        ],
        className="mb-3",
    )
    table_row = dbc.Row(
        dbc.Col(
            [
                _section("Filtered Devices"),
                dash_table.DataTable(
                    id="mkt-devices-table",
                    columns=[],
                    data=[],
                    sort_action="native",
                    filter_action="native",
                    page_action="native",
                    page_size=10,
                    style_table={"overflowX": "auto"},
                    style_cell={
                        "textAlign": "left",
                        "padding": "4px 8px",
                        "fontSize": "13px",
                    },
                    style_header={
                        "fontWeight": "bold",
                        "backgroundColor": "#f8f9fa",
                        "borderBottom": "2px solid #dee2e6",
                    },
                    style_data_conditional=[
                        {"if": {"row_index": "odd"}, "backgroundColor": "#fafafa"}
                    ],
                ),
            ],
            md=12,
        ),
        className="mb-3",
    )
    return dbc.Tab(
        label="Competitive Market Explorer",
        tab_id="tab-market",
        children=[filter_card, scatter_row, table_row],
    )


# ---------------------------------------------------------------------------
# About & Licensing accordion
# ---------------------------------------------------------------------------


def _about_section() -> dbc.Accordion:
    return dbc.Accordion(
        [
            dbc.AccordionItem(
                [
                    html.P(
                        "This tool is a non-commercial research demonstration for competitive "
                        "product analysis, intended for academic and internal PLM / strategy use only."
                    ),
                    html.H6("Data Attribution", className="mt-3"),
                    html.Ul(
                        [
                            html.Li(
                                [
                                    html.Strong("Teardown procedure data"),
                                    " — iFixit repair guides, licensed under ",
                                    html.Strong("CC BY-NC-SA 4.0"),
                                    ". See ",
                                    html.A(
                                        "ifixit.com/Info/Licensing",
                                        href="https://www.ifixit.com/Info/Licensing",
                                        target="_blank",
                                    ),
                                    ".",
                                ]
                            ),
                            html.Li(
                                [
                                    html.Strong("Device specification data"),
                                    " — GSMArena community database. "
                                    "Not for redistribution. For private research use only.",
                                ]
                            ),
                        ]
                    ),
                    html.H6("License", className="mt-3"),
                    html.P(
                        "All teardown procedure content is licensed under "
                        "Creative Commons Attribution – Non-Commercial – ShareAlike 4.0 International "
                        "(CC BY-NC-SA 4.0). You must attribute iFixit, may not use the content for "
                        "commercial purposes, and must share any derivative works under the same licence."
                    ),
                    dbc.Stack(
                        [
                            dbc.Badge("CC BY-NC-SA 4.0", color="warning"),
                            dbc.Badge("Non-Commercial Only", color="danger"),
                            dbc.Badge("Attribution Required", color="info"),
                        ],
                        direction="horizontal",
                        gap=2,
                    ),
                ],
                title="About & Licensing",
            )
        ],
        start_collapsed=True,
        className="mt-4 mb-4",
    )


def _data_status_widget(data_status: dict[str, Any] | None = None) -> dbc.Card:
    status = data_status or {}
    myfixit = status.get("myfixit", {}) if isinstance(status.get("myfixit", {}), dict) else {}
    gsmarena = status.get("gsmarena", {}) if isinstance(status.get("gsmarena", {}), dict) else {}

    myfixit_ok = bool(myfixit.get("present", False))
    gsmarena_ok = bool(gsmarena.get("present", False))

    myfixit_badge = dbc.Badge("FOUND" if myfixit_ok else "MISSING", color="success" if myfixit_ok else "warning")
    gsmarena_badge = dbc.Badge("FOUND" if gsmarena_ok else "MISSING", color="success" if gsmarena_ok else "warning")

    items = [
        html.Li(
            [
                html.Strong("MyFixit: "),
                myfixit_badge,
                html.Span(f" · files: {myfixit.get('count', 0)} · source: {myfixit.get('source', 'n/a')}", className="ms-2"),
            ],
            className="mb-1",
        ),
        html.Li(
            [
                html.Strong("GSMArena: "),
                gsmarena_badge,
                html.Span(f" · source: {gsmarena.get('source', 'n/a')}", className="ms-2"),
            ],
            className="mb-1",
        ),
    ]

    if not gsmarena_ok:
        items.append(
            html.Li(
                [
                    html.Strong("Manual fallback: "),
                    "download the Kaggle CSV and place it at ",
                    html.Code("data/gsmarena/"),
                    " (expected filename ",
                    html.Code("gsmarena.csv"),
                    ").",
                ]
            )
        )

    return dbc.Card(
        dbc.CardBody(
            [
                html.H6("Data Status", className="mb-2"),
                html.Ul(items, className="small mb-0"),
            ]
        ),
        className="mb-3 shadow-sm",
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def build_layout(
    brands: list[str],
    categories: list[str] | None = None,
    year_min: int = 2020,
    year_max: int = 2024,
    price_min: float = 0.0,
    price_max: float = 2000.0,
    store_data: dict[str, Any] | None = None,
    using_sample_data: bool = False,
    data_status: dict[str, Any] | None = None,
) -> html.Div:
    categories = categories or []
    store_data = store_data or {}

    stores = [dcc.Store(id=key, data=val) for key, val in store_data.items()]

    error_banner = dbc.Alert(
        [
            html.Strong("Running with sample data. "),
            "Real datasets were not found. Drop MyFixit JSONL files into ",
            html.Code("data/myfixit/"),
            " and a GSMArena CSV into ",
            html.Code("data/gsmarena/"),
            ", then restart the app.",
        ],
        id="error-banner",
        color="warning",
        is_open=using_sample_data,
        dismissable=True,
        className="mt-2",
    )

    missing_gsmarena_banner = dbc.Alert(
        [
            html.Strong("GSMArena dataset not found. "),
            "Run ",
            html.Code("python scripts/get_data.py"),
            " with Kaggle credentials configured, or manually place a CSV in ",
            html.Code("data/gsmarena/"),
            ".",
        ],
        color="info",
        is_open=not bool((data_status or {}).get("gsmarena", {}).get("present", False)),
        className="mt-2",
    )

    header = dbc.Row(
        dbc.Col(
            [
                html.H2("Competitive Teardown Analyst", className="mb-0 fw-bold"),
                html.P(
                    "PLM Intelligence · Teardown Complexity Index · Competitive Market Explorer",
                    className="text-muted small mb-0",
                ),
            ]
        ),
        className="py-3 border-bottom mb-3",
    )

    tabs = dbc.Tabs(
        [
            _tab_executive(),
            _tab_complexity(categories),
            _tab_market(brands, year_min, year_max, price_min, price_max),
        ],
        id="main-tabs",
        active_tab="tab-executive",
    )

    return html.Div(
        [
            *stores,
            dbc.Container(
                [header, error_banner, missing_gsmarena_banner, _data_status_widget(data_status), tabs, _about_section()],
                fluid=True,
            ),
        ]
    )
