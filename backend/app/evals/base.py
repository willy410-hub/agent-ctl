"""
Abstract evaluator interface.

Mirrors the agent-provider pattern: every evaluator (rule-based,
simulated-LLM-judge, or a real LLM-as-a-Judge) implements the same
`evaluate()` contract, so the eval-running service and the comparison
logic never need to know which one produced a given EvalResult.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.models.enums import EvalVerdict


@dataclass
class EvalOutcome:
    """One evaluator's judgment on a run's execution trace and final output."""

    verdict: EvalVerdict
    score: float
    reasoning: str
    criteria_breakdown: dict = field(default_factory=dict)


@dataclass
class RunTranscript:
    """The subset of a completed AgentRun an evaluator needs to judge it."""

    task_description: str
    final_output: str | None
    step_summaries: list[str]  # human-readable one-line summary per step
    had_tool_failure: bool  # True if any tool_result step signaled a failure


class EvaluatorBase(ABC):
    """Base class every evaluation backend must implement."""

    name: str

    @abstractmethod
    async def evaluate(self, transcript: RunTranscript) -> EvalOutcome:
        raise NotImplementedError
