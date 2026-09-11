"""Routes for dispatching and inspecting agent runs, including live log streaming."""
import asyncio
import json
import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.core.database import AsyncSessionLocal, get_db
from app.core.exceptions import AgentCtlError
from app.core.logging import get_logger
from app.models.agent_run import AgentRun
from app.models.agent_run_step import AgentRunStep
from app.models.enums import RunStatus
from app.models.permission_policy import PermissionPolicy
from app.schemas.agent_run import AgentRunCreate, AgentRunDetail, AgentRunRead
from app.services import concurrency
from app.services.permission_service import get_policy_by_name
from app.services.run_orchestrator import execute_run

logger = get_logger(__name__)
router = APIRouter(prefix="/v1/runs", tags=["runs"])


async def _run_in_background(run_id: uuid.UUID, policy_id: uuid.UUID) -> None:
    """
    Execute a dispatched run using its own database session, since the
    request-scoped session from the dispatch endpoint is closed by the
    time this background task actually runs.
    """
    async with AsyncSessionLocal() as db:
        policy = await db.get(PermissionPolicy, policy_id)
        try:
            await execute_run(db, run_id, policy)
        except AgentCtlError as exc:
            logger.error("Run %s failed: %s", run_id, exc)
        finally:
            await concurrency.release_slot()


@router.post("", response_model=AgentRunRead, status_code=202)
async def dispatch_run(
    payload: AgentRunCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    policy = await get_policy_by_name(db, payload.permission_policy_name)
    if policy is None:
        raise HTTPException(
            status_code=404,
            detail=f"Permission policy '{payload.permission_policy_name}' not found.",
        )

    if payload.provider.value == "anthropic":
        from app.core.config import get_settings

        if not get_settings().anthropic_api_key:
            raise HTTPException(
                status_code=400,
                detail="AGENTCTL_ANTHROPIC_API_KEY is not configured. Use the 'simulated' provider instead.",
            )

    acquired = await concurrency.get_limiter().try_acquire()
    if not acquired:
        raise HTTPException(
            status_code=429,
            detail=f"Concurrent run limit ({concurrency.get_limiter().limit}) reached. Try again shortly.",
        )

    run = AgentRun(
        task_description=payload.task_description,
        provider=payload.provider,
        status=RunStatus.QUEUED,
        allowed_tools=list(policy.allowed_tools),
        allowed_mcp_servers=list(policy.allowed_mcp_servers),
        metadata_json={"use_knowledge_base": payload.use_knowledge_base},
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)

    background_tasks.add_task(_run_in_background, run.id, policy.id)
    return run


@router.get("", response_model=list[AgentRunRead])
async def list_runs(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(AgentRun).order_by(AgentRun.created_at.desc()))
    return result.scalars().all()


@router.get("/{run_id}", response_model=AgentRunDetail)
async def get_run(run_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    run = await db.get(AgentRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    await db.refresh(run, attribute_names=["steps"])
    return run


@router.get("/{run_id}/stream")
async def stream_run_logs(run_id: uuid.UUID):
    """
    Server-Sent Events endpoint: streams new AgentRunStep rows as they're
    persisted, by polling the database on a short interval and yielding
    only steps the client hasn't seen yet. Terminates once the run
    reaches a terminal status.
    """

    async def event_generator():
        last_sequence_seen = 0
        while True:
            async with AsyncSessionLocal() as db:
                run = await db.get(AgentRun, run_id)
                if run is None:
                    yield {"event": "error", "data": json.dumps({"detail": "Run not found."})}
                    return

                stmt = (
                    select(AgentRunStep)
                    .where(AgentRunStep.run_id == run_id, AgentRunStep.sequence > last_sequence_seen)
                    .order_by(AgentRunStep.sequence)
                )
                result = await db.execute(stmt)
                new_steps = result.scalars().all()

                for step in new_steps:
                    last_sequence_seen = step.sequence
                    yield {
                        "event": "step",
                        "data": json.dumps(
                            {
                                "sequence": step.sequence,
                                "kind": step.kind.value,
                                "content": step.content,
                                "tool_name": step.tool_name,
                            }
                        ),
                    }

                if run.status in (
                    RunStatus.SUCCEEDED,
                    RunStatus.FAILED,
                    RunStatus.DENIED,
                    RunStatus.TIMED_OUT,
                ):
                    yield {"event": "done", "data": json.dumps({"status": run.status.value})}
                    return

            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())
