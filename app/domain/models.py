from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class AnalysisResult:
    filename: str
    detected_mime: str
    is_secure: bool
    virus_detected: bool
    virus_reason: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    security_notes: Optional[str] = None


@dataclass
class AnalysisJob:
    job_id: str
    status: str
    result: Optional[AnalysisResult] = None
    error: Optional[str] = None
