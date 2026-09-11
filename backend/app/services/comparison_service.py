"""Side-by-side comparison of multiple agent runs' evaluation outcomes."""
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.agent_run import AgentRun
from app.models.enums import EvalVerdict
from app.models.eval_result import EvalResult
from app.schemas.eval import ComparisonResult, ComparisonRow


async def compare_runs(db: AsyncSession, run_ids: list[uuid.UUID]) -> ComparisonResult:
    """Build a comparison of the given runs' average eval scores and verdicts."""
    rows: list[ComparisonRow] = []

    for run_id in run_ids:
        run = await db.get(AgentRun, run_id)
        if run is None:
            continue

        stmt = select(EvalResult).where(EvalResult.run_id == run_id)
        result = await db.execute(stmt)
        eval_results = result.scalars().all()

        avg_score = (
            round(sum(e.score for e in eval_results) / len(eval_results), 3)
            if eval_results
            else None
        )
        # Overall verdict: FAIL if any evaluator failed it, else PASS if all passed.
        verdict = None
        if eval_results:
            if any(e.verdict == EvalVerdict.FAIL for e in eval_results):
                verdict = EvalVerdict.FAIL
            elif any(e.verdict == EvalVerdict.ERROR for e in eval_results):
                verdict = EvalVerdict.ERROR
            else:
                verdict = EvalVerdict.PASS_

        rows.append(
            ComparisonRow(
                run_id=run.id,
                provider=run.provider.value,
                status=run.status.value,
                average_score=avg_score,
                verdict=verdict,
            )
        )

    scored_rows = [r for r in rows if r.average_score is not None]
    best_run_id = max(scored_rows, key=lambda r: r.average_score).run_id if scored_rows else None

    return ComparisonResult(rows=rows, best_run_id=best_run_id)
