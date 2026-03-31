# Competitive Analysis Engineer Demo - Phase 2

Local, offline-first teardown + market normalization pipeline with Dash visualization.

## Structure

- app.py
- src/
  - config.py
  - data/
    - myfixit_loader.py
    - gsmarena_loader.py
    - cache.py
    - normalize.py
  - metrics/
    - complexity.py
  - viz/
    - charts.py
    - layout.py
    - callbacks.py
  - export/
    - ppt_pack.py
    - excel_pack.py
- data/
  - myfixit/       # Put real MyFixit JSONL files here
  - gsmarena/      # Put real GSMArena CSV here
- sample_data/
  - gsmarena_tiny.csv
  - myfixit_tiny.jsonl
- schemas/
  - plm_schema.md
- exports/
  - normalized/
    - device_table.csv
    - procedure_steps_table.csv
    - toolbox_table.csv
    - derived_metrics_table.csv

## Quick Start

```bash
python -m venv .venv
# Windows CMD
.venv\Scripts\activate
pip install -r requirements.txt
python scripts/get_data.py
python app.py
```

Open http://127.0.0.1:8050

## Phase 2 Implemented

### MyFixit ingestion

- Reads one or many JSONL files (one JSON object per line).
- Priority order:
  1. `data/myfixit/*.jsonl`
  2. Fallback to `sample_data/myfixit_tiny.jsonl`
- Extracted analytics fields:
  - title
  - category and ancestors
  - guide_url
  - toolbox_tools
  - steps list with:
    - order
    - text_raw
    - images
    - tools_annotated / tools_extracted
    - word_level_parts_clean
    - removal_verbs
- Provides normalized teardown step table via `to_teardown_procedure_table()` with derived columns:
  - num_tools_step
  - num_parts_step
  - has_images
  - verbs_count

### GSMArena ingestion

- Reads CSV from:
  1. `data/gsmarena/*.csv`
  2. Fallback to `sample_data/gsmarena_tiny.csv`
- Normalizes to standardized device table keys:
  - device_id
  - brand
  - model
  - category
  - release_year
  - price_usd
  - price_bucket
  - chipset
  - ram_gb
  - storage_gb

### Schema mapping output (CSV)

Produced on each app startup under `exports/normalized/`:

1. `device_table.csv`
2. `procedure_steps_table.csv`
3. `toolbox_table.csv`
4. `derived_metrics_table.csv`

## Data Acquisition

Use the acquisition script to populate local datasets once, then run the app fully offline.

```bash
python scripts/get_data.py
```

What the script does:

1. MyFixit acquisition:
  - Clones or updates `https://github.com/rub-ksv/MyFixit-Dataset` into `data/_sources/myfixit_repo/`.
  - Copies/normalizes JSON files from `data/_sources/myfixit_repo/jsons/` into JSONL files under `data/myfixit/`.
  - Optional: runs upstream `search.py` args for subset generation and stores artifacts under `data/myfixit/subsets/`.

2. GSMArena acquisition (Kaggle, preferred):
  - Dataset: `https://www.kaggle.com/datasets/msainani/gsmarena-mobile-devices` (CC0).
  - If Kaggle credentials are available (`KAGGLE_USERNAME`/`KAGGLE_KEY` or `~/.kaggle/kaggle.json`) and CLI is installed, downloads/unzips into `data/_sources/gsmarena_kaggle/`.
  - Copies one CSV into `data/gsmarena/gsmarena.csv`.

### Manual fallback when Kaggle credentials are missing

If credentials/CLI are missing, the script prints instructions and exits without scraping.

1. Download the dataset CSV manually from:
  - `https://www.kaggle.com/datasets/msainani/gsmarena-mobile-devices`
2. Put the CSV into:
  - `data/gsmarena/`
3. Optional: rename to `gsmarena.csv`.

The app also shows an in-UI Data Status widget and a GSMArena banner when manual placement is still needed.

## Important Constraints

- No scraping implemented.
- No internet required at runtime after data is acquired.
- If real datasets are missing, app still runs with `sample_data` fallback.

## Logging

Basic logging is configured in `src/config.py` and shows:
- Data source used (real vs fallback)
- Rows/guides loaded
- Paths of generated normalized CSV files
