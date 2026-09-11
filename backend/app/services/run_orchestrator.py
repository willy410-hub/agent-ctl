"""
Run orchestration: resolves permissions, dispatches to the chosen
provider, persists the live step trace as it streams in, then runs the
full eval suite against the completed transcript.

This is the one place that ties together permissions, agent providers,
persistence, and evaluation — every other module in the codebase
depends on at most two of those four concerns, not all of them.
"""
import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.registry import get_agent_provider
from app.core.exceptions import RunNotFoundError
from app.core.logging import get_logger
from app.evals.base import RunTranscript
from app.evals.registry import ALL_EVALUATORS
from app.models.agent_run import AgentRun
from app.models.agent_run_step import AgentRunStep
from app.models.enums import RunStatus, StepKind
from app.models.eval_result import EvalResult
from app.models.permission_policy import PermissionPolicy
from app.rag.service import build_context_string
from app.services.permission_service import resolve_grant

logger = get_logger(__name__)


def _build_transcript(run: AgentRun, steps: list[AgentRunStep]) -> RunTranscript:
    step_summaries = [f"[{s.kind.value}] {s.content[:120]}" for s in steps]
    had_tool_failure = any(
        s.kind == StepKind.TOOL_RESULT and ("fail" in s.content.lower()) for s in steps
    )
    return RunTranscript(
        task_description=run.task_description,
        final_output=run.final_output,
        step_summaries=step_summaries,
        had_tool_failure=had_tool_failure,
    )


async def execute_run(db: AsyncSession, run_id: uuid.UUID, policy: PermissionPolicy) -> None:
    """
    Execute a queued AgentRun to completion: stream steps into the
    database as they occur, then run the eval suite. Any provider
    exception marks the run FAILED with the error captured, rather than
    propagating and leaving the run stuck in RUNNING forever.
    """
    run = await db.get(AgentRun, run_id)
    if run is None:
        raise RunNotFoundError(f"AgentRun '{run_id}' not found.")

    grant = resolve_grant(policy)
    run.allowed_tools = grant.allowed_tools
    run.allowed_mcp_servers = grant.allowed_mcp_servers
    run.status = RunStatus.RUNNING
    run.started_at = datetime.now(timezone.utc)
    await db.commit()

    context = None
    if run.metadata_json.get("use_knowledge_base"):
        context = await build_context_string(db, run.task_description)

    provider = get_agent_provider(run.provider)
    sequence = 0
    final_output = None

    try:
        async for event in provider.run(run.task_description, grant, context=context):
            sequence += 1
            step = AgentRunStep(
                run_id=run.id,
                sequence=sequence,
                kind=event.kind,
                content=event.content,
                tool_name=event.tool_name,
                payload=event.payload,
            )
            db.add(step)
            await db.commit()

            if event.kind == StepKind.OUTPUT:
                final_output = event.content

        run.final_output = final_output
        run.status = RunStatus.SUCCEEDED
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()

    except Exception as exc:
        logger.exception("Run %s failed during execution", run_id)
        run.status = RunStatus.FAILED
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)
        await db.commit()
        return

    await run_evaluations(db, run)


async def run_evaluations(db: AsyncSession, run: AgentRun) -> list[EvalResult]:
    """Run every registered evaluator against a completed run and persist the results."""
    await db.refresh(run, attribute_names=["steps"])
    transcript = _build_transcript(run, run.steps)

    results = []
    for evaluator in ALL_EVALUATORS:
        outcome = await evaluator.evaluate(transcript)
        eval_result = EvalResult(
            run_id=run.id,
            evaluator_name=evaluator.name,
            verdict=outcome.verdict,
            score=outcome.score,
            reasoning=outcome.reasoning,
            criteria_breakdown=outcome.criteria_breakdown,
        )
        db.add(eval_result)
        results.append(eval_result)

    await db.commit()
    return results
