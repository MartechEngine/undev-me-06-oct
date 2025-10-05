from enum import Enum
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class ScanType(str, Enum):
    """Scan type enumeration with proper values."""
    quick = "quick"
    standard = "standard"
    deep = "deep"


# Legacy enum for backward compatibility
class ScanTypeEnum(str, Enum):
    quick_scan = "quick_scan"
    complete_scan = "complete_scan"


class ScanCreate(BaseModel):
    scan_type: ScanType = Field(..., description="Scan type: quick (2-5min), standard (5-10min), or deep (10-20min)")
    target: str = Field(..., description="Target URL or domain to scan")
    
    @validator('scan_type', pre=True)
    def normalize_scan_type(cls, v):
        """Normalize legacy scan type values for backward compatibility."""
        if isinstance(v, str):
            v_lower = v.lower().strip()
            # Handle legacy formats
            if v_lower in ['quick_scan', 'quick']:
                return 'quick'
            elif v_lower in ['complete_scan', 'comprehensive', 'deep', 'full']:
                return 'deep'
            elif v_lower in ['standard', 'crawl']:
                # Accept legacy 'crawl' as shorthand for standard scan flow
                return 'standard'
            elif v_lower == 'standard':
                return 'standard'
        return v

    model_config = {"from_attributes": True}


class ScanAccepted(BaseModel):
    msg: str
    scan_id: str


class RecentScanItem(BaseModel):
    scan_id: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    dcs_score: Optional[float] = None

    model_config = {"from_attributes": True}


class RecentScansResponse(BaseModel):
    scans: List[RecentScanItem]




