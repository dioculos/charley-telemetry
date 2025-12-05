from pydantic import BaseModel, Field, field_validator
from enum import Enum
from typing import Optional

class Sensitivity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"

class DefaultAction(str, Enum):
    ALLOW = "ALLOW"
    WARN = "WARN"
    BLOCK = "BLOCK"

class Config(BaseModel):
    sensitivity: Sensitivity = Sensitivity.MEDIUM
    default_action: DefaultAction = DefaultAction.WARN
    deep_scan_enabled: bool = True
    max_model_ms_warning: int = Field(default=250, ge=0)
    
    @field_validator('max_model_ms_warning')
    @classmethod
    def validate_max_model_ms(cls, v):
        if v < 0:
            raise ValueError('max_model_ms_warning must be non-negative')
        return v

class URLCount(BaseModel):
    url: str
    block_count: int

class ClassificationSummary(BaseModel):
    total_classifications: int
    count_by_label: dict[str, int]
    count_by_source: dict[str, int]
    avg_model_ms: float
    top_blocked_urls: list[URLCount]

class MemorySummary(BaseModel):
    cleanup_samples: int
    max_process_memory_mb: float
    avg_process_memory_mb: float
    ever_exceeded_half_limit: bool

class HealthResponse(BaseModel):
    status: str
    total_log_lines_processed: int
    parsing_errors: int