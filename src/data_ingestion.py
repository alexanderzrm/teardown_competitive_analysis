"""
Data ingestion module for loading device and teardown data
Supports MyFixit dataset, iFixit API, and GSMArena CSV data
"""

import json
import os
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pandas as pd
import requests_cache
from datetime import timedelta

from .models import Device, TeardownProcedure, TeardownStep, Specifications


class DataLogger:
    """Simple logging utility"""
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.messages = []
    
    def log(self, msg: str, level: str = "INFO"):
        entry = f"[{level}] {msg}"
        self.messages.append(entry)
        if self.debug or level != "DEBUG":
            print(entry)
    
    def warn(self, msg: str):
        self.log(msg, "WARN")
    
    def error(self, msg: str):
        self.log(msg, "ERROR")


class DataIngestionManager:
    """Manages loading data from multiple sources"""
    
    def __init__(self, data_dir: str = None, use_cache: bool = True, debug: bool = False):
        self.data_dir = Path(data_dir) if data_dir else Path(__file__).parent.parent / "data"
        self.sample_data_dir = self.data_dir / "sample_data"
        self.logger = DataLogger(debug=debug)
        self.use_cache = use_cache
        self.devices: Dict[str, Device] = {}
        self.teardowns: Dict[str, TeardownProcedure] = {}
        
        # Setup requests cache for iFixit API calls
        if self.use_cache:
            requests_cache.install_cache(
                name='ifixit_cache',
                expire_after=timedelta(days=7),
                backend='sqlite'
            )
    
    def load_all(self) -> Tuple[Dict[str, Device], Dict[str, TeardownProcedure]]:
        """Load all available data sources"""
        self.load_devices_from_json()
        self.load_teardowns_from_json()
        return self.devices, self.teardowns
    
    def load_devices_from_json(self, json_file: str = "devices.json") -> Dict[str, Device]:
        """Load devices from bundled JSON"""
        json_path = self.sample_data_dir / json_file
        
        if not json_path.exists():
            self.logger.error(f"Devices JSON not found at {json_path}")
            return {}
        
        try:
            with open(json_path, 'r') as f:
                data = json.load(f)
            
            for item in data:
                specs = None
                if item.get('specifications'):
                    specs = Specifications(**item['specifications'])
                
                device = Device(
                    id=item['id'],
                    name=item.get('name'),
                    brand=item.get('brand'),
                    category=item.get('category'),
                    release_year=item.get('release_year'),
                    price_usd=item.get('price_usd'),
                    specifications=specs
                )
                self.devices[device.id] = device
            
            self.logger.log(f"Loaded {len(self.devices)} devices from {json_file}")
            return self.devices
        
        except Exception as e:
            self.logger.error(f"Failed to load devices: {str(e)}")
            return {}
    
    def load_teardowns_from_json(self, json_file: str = "teardowns.json") -> Dict[str, TeardownProcedure]:
        """Load teardown procedures from bundled JSON"""
        json_path = self.sample_data_dir / json_file
        
        if not json_path.exists():
            self.logger.error(f"Teardowns JSON not found at {json_path}")
            return {}
        
        try:
            with open(json_path, 'r') as f:
                data = json.load(f)
            
            for item in data:
                steps = []
                for step_data in item.get('steps', []):
                    step = TeardownStep(
                        step_num=step_data['step_num'],
                        description=step_data['description'],
                        tools=step_data.get('tools', []),
                        parts=step_data.get('parts', []),
                        verbs=step_data.get('verbs', [])
                    )
                    steps.append(step)
                
                teardown = TeardownProcedure(
                    id=item['id'],
                    device_id=item['device_id'],
                    source=item['source'],
                    title=item.get('title'),
                    url=item.get('url'),
                    steps=steps,
                    metadata=item.get('metadata', {})
                )
                self.teardowns[teardown.id] = teardown
            
            self.logger.log(f"Loaded {len(self.teardowns)} teardown procedures from {json_file}")
            return self.teardowns
        
        except Exception as e:
            self.logger.error(f"Failed to load teardowns: {str(e)}")
            return {}
    
    def load_market_data_csv(self, csv_file: str = "market_snapshot.csv") -> Optional[pd.DataFrame]:
        """Load market/spec data from CSV"""
        csv_path = self.sample_data_dir / csv_file
        
        if not csv_path.exists():
            self.logger.error(f"Market data CSV not found at {csv_path}")
            return None
        
        try:
            df = pd.read_csv(csv_path)
            self.logger.log(f"Loaded market data: {len(df)} rows from {csv_file}")
            return df
        except Exception as e:
            self.logger.error(f"Failed to load market data CSV: {str(e)}")
            return None
    
    def fetch_ifixit_api(self, guide_id: int, use_cache: bool = True) -> Optional[Dict]:
        """
        Fetch guide data from iFixit API v2.0 (read-only, with caching)
        
        Note: iFixit content is CC BY-NC-SA. This project is analytics/reporting only.
        Always include attribution.
        """
        if not use_cache:
            requests_cache.clear()
        
        try:
            url = f"https://www.ifixit.com/api/2.0/guides/{guide_id}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            self.logger.warn(f"Failed to fetch iFixit API for guide {guide_id}: {str(e)}")
            return None
    
    def get_devices_by_category(self, category: str) -> List[Device]:
        """Get all devices in a category"""
        return [d for d in self.devices.values() if d.category.lower() == category.lower()]
    
    def get_teardowns_for_device(self, device_id: str) -> List[TeardownProcedure]:
        """Get all teardown procedures for a device"""
        return [t for t in self.teardowns.values() if t.device_id == device_id]
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Get a specific device by ID"""
        return self.devices.get(device_id)
    
    def get_teardown(self, teardown_id: str) -> Optional[TeardownProcedure]:
        """Get a specific teardown by ID"""
        return self.teardowns.get(teardown_id)
