# PLM-Ready Competitive Teardown Schema

## Entities

### Device
- device_id (string, PK)
- brand (string)
- model (string)
- category (string)
- year (int)
- price_usd (float)
- ram_gb (float)
- storage_gb (float)

### TeardownProcedure
- guide_id (string, PK)
- device_id (string, FK -> Device.device_id)
- title (string)
- total_steps (int)
- unique_tools (int)
- unique_parts (int)

### TeardownStep
- guide_id (string, FK -> TeardownProcedure.guide_id)
- device_id (string, FK -> Device.device_id)
- step_num (int)
- text (string)
- tools (array<string>)
- parts (array<string>)
- verbs (array<string>)

### ComparisonMetric
- device_id (string, FK -> Device.device_id)
- complexity_index (float 0..100)
- avg_tools_per_step (float)

### ExportPack
- export_id (string)
- created_at (datetime)
- ppt_path (string)
- excel_path (string)
