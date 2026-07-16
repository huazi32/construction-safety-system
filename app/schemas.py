from typing import Literal

from pydantic import BaseModel, Field


class Violation(BaseModel):
    code: str
    title: str
    severity: Literal["low", "medium", "high"]
    count: int = 0
    detail: str


class DetectionSummary(BaseModel):
    total_workers: int = Field(ge=0)
    helmet_compliant: int = Field(ge=0)
    vest_compliant: int = Field(ge=0)
    gloves_compliant: int = Field(ge=0)
    mask_compliant: int = Field(ge=0)
    raw_labels: dict[str, int] = Field(default_factory=dict)
    detector_mode: str
    image_width: int = Field(ge=0)
    image_height: int = Field(ge=0)


class AuditResult(BaseModel):
    score: float = Field(ge=0, le=100)
    risk_level: Literal["low", "medium", "high"]
    violations: list[Violation]
    recommendations: list[str]
    summary: DetectionSummary
