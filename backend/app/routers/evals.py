"""Routes for retrieving eval results and comparing runs."""
import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.eval_result import EvalResult
from app.schemas.eval import ComparisonRequest, ComparisonResult, EvalResultRead
from app.services.comparison_service import compare_runs

router = APIRouter(prefix="/v1", tags=["evals"])


@router.get("/runs/{run_id}/evals", response_model=list[EvalResultRead])
async def get_run_evals(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    stmt = select(EvalResult).where(EvalResult.run_id == run_id).order_by(EvalResult.created_at)
    result = await db.execute(stmt)
    evals = result.scalars().all()
    if not evals:
        raise HTTPException(status_code=404, detail=f"No eval results found for run '{run_id}'.")
    return evals


@router.post("/compare", response_model=ComparisonResult)
async def compare(payload: ComparisonRequest, db: AsyncSession = Depends(get_db)):
    return await compare_runs(db, payload.run_ids)
