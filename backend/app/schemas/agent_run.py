"""Pydantic schemas for agent runs and their steps."""
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import AgentProvider, RunStatus, StepKind


class AgentRunCreate(BaseModel):
    """Request body for dispatching a new agent run."""

    task_description: str = Field(..., min_length=1)
    provider: AgentProvider = AgentProvider.SIMULATED
    permission_policy_name: str = Field(
        ..., description="Name of a previously-created PermissionPolicy to apply to this run."
    )
    use_knowledge_base: bool = Field(
        default=False, description="If true, retrieves RAG context before dispatching the task."
    )


class AgentRunStepRead(BaseModel):
    """Response shape for a single execution-trace step."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    sequence: int
    kind: StepKind
    content: str
    tool_name: str | None
    payload: dict
    created_at: datetime


class AgentRunRead(BaseModel):
    """Response shape for an agent run, without its steps (list views)."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    task_description: str
    provider: AgentProvider
    allowed_tools: list[str]
    allowed_mcp_servers: list[str]
    status: RunStatus
    error_message: str | None
    final_output: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class AgentRunDetail(AgentRunRead):
    """Full run detail including its ordered execution trace."""

    steps: list[AgentRunStepRead] = Field(default_factory=list)
