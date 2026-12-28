"""Typed output contract; numerical evidence remains deterministic."""
from typing import Literal
from pydantic import BaseModel, Field

class Finding(BaseModel):
    observation: str
    evidence_ids: list[str] = Field(min_length=1)

class AnalystOutput(BaseModel):
    findings: list[Finding] = Field(min_length=1,max_length=5)
    limitations: list[str] = Field(default_factory=list)

class Recommendation(BaseModel):
    priority: Literal["high","medium","low"]
    action: str
    rationale: str
    evidence_ids: list[str] = Field(min_length=1)

class BusinessReport(BaseModel):
    summary: str
    recommendations: list[Recommendation] = Field(min_length=1,max_length=5)
    limitations: list[str] = Field(min_length=1)

def validate_references(report, evidence):
    invalid = sorted({ref for rec in report.recommendations for ref in rec.evidence_ids if ref not in evidence})
    if invalid:
        raise ValueError(f"Unknown evidence references: {', '.join(invalid)}")
    return report
