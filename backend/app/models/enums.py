"""Enums shared across ORM models and Pydantic schemas."""
import enum


class RunStatus(str, enum.Enum):
    """Lifecycle states of an AgentRun."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    DENIED = "denied"  # rejected at dispatch time due to a permission violation
    TIMED_OUT = "timed_out"


class StepKind(str, enum.Enum):
    """Type of a single AgentRunStep log entry."""

    THOUGHT = "thought"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    OUTPUT = "output"
    ERROR = "error"


class AgentProvider(str, enum.Enum):
    """Which backend actually executes an AgentRun."""

    SIMULATED = "simulated"
    ANTHROPIC = "anthropic"


class EvalVerdict(str, enum.Enum):
    """High-level pass/fail verdict from an evaluation."""

    PASS_ = "pass"
    FAIL = "fail"
    ERROR = "error"  # the eval itself couldn't complete (not the same as a failing score)
