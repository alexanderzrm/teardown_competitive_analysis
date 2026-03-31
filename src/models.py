"""
Data model classes for Competitive Teardown Analysis
Implements the PLM-ready schema
"""

from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional, Any
from datetime import datetime
import json


@dataclass
class Specifications:
    """Device specifications container"""
    processor: Optional[str] = None
    ram_gb: Optional[float] = None
    storage_gb: Optional[float] = None
    screen_size_inches: Optional[float] = None
    resolution: Optional[str] = None
    battery_mah: Optional[int] = None
    weight_g: Optional[float] = None
    
    def to_dict(self):
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class Device:
    """A consumer electronics device"""
    id: str
    name: str
    brand: str
    category: str  # e.g., "Smartphone", "Laptop"
    release_year: int
    price_usd: Optional[float] = None
    specifications: Optional[Specifications] = None
    
    def to_dict(self):
        data = asdict(self)
        if self.specifications:
            data['specifications'] = self.specifications.to_dict()
        return data


@dataclass
class TeardownStep:
    """A single step in a teardown procedure"""
    step_num: int
    description: str
    tools: List[str] = field(default_factory=list)
    parts: List[str] = field(default_factory=list)
    verbs: List[str] = field(default_factory=list)
    
    def to_dict(self):
        return asdict(self)


@dataclass
class TeardownProcedure:
    """A documented teardown sequence"""
    id: str
    device_id: str
    source: str  # "MyFixit" or "iFixit"
    title: str
    url: Optional[str] = None
    steps: List[TeardownStep] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def total_steps(self) -> int:
        return len(self.steps)
    
    @property
    def unique_tools(self) -> set:
        tools = set()
        for step in self.steps:
            tools.update(step.tools)
        return tools
    
    @property
    def unique_parts(self) -> set:
        parts = set()
        for step in self.steps:
            parts.update(step.parts)
        return parts
    
    @property
    def all_verbs(self) -> set:
        verbs = set()
        for step in self.steps:
            verbs.update(step.verbs)
        return verbs
    
    def to_dict(self):
        data = asdict(self)
        data['steps'] = [step.to_dict() for step in self.steps]
        return data


@dataclass
class MetricsSnapshot:
    """Aggregated teardown metrics for a device"""
    device_id: str
    teardown_complexity_index: float  # 0-100
    avg_steps: float
    unique_tools_count: int
    unique_parts_count: int
    common_tools: List[str] = field(default_factory=list)
    common_verbs: List[str] = field(default_factory=list)
    data_sources: List[str] = field(default_factory=list)  # What sourced this
    
    def to_dict(self):
        return asdict(self)


@dataclass
class ComparisonSet:
    """Competitive comparison across devices"""
    id: str
    category: str
    devices: List[str]  # device IDs
    metrics: Dict[str, Any] = field(default_factory=dict)
    created_at: Optional[str] = None
    
    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self):
        return asdict(self)


@dataclass
class ExportPack:
    """Generated benchmark report package"""
    id: str
    created_at: str
    devices_included: List[str]
    pptx_path: Optional[str] = None
    xlsx_path: Optional[str] = None
    summary_stats: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self):
        return asdict(self)
