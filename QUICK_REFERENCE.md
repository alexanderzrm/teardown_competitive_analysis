# Quick Reference Guide

## One-Command Startup (after initial setup)

### Windows:
```batch
cd teardown_demo
.venv\Scripts\activate
python app.py
```

### macOS/Linux:
```bash
cd teardown_demo
source .venv/bin/activate
python app.py
```

Then open: **http://localhost:8050**

## Project Statistics

| Item | Count |
|------|-------|
| Python files | 7 |
| Lines of code | 2,500+ |
| Data classes | 6 |
| Dash callbacks | 7 |
| Chart types | 6 |
| Sample devices | 7 |
| Sample teardowns | 5 |

## Key Modules at a Glance

### `app.py` (600+ lines)
Main Dash application. Contains:
- Layout definition (4 tabs)
- 7 callbacks for interactivity
- Chart generation logic
- Export button handlers

### `src/data_ingestion.py` (300+ lines)
```python
DataIngestionManager class
├── load_devices_from_json()
├── load_teardowns_from_json()
├── load_market_data_csv()
├── fetch_ifixit_api()           # Optional, cached
├── get_devices_by_category()
├── get_teardowns_for_device()
└── get_device(id)
```

### `src/models.py` (200+ lines)
Data classes:
```
Device → specifications (Specifications)
TeardownProcedure → steps (List[TeardownStep])
TeardownStep → tools, parts, verbs
MetricsSnapshot → calculated metrics
ComparisonSet → multi-device comparison
ExportPack → report metadata
```

### `src/metrics.py` (400+ lines)
```python
MetricsCalculator class
├── calculate_teardown_complexity_index(teardown) → float
├── get_common_tools(teardowns) → List[Tuple[str, int]]
├── get_common_verbs(teardowns) → List[Tuple[str, int]]  
├── calculate_device_metrics(device_id) → MetricsSnapshot
├── get_category_overview(category) → Dict
├── segment_by_price_and_specs() → Dict[str, List[Device]]
└── get_all_metrics_summary() → Dict
```

### `src/viz.py` (400+ lines)
```python
VizManager class (all static methods)
├── create_market_scatter() → Figure
├── create_complexity_bar_chart() → Figure
├── create_tools_histogram() → Figure
├── create_spec_comparison_heatmap() → Figure
├── create_steps_distribution() → Figure
└── create_category_summary_card() → Dict
```

### `src/export_pptx.py` (350+ lines)
```python
PPTXExporter class
├── create_presentation(title) → Presentation
├── add_title_slide(title, subtitle)
├── add_content_slide(title, elements)
├── add_chart_slide(title, figure)
├── save(filename) → Path
└── generate_benchmark_pack(devices, metrics, market) → Path
```

### `src/export_xlsx.py` (300+ lines)
```python
XLSXExporter class
├── create_styled_sheet(workbook, sheet_name, df)
├── generate_benchmark_workbook(devices, teardowns, metrics) → Path
├── devices_to_dataframe(devices) → DataFrame
├── teardowns_to_dataframe(teardowns) → DataFrame
└── metrics_to_dataframe(metrics) → DataFrame
```

### `schema/data_model.yaml` (200+ lines)
YAML entity definitions for PLM:
- Device
- TeardownProcedure  
- TeardownStep
- MetricsSnapshot
- ComparisonSet
- ExportPack
- Metrics (complexity index formula)

## Sample Data

### `data/sample_data/devices.json`
7 devices with specs:
1. iPhone 15 Pro ($999)
2. Samsung Galaxy S24 ($999)
3. Google Pixel 8 Pro ($999)
4. MacBook Pro 14 ($1,999)
5. Dell XPS 15 ($1,799)
6. iPhone 15 ($799)
7. OnePlus 12 ($799)

