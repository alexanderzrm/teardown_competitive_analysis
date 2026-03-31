"""
Visualization utilities for Dash app
Creates Plotly figures for various analysis views
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np
from typing import List, Dict, Optional, Tuple
from collections import Counter


class VizManager:
    """Creates Plotly figures for competitive analysis"""
    
    # Color palette
    COLORS = {
        'primary': '#1f77b4',
        'secondary': '#ff7f0e',
        'success': '#2ca02c',
        'danger': '#d62728',
        'warning': '#ff9800',
        'info': '#17a2b8',
        'light': '#f8f9fa',
        'dark': '#343a40'
    }
    
    @staticmethod
    def create_market_scatter(df: pd.DataFrame, x_col: str, y_col: str, 
                            size_col: Optional[str] = None,
                            color_col: Optional[str] = None,
                            hover_data: Optional[List[str]] = None) -> go.Figure:
        """Create scatter plot for market positioning"""
        if hover_data is None:
            hover_data = []
        
        fig = px.scatter(
            df,
            x=x_col,
            y=y_col,
            size=size_col,
            color=color_col,
            hover_name='model' if 'model' in df.columns else None,
            hover_data=hover_data,
            title=f"{y_col} vs {x_col}",
            labels={x_col: x_col.replace('_', ' ').title(),
                    y_col: y_col.replace('_', ' ').title()}
        )
        
        fig.update_layout(
            hovermode='closest',
            height=500,
            template='plotly_white',
            font=dict(size=11),
            margin=dict(l=50, r=50, t=80, b=50)
        )
        
        return fig
    
    @staticmethod
    def create_complexity_bar_chart(devices_data: Dict[str, Dict], 
                                   metric_key: str = 'teardown_complexity_index') -> go.Figure:
        """Create bar chart of complexity by device"""
        device_names = []
        complexity_scores = []
        colors_list = []
        
        for device_id, metrics in devices_data.items():
            device_names.append(device_id.replace('-', ' ').title())
            score = metrics.get(metric_key, 0)
            complexity_scores.append(score)
            # Color gradient
            if score < 30:
                colors_list.append(VizManager.COLORS['success'])
            elif score < 60:
                colors_list.append(VizManager.COLORS['warning'])
            else:
                colors_list.append(VizManager.COLORS['danger'])
        
        fig = go.Figure(data=[
            go.Bar(
                x=device_names,
                y=complexity_scores,
                marker=dict(color=colors_list),
                text=complexity_scores,
                textposition='outside',
                hovertemplate='<b>%{x}</b><br>Complexity: %{y:.1f}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title='Teardown Complexity Index by Device',
            xaxis_title='Device',
            yaxis_title='Complexity Score (0-100)',
            height=400,
            template='plotly_white',
            showlegend=False,
            margin=dict(l=50, r=50, t=80, b=100),
            xaxis_tickangle=-45
        )
        
        return fig
    
    @staticmethod
    def create_tools_histogram(tools_data: List[Tuple[str, int]]) -> go.Figure:
        """Create histogram of tool frequency"""
        if not tools_data:
            tools_data = [("No data", 0)]
        
        tools, counts = zip(*tools_data)
        
        fig = go.Figure(data=[
            go.Bar(
                y=list(tools),
                x=list(counts),
                orientation='h',
                marker=dict(color=VizManager.COLORS['info']),
                text=list(counts),
                textposition='outside',
                hovertemplate='<b>%{y}</b><br>Count: %{x}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title='Most Common Tools in Teardowns',
            xaxis_title='Frequency',
            yaxis_title='Tool',
            height=400,
            template='plotly_white',
            showlegend=False,
            margin=dict(l=150, r=50, t=80, b=50)
        )
        
        return fig
    
    @staticmethod
    def create_spec_comparison_heatmap(df: pd.DataFrame, columns: List[str]) -> go.Figure:
        """Create heatmap of device specs"""
        if not columns:
            columns = [col for col in df.columns if col not in ['device_id', 'brand', 'model', 'category']]
        
        # Normalize for heatmap
        df_norm = df[columns].copy()
        for col in df_norm.columns:
            if pd.api.types.is_numeric_dtype(df_norm[col]):
                col_min = df_norm[col].min()
                col_max = df_norm[col].max()
                if col_max > col_min:
                    df_norm[col] = (df_norm[col] - col_min) / (col_max - col_min)
        
        fig = go.Figure(data=go.Heatmap(
            z=df_norm.values,
            x=df_norm.columns,
            y=df[['brand', 'model']].apply(lambda r: f"{r['brand']} {r['model']}", axis=1).values,
            colorscale='Viridis',
            hovertemplate='<b>%{y}</b><br>%{x}: %{z:.2f}<extra></extra>'
        ))
        
        fig.update_layout(
            title='Device Specifications Heatmap (Normalized)',
            height=400,
            template='plotly_white',
            margin=dict(l=150, r=50, t=80, b=50)
        )
        
        return fig
    
    @staticmethod
    def create_steps_distribution(steps_data: List[int]) -> go.Figure:
        """Create histogram of teardown step counts"""
        if not steps_data:
            steps_data = [0]
        
        fig = go.Figure(data=[
            go.Histogram(
                x=steps_data,
                nbinsx=15,
                marker=dict(color=VizManager.COLORS['secondary']),
                hovertemplate='Steps: %{x}<br>Count: %{y}<extra></extra>'
            )
        ])
        
        fig.update_layout(
            title='Distribution of Teardown Step Counts',
            xaxis_title='Number of Steps',
            yaxis_title='Frequency',
            height=400,
            template='plotly_white',
            showlegend=False,
            margin=dict(l=50, r=50, t=80, b=50)
        )
        
        return fig
    
    @staticmethod
    def create_category_summary_card(category: str, overview: Dict) -> Dict:
        """Create summary statistics for a category"""
        return {
            'category': category,
            'device_count': overview.get('device_count', 0),
            'avg_complexity': overview.get('avg_complexity', 0),
            'min_complexity': overview.get('min_complexity', 0),
            'max_complexity': overview.get('max_complexity', 0),
        }
