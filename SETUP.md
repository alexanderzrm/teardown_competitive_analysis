# Setup & Run Guide

Complete guide to setting up and running the Competitive Teardown Analysis Demo.

## Prerequisites

- **Python 3.8+** installed (tested with 3.13.x)
- **Windows, macOS, or Linux**
- ~500MB disk space (for dependencies)
- Internet connection (for initial dependency download only - app works offline after that)

## Installation Steps

### 1. Navigate to Project

```bash
cd c:\Users\nalex\OneDrive\Documentos\PhD\VSprojects\teardown_demo
# or your project path
```

### 2. Create Virtual Environment

```bash
# Windows
python -m venv .venv

# macOS/Linux
python3 -m venv .venv
```

### 3. Activate Virtual Environment

**Windows (PowerShell):**
```powershell
# May need to set execution policy first:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

.venv\Scripts\Activate
```

**Windows (Command Prompt):**
```cmd
.venv\Scripts\activate.bat
```

**macOS/Linux:**
```bash
source .venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

**If using the tool-assisted setup:**
```bash
# If configure_python_environment was used:
# Dependencies auto-installed with:
install_python_packages [list of packages]
```

### 5. Run the Application

```bash
python app.py
```

Expected output:
```
WARNING in werkzeug: Address already in use 127.0.0.1:8050, retrying with a new address
Running on http://127.0.0.1:8050
```

### 6. Open in Browser

Navigate to: **http://localhost:8050**

You should see the Competitive Teardown Analysis dashboard with 4 tabs.

## Verifying Installation

### Check Data Loads

```bash
python -c "from src.data_ingestion import DataIngestionManager; mgr = DataIngestionManager('./data'); d,t=mgr.load_all(); print(f'✓ {len(d)} devices, {len(t)} teardowns loaded')"
```

Expected: `✓ 7 devices, 5 teardowns loaded`

### Check Key Packages

```bash
python -c "import dash; import pandas; import plotly; print('✓ All packages OK')"
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: dash` | Re-run: `pip install -r requirements.txt` |
| Port 8050 already in use | Either: (a) Kill other process, or (b) Modify last line of `app.py`: `app.run_server(port=8051)` |
| `ExecutionPolicy` error (Windows PowerShell) | Run: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` |
| Data not loading | Verify files exist: `ls data/sample_data/` or `dir data\sample_data\` |
| Import errors | Activate venv, then verify: `python -c "import sys; print(sys.executable)"` shows `.venv` path |

## Project Testing Checklist

✅ All 4 tabs load without errors
✅ Tab 1 (Executive Overview) shows stats cards and charts
✅ Tab 2 (Teardown Explorer) displays device complexity bars
✅ Tab 3 (Market Explorer) shows price/spec scatter plots
✅ Tab 4 (Export) export buttons generate files
✅ Sample data (7 devices, 5 teardowns) loads correctly
✅ PPTX export creates 6-slide presentation
✅ XLSX export creates multi-sheet workbook

## Next Steps

1. **Explore the data**: Click through each tab, change filters
2. **Export reports**: Use "Export & Reports" tab to generate PPTX and XLSX
3. **Extend with real data**: See README.md for adding MyFixit, iFixit, GSMArena data
4. **Customize metrics**: Edit `src/metrics.py` to add new calculations
5. **Integrate with PLM**: Use normalized data schema in `schema/data_model.yaml`

## Development Notes

### Running in Debug Mode

The app already runs in debug mode (hot-reload on file changes):
```bash
python app.py
# Changes to Python files auto-reload the browser
```

### Adding New Features

**New visualization:**
```python
# Add to src/viz.py
def create_my_chart(...): 
    return go.Figure(...)

# Use in app.py callback:
@callback(Output(...), Input(...))
def update_my_chart(...):
    fig = VizManager.create_my_chart(...)
    return fig
```

**New export format:**
```python
# Create src/export_format.py
class FormatExporter:
    def generate_format(self, ...):
        ...
        return filepath

# Call from app.py button callback
```

## File Locations

- **App code**: `app.py`
- **Core modules**: `src/*.py`
- **Data schema**: `schema/data_model.yaml`
- **Sample data**: `data/sample_data/*.json`, `*.csv`
- **Generated exports**: `exports/` (created on first export)
- **Requirements**: `requirements.txt`
- **Documentation**: `README.md`, `SETUP.md` (this file)

## Performance Notes

- Sample dataset (7 devices, 5 teardowns): loads in <1 second
- Charts render in <500ms
- PPTX generation: ~2-3 seconds
- XLSX generation: <1 second
- All operations are deterministic (fixed random seeds)

## Licensing & Attribution

⚠️ **Important**: This project includes iFixit content (CC BY-NC-SA). See README.md for full licensing details.

---

**Need help?** Check README.md troubleshooting section or review code comments in `src/` modules.