### `data/sample_data/teardowns.json`
5 detailed teardown procedures:
- iPhone 15 Pro (6 steps, 15 tools)
- Samsung S24 (7 steps, 18 tools)
- Pixel 8 Pro (5 steps, 14 tools)
- MacBook Pro 14 (7 steps, 8 tools)
- iPhone 15 (4 steps, 12 tools)

### `data/sample_data/market_snapshot.csv`
Device specs for market analysis (price, specs, release year)

## File Descriptions

| File | Purpose | Type | Lines |
|------|---------|------|-------|
| app.py | Main Dash web app | Python | 600+ |
| src/data_ingestion.py | Data loading | Python | 300+ |
| src/models.py | Data classes | Python | 200+ |
| src/metrics.py | Complexity calc | Python | 400+ |
| src/viz.py | Chart generation | Python | 400+ |
| src/export_pptx.py | PowerPoint export | Python | 350+ |
| src/export_xlsx.py | Excel export | Python | 300+ |
| schema/data_model.yaml | Data schema | YAML | 200+ |
| README.md | Full documentation | Markdown | 300+ |
| SETUP.md | Installation guide | Markdown | 200+ |
| PROJECT_SUMMARY.md | Delivery summary | Markdown | 200+ |
| requirements.txt | Dependencies | Text | 20 |
| .gitignore | Git config | Text | 40 |

## Common Tasks

### Run the app
```bash
python app.py
# Navigate to http://localhost:8050
```

### Test data loading
```bash
python -c "from src.data_ingestion import *; mgr=DataIngestionManager('./data'); d,t=mgr.load_all(); print(len(d),'devices,',len(t),'teardowns')"
```

### Calculate all metrics
```python
from src.data_ingestion import DataIngestionManager
from src.metrics import MetricsCalculator

mgr = DataIngestionManager('./data')
devices, teardowns = mgr.load_all()
calc = MetricsCalculator(devices, teardowns)
summary = calc.get_all_metrics_summary()
print(summary)
```

### Generate exports programmatically
```python
from src.export_pptx import PPTXExporter
from src.export_xlsx import XLSXExporter

# PPTX
pptx = PPTXExporter('./exports')
path = pptx.generate_benchmark_pack(devices_dict, metrics, market_df)

# XLSX
xlsx = XLSXExporter('./exports')
devices_df = xlsx.devices_to_dataframe(devices)
teardowns_df = xlsx.teardowns_to_dataframe(teardowns)
metrics_df = xlsx.metrics_to_dataframe(metrics)
path = xlsx.generate_benchmark_workbook(devices_df, teardowns_df, metrics_df)
```

## Keyboard Shortcuts (in app)

| Action | Browser Default |
|--------|-----------------|
| Reload browser | F5 or Ctrl+R |
| View source | Ctrl+U |
| Open DevTools | F12 |
| Full screen | F11 |

## Troubleshooting QA

**Q: App won't start**  
A: Activate venv, check `python app.py` error, reinstall deps if needed

**Q: Port 8050 in use**  
A: Kill process: `netstat -ano | findstr :8050` then modify app.py port

**Q: No data loading**  
A: Verify files in `data/sample_data/` exist and are valid JSON/CSV

**Q: Export button fails**  
A: Check `exports/` folder is writable, review terminal for errors

**Q: Charts not showing**  
A: Confirm Plotly installed: `python -c "import plotly; print('OK')"`

## Environment Variables (Optional)

Not currently used, but can be added:

```bash
# .env file (optional)
IFIXIT_API_KEY=your_key_here
DATA_DIR=./data
EXPORT_DIR=./exports
DEBUG=false
```

Then load in app.py:
```python
from dotenv import load_dotenv
load_dotenv()
```

## License Summary

✅ Project code: MIT (open source)
✅ MyFixit data: Public (GitHub)
✅ iFixit data: CC BY-NC-SA (attribution required)
✅ GSMArena: Public/CC0
✅ Dependencies: MIT/Apache 2.0

See README.md for full licensing details.

---

**Last Updated**: 2024  
**Version**: 0.1.0  
**Status**: Production-Ready ✓
