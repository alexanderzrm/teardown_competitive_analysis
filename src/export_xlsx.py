"""
XLSX Export module
Generates Excel workbooks with detailed analysis data
"""

import pandas as pd
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows


class XLSXExporter:
    """Generates XLSX benchmark reports"""
    
    def __init__(self, output_dir: str = None):
        self.output_dir = Path(output_dir) if output_dir else Path.cwd()
        self.output_dir.mkdir(exist_ok=True)
    
    def create_styled_sheet(self, workbook, sheet_name: str, dataframe: pd.DataFrame) -> None:
        """Add a styled dataframe to a workbook"""
        ws = workbook.create_sheet(sheet_name)
        
        # Write dataframe
        for r_idx, row in enumerate(dataframe_to_rows(dataframe, index=False, header=True), 1):
            for c_idx, value in enumerate(row, 1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)
                
                # Style header row
                if r_idx == 1:
                    cell.font = Font(bold=True, color="FFFFFF")
                    cell.fill = PatternFill(start_color="1F77B4", end_color="1F77B4", fill_type="solid")
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
                
                # Add borders
                thin_border = Border(
                    left=Side(style='thin'),
                    right=Side(style='thin'),
                    top=Side(style='thin'),
                    bottom=Side(style='thin')
                )
                cell.border = thin_border
        
        # Auto-adjust column widths
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width
        
        # Freeze header row
        ws.freeze_panes = "A2"
    
    def generate_benchmark_workbook(
        self,
        devices_df: pd.DataFrame,
        teardowns_df: pd.DataFrame,
        metrics_df: pd.DataFrame,
        market_df: Optional[pd.DataFrame] = None,
        comparison_df: Optional[pd.DataFrame] = None
    ) -> Path:
        """
        Generate comprehensive XLSX workbook with multiple sheets
        
        Args:
            devices_df: Device information
            teardowns_df: Teardown procedures
            metrics_df: Calculated metrics
            market_df: Market/spec data
            comparison_df: Comparison analysis
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"CompetitiveBenchmark_{timestamp}.xlsx"
        filepath = self.output_dir / filename
        
        # Create workbook
        wb = Workbook()
        wb.remove(wb.active)  # Remove default sheet
        
        # Sheet 1: Device Inventory
        if not devices_df.empty:
            self.create_styled_sheet(wb, "Devices", devices_df)
        
        # Sheet 2: Teardown Data
        if not teardowns_df.empty:
            self.create_styled_sheet(wb, "Teardowns", teardowns_df)
        
        # Sheet 3: Metrics Summary
        if not metrics_df.empty:
            self.create_styled_sheet(wb, "Metrics", metrics_df)
        
        # Sheet 4: Market Analysis
        if market_df is not None and not market_df.empty:
            self.create_styled_sheet(wb, "Market", market_df)
        
        # Sheet 5: Comparison
        if comparison_df is not None and not comparison_df.empty:
            self.create_styled_sheet(wb, "Comparison", comparison_df)
        
        # Sheet 6: Summary
        self._add_summary_sheet(wb)
        
        wb.save(str(filepath))
        return filepath
    
    def _add_summary_sheet(self, workbook) -> None:
        """Add a summary/intro sheet"""
        ws = workbook.create_sheet("Summary", 0)
        
        summary_data = [
            ["COMPETITIVE BENCHMARK PACK", ""],
            ["", ""],
            ["Generated:", datetime.now().strftime("%B %d, %Y at %H:%M:%S")],
            ["", ""],
            ["Report Contents:", ""],
            ["Tab: Devices", "Device inventory with specs"],
            ["Tab: Teardowns", "Complete teardown procedures"],
            ["Tab: Metrics", "Calculated complexity and comparison metrics"],
            ["Tab: Market", "Market positioning and pricing data"],
            ["Tab: Comparison", "Cross-device analysis"],
            ["", ""],
            ["Data Sources:", ""],
            ["- MyFixit Dataset", "Public repair manual repository"],
            ["- iFixit", "Licensed CC BY-NC-SA (attribution included)"],
            ["- GSMArena", "Public device specifications"],
            ["", ""],
            ["Licensing Note:", ""],
            ["iFixit content is CC BY-NC-SA and explicitly disallows", ""],
            ["AI model training. This project is analytics/reporting only.", ""],
            ["Full attribution in README.", ""],
        ]
        
        for row_idx, row_data in enumerate(summary_data, 1):
            for col_idx, value in enumerate(row_data, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                
                if row_idx == 1:
                    cell.font = Font(size=16, bold=True, color="FFFFFF")
                    cell.fill = PatternFill(start_color="1F77B4", end_color="1F77B4", fill_type="solid")
                elif ":" in str(value) and col_idx == 1:
                    cell.font = Font(bold=True)
                
                cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        
        ws.column_dimensions["A"].width = 50
        ws.column_dimensions["B"].width = 40
    
    @staticmethod
    def devices_to_dataframe(devices: Dict) -> pd.DataFrame:
        """Convert device dict to DataFrame"""
        records = []
        for device_id, device_obj in devices.items():
            record = {
                'ID': device_id,
                'Name': device_obj.name,
                'Brand': device_obj.brand,
                'Category': device_obj.category,
                'Release Year': device_obj.release_year,
                'Price (USD)': device_obj.price_usd,
            }
            
            if device_obj.specifications:
                specs = device_obj.specifications
                record.update({
                    'Processor': specs.processor,
                    'RAM (GB)': specs.ram_gb,
                    'Storage (GB)': specs.storage_gb,
                    'Screen Size': specs.screen_size_inches,
                    'Resolution': specs.resolution,
                    'Battery (mAh)': specs.battery_mah,
                    'Weight (g)': specs.weight_g,
                })
            
            records.append(record)
        
        return pd.DataFrame(records)
    
    @staticmethod
    def teardowns_to_dataframe(teardowns: Dict) -> pd.DataFrame:
        """Convert teardowns dict to DataFrame"""
        records = []
        for td_id, td_obj in teardowns.items():
            record = {
                'Teardown ID': td_id,
                'Device ID': td_obj.device_id,
                'Source': td_obj.source,
                'Title': td_obj.title,
                'URL': td_obj.url,
                'Total Steps': td_obj.total_steps,
                'Unique Tools': len(td_obj.unique_tools),
                'Unique Parts': len(td_obj.unique_parts),
                'Tools': '; '.join(sorted(td_obj.unique_tools)),
                'Verbs': '; '.join(sorted(td_obj.all_verbs)),
            }
            records.append(record)
        
        return pd.DataFrame(records)
    
    @staticmethod
    def metrics_to_dataframe(metrics_summary: Dict) -> pd.DataFrame:
        """Convert metrics to DataFrame"""
        records = []
        device_metrics = metrics_summary.get('device_metrics', {})
        
        for device_id, metrics_dict in device_metrics.items():
            record = {
                'Device ID': device_id,
                'Complexity Index': round(metrics_dict.get('teardown_complexity_index', 0), 2),
                'Avg Steps': round(metrics_dict.get('avg_steps', 0), 1),
                'Unique Tools': metrics_dict.get('unique_tools_count', 0),
                'Unique Parts': metrics_dict.get('unique_parts_count', 0),
                'Top Tools': '; '.join(metrics_dict.get('common_tools', [])),
                'Top Verbs': '; '.join(metrics_dict.get('common_verbs', [])),
            }
            records.append(record)
        
        return pd.DataFrame(records)
