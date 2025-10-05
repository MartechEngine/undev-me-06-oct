"""
TTL Configuration Loader

Centralized TTL configuration management that parses backend/config/ttl.yaml
and provides typed accessors for consistent TTL policies across providers.
"""

import yaml
from datetime import timedelta
from typing import Dict, Optional
from pathlib import Path
import os
import re

class TTLConfig:
    """TTL configuration manager with human-readable duration parsing"""
    
    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            # Default to backend/config/ttl.yaml relative to this file
            backend_dir = Path(__file__).parent.parent.parent
            config_path = backend_dir / "config" / "ttl.yaml"
        
        self.config_path = Path(config_path)
        self._ttl_cache: Dict[str, timedelta] = {}
        self._load_config()
    
    def _load_config(self):
        """Load and parse TTL configuration from YAML"""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    config = yaml.safe_load(f) or {}
                
                # Parse provider TTLs
                for provider, ttl_str in config.items():
                    if isinstance(ttl_str, str):
                        self._ttl_cache[provider] = self._parse_duration(ttl_str)
                    elif isinstance(ttl_str, (int, float)):
                        # Assume seconds if numeric
                        self._ttl_cache[provider] = timedelta(seconds=ttl_str)
        except Exception as e:
            # Log error but continue with defaults
            print(f"Warning: Failed to load TTL config from {self.config_path}: {e}")
    
    def _parse_duration(self, duration_str: str) -> timedelta:
        """Parse human-readable duration strings like '24h', '5d', '14d'"""
        duration_str = duration_str.strip().lower()
        
        # Pattern: number + unit (s, m, h, d, w)
        pattern = r'^(\d+(?:\.\d+)?)\s*([smhdw])$'
        match = re.match(pattern, duration_str)
        
        if not match:
            raise ValueError(f"Invalid duration format: {duration_str}")
        
        value, unit = match.groups()
        value = float(value)
        
        unit_multipliers = {
            's': 1,           # seconds
            'm': 60,          # minutes
            'h': 3600,        # hours
            'd': 86400,       # days
            'w': 604800,      # weeks
        }
        
        seconds = value * unit_multipliers[unit]
        return timedelta(seconds=seconds)
    
    def get_ttl(self, provider: str, default: Optional[timedelta] = None) -> timedelta:
        """Get TTL for a provider with optional default"""
        if provider in self._ttl_cache:
            return self._ttl_cache[provider]
        
        if default is not None:
            return default
        
        # Sensible defaults by provider type
        defaults = {
            'psi': timedelta(hours=24),
            'serp': timedelta(days=5),
            'gsc': timedelta(hours=24),
            'keywords': timedelta(days=14),
            'backlinks': timedelta(days=14),
            'dfs_keywords': timedelta(days=14),
            'dfs_backlinks': timedelta(days=14),
            'rank_tracker': timedelta(days=5),
            'crawl': timedelta(hours=12),
        }
        
        return defaults.get(provider, timedelta(hours=1))
    
    def get_ttl_seconds(self, provider: str, default: Optional[int] = None) -> int:
        """Get TTL in seconds for Redis/cache operations"""
        default_td = timedelta(seconds=default) if default else None
        return int(self.get_ttl(provider, default_td).total_seconds())
    
    def set_ttl(self, provider: str, ttl: timedelta):
        """Set TTL for a provider (runtime override)"""
        self._ttl_cache[provider] = ttl
    
    def reload(self):
        """Reload configuration from file"""
        self._ttl_cache.clear()
        self._load_config()
    
    def get_all_ttls(self) -> Dict[str, timedelta]:
        """Get all configured TTLs"""
        return self._ttl_cache.copy()

# Global instance
_ttl_config = None

def get_ttl_config() -> TTLConfig:
    """Get global TTL configuration instance"""
    global _ttl_config
    if _ttl_config is None:
        _ttl_config = TTLConfig()
    return _ttl_config

# Convenience functions
def get_provider_ttl(provider: str, default: Optional[timedelta] = None) -> timedelta:
    """Get TTL for a provider"""
    return get_ttl_config().get_ttl(provider, default)

def get_provider_ttl_seconds(provider: str, default: Optional[int] = None) -> int:
    """Get TTL in seconds for a provider"""
    return get_ttl_config().get_ttl_seconds(provider, default)
