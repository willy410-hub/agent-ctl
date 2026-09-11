"""Pydantic schemas for evaluation results."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EvalVerdict


class EvalResultRead(BaseModel):
    """Response shape for one evaluator's verdict on a run."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    run_id: uuid.UUID
    evaluator_name: str
    verdict: EvalVerdict
    score: float
    reasoning: str
    criteria_breakdown: dict
    created_at: datetime


class ComparisonRequest(BaseModel):
    """Request body for comparing multiple runs against one another."""

    run_ids: list[uuid.UUID] = Field(..., min_length=2, max_length=10)


class ComparisonRow(BaseModel):
    """One run's summary within a comparison result."""

    run_id: uuid.UUID
    provider: str
    status: str
    average_score: float | None
    verdict: EvalVerdict | None


class ComparisonResult(BaseModel):
    """Side-by-side comparison of multiple runs' eval outcomes."""

    rows: list[ComparisonRow]
    best_run_id: uuid.UUID | None
