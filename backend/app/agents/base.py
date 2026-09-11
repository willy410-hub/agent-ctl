"""
Abstract agent-provider interface.

Every provider (simulated, Anthropic, and any future one — OpenAI,
a local model, etc.) implements this same async generator contract:
given a task and a permission grant, yield a stream of AgentStepEvent
objects as the agent "thinks", calls tools, and produces output. The
orchestrator (app/services/run_orchestrator.py) is written entirely
against this interface, so swapping or adding providers never touches
orchestration, permission enforcement, or persistence logic.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator

from app.models.enums import StepKind


@dataclass
class AgentStepEvent:
    """One emitted step from a running agent, before it's persisted."""

    kind: StepKind
    content: str
    tool_name: str | None = None
    payload: dict = field(default_factory=dict)


@dataclass
class AgentGrant:
    """The resolved permission grant a provider must respect for one run."""

    allowed_tools: list[str]
    allowed_mcp_servers: list[str]


class AgentProviderBase(ABC):
    """Base class every agent execution backend must implement."""

    name: str

    @abstractmethod
    async def run(
        self, task_description: str, grant: AgentGrant, context: str | None = None
    ) -> AsyncIterator[AgentStepEvent]:
        """
        Execute a task under the given permission grant, yielding
        AgentStepEvent objects as they occur. The final yielded event
        of kind OUTPUT is treated as the run's final_output.

        `context` is optional RAG-retrieved text to include as
        background for the task, when use_knowledge_base was requested.
        """
        raise NotImplementedError
