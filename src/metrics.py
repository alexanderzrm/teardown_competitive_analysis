"""
Metrics calculations for teardown analysis
Computes complexity indices, repairability proxies, and aggregations
"""

import numpy as np
from typing import List, Dict, Optional, Tuple
from collections import Counter
from .models import Device, TeardownProcedure, MetricsSnapshot


class MetricsCalculator:
    """Computes teardown and competitive metrics"""
    
    def __init__(self, devices: Dict[str, Device], teardowns: Dict[str, TeardownProcedure]):
        self.devices = devices
        self.teardowns = teardowns
        self.metrics_cache: Dict[str, MetricsSnapshot] = {}
    
    def calculate_teardown_complexity_index(
        self,
        teardown: TeardownProcedure,
        min_steps: int = 2,
        max_steps: int = 50
    ) -> float:
        """
        Calculate normalized teardown complexity index (0-100)
        
        Formula:
        - Total steps (40%)
        - Unique tools (30%)
        - Unique parts (20%)
        - Avg tools per step (10%)
        
        Normalized to 0-100 scale
        """
        if not teardown.steps:
            return 0.0
        
        # Components
        steps_count = len(teardown.steps)
        tools_count = len(teardown.unique_tools)
        parts_count = len(teardown.unique_parts)
        avg_tools_per_step = tools_count / steps_count if steps_count > 0 else 0
        
        # Normalize each component to 0-100 using typical ranges
        steps_score = min(100, (steps_count / max_steps) * 100) if max_steps > 0 else 0
        tools_score = min(100, (tools_count / 20) * 100)  # Assume max ~20 tools typical
        parts_score = min(100, (parts_count / 50) * 100)  # Assume max ~50 parts typical
        avg_tools_score = min(100, (avg_tools_per_step / 3) * 100)  # Assume max ~3 tools/step
        
        # Weighted average
        complexity_index = (
            steps_score * 0.40 +
            tools_score * 0.30 +
            parts_score * 0.20 +
            avg_tools_score * 0.10
        )
        
        return max(0.0, min(100.0, complexity_index))
    
    def get_common_tools(self, teardowns: List[TeardownProcedure], top_n: int = 10) -> List[Tuple[str, int]]:
        """Get most common tools across teardowns"""
        tool_counts = Counter()
        for teardown in teardowns:
            tool_counts.update(teardown.unique_tools)
        return tool_counts.most_common(top_n)
    
    def get_common_verbs(self, teardowns: List[TeardownProcedure], top_n: int = 10) -> List[Tuple[str, int]]:
        """Get most common actions/verbs across teardowns"""
        verb_counts = Counter()
        for teardown in teardowns:
            verb_counts.update(teardown.all_verbs)
        return verb_counts.most_common(top_n)
    
    def calculate_device_metrics(self, device_id: str) -> Optional[MetricsSnapshot]:
        """Calculate aggregated metrics for a device from all its teardowns"""
        if device_id in self.metrics_cache:
            return self.metrics_cache[device_id]
        
        # Get all teardowns for this device
        teardowns_for_device = [
            t for t in self.teardowns.values()
            if t.device_id == device_id
        ]
        
        if not teardowns_for_device:
            return None
        
        # Calculate aggregate metrics
        complexity_scores = [
            self.calculate_teardown_complexity_index(t)
            for t in teardowns_for_device
        ]
        avg_complexity = np.mean(complexity_scores) if complexity_scores else 0.0
        
        step_counts = [len(t.steps) for t in teardowns_for_device]
        avg_steps = np.mean(step_counts) if step_counts else 0.0
        
        # Aggregate tools and parts
        all_tools = set()
        all_parts = set()
        for teardown in teardowns_for_device:
            all_tools.update(teardown.unique_tools)
            all_parts.update(teardown.unique_parts)
        
        metrics = MetricsSnapshot(
            device_id=device_id,
            teardown_complexity_index=float(avg_complexity),
            avg_steps=float(avg_steps),
            unique_tools_count=len(all_tools),
            unique_parts_count=len(all_parts),
            common_tools=[tool for tool, _ in self.get_common_tools(teardowns_for_device, top_n=5)],
            common_verbs=[verb for verb, _ in self.get_common_verbs(teardowns_for_device, top_n=5)],
            data_sources=[t.source for t in teardowns_for_device]
        )
        
        self.metrics_cache[device_id] = metrics
        return metrics
    
    def get_category_overview(self, category: str) -> Dict:
        """Get overview metrics for all devices in a category"""
        devices_in_category = [
            d for d in self.devices.values()
            if d.category.lower() == category.lower()
        ]
        
        complexity_scores = []
        device_metrics = {}
        
        for device in devices_in_category:
            metrics = self.calculate_device_metrics(device.id)
            if metrics:
                complexity_scores.append(metrics.teardown_complexity_index)
                device_metrics[device.id] = metrics
        
        return {
            'category': category,
            'device_count': len(devices_in_category),
            'avg_complexity': float(np.mean(complexity_scores)) if complexity_scores else 0.0,
            'min_complexity': float(np.min(complexity_scores)) if complexity_scores else 0.0,
            'max_complexity': float(np.max(complexity_scores)) if complexity_scores else 0.0,
            'device_metrics': device_metrics
        }
    
    def compute_repairability_proxy(self, complexity_index: float) -> float:
        """
        Compute repairability proxy as inverse of complexity
        
        Repairability = 100 - Complexity
        This is a data-driven proxy for right-to-repair sentiment
        """
        return max(0.0, 100.0 - complexity_index)
    
    def segment_by_price_and_specs(self, margin: float = 0.5) -> Dict[str, List[Device]]:
        """
        Segment devices by price-to-spec ratio
        
        Creates segments: Budget, Mid-Range, Premium, Ultra-Premium
        """
        device_list = list(self.devices.values())
        if not device_list:
            return {}
        
        prices = [d.price_usd for d in device_list if d.price_usd]
        if not prices:
            return {}
        
        mean_price = np.mean(prices)
        std_price = np.std(prices)
        
        segments = {
            'budget': [],
            'mid_range': [],
            'premium': [],
            'ultra_premium': []
        }
        
        for device in device_list:
            if not device.price_usd:
                continue
            
            z_score = (device.price_usd - mean_price) / (std_price + 1e-5)
            
            if z_score < -margin:
                segments['budget'].append(device)
            elif -margin <= z_score < margin * 0.5:
                segments['mid_range'].append(device)
            elif margin * 0.5 <= z_score < margin:
                segments['premium'].append(device)
            else:
                segments['ultra_premium'].append(device)
        
        return {k: v for k, v in segments.items() if v}
    
    def get_all_metrics_summary(self) -> Dict:
        """Get summary of all calculated metrics"""
        summary = {
            'total_devices': len(self.devices),
            'total_teardowns': len(self.teardowns),
            'categories': {},
            'device_metrics': {}
        }
        
        # By category
        categories = set(d.category for d in self.devices.values())
        for category in categories:
            summary['categories'][category] = self.get_category_overview(category)
        
        # Device-level metrics
        for device_id in self.devices.keys():
            metrics = self.calculate_device_metrics(device_id)
            if metrics:
                summary['device_metrics'][device_id] = metrics.to_dict()
        
        return summary
