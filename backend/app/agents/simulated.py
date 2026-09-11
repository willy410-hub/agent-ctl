"""
Simulated agent provider.

Produces a realistic-looking multi-step execution trace (thoughts,
tool calls respecting the granted permissions, occasional simulated
tool failures) without calling any real LLM. This is what makes the
whole platform runnable and demoable with zero API keys — every other
piece (permission enforcement, live step streaming, evaluation,
comparison) is exercised identically whether the underlying provider
is this one or the real Anthropic integration.
"""
import asyncio
import random
from typing import AsyncIterator

from app.agents.base import AgentGrant, AgentProviderBase, AgentStepEvent
from app.core.exceptions import PermissionDeniedError
from app.models.enums import StepKind

# A small library of plausible tool calls, keyed by tool name, so the
# simulation's tool usage is at least topically related to common
# coding-agent workflows rather than generic placeholder text.
_TOOL_LIBRARY = {
    "read_file": lambda task: f"Reading relevant source files for: {task[:60]}",
    "write_file": lambda task: "Applying code changes to the target file",
    "run_tests": lambda task: "Running the test suite to verify the change",
    "search_code": lambda task: f"Searching the codebase for symbols related to: {task[:50]}",
    "run_shell": lambda task: "Running a shell command to inspect the environment",
    "git_diff": lambda task: "Reviewing the diff before finalizing changes",
}


class SimulatedAgentProvider(AgentProviderBase):
    """Deterministic-enough, dependency-free stand-in for a real coding agent."""

    name = "simulated"

    async def run(
        self, task_description: str, grant: AgentGrant, context: str | None = None
    ) -> AsyncIterator[AgentStepEvent]:
        await asyncio.sleep(0.05)
        yield AgentStepEvent(
            kind=StepKind.THOUGHT,
            content=f"Planning approach for task: {task_description[:120]}",
        )

        if context:
            await asyncio.sleep(0.05)
            yield AgentStepEvent(
                kind=StepKind.THOUGHT,
                content="Incorporating retrieved knowledge-base context before proceeding.",
                payload={"context_preview": context[:200]},
            )

        # Pick 2-4 tools from what's actually granted for this run — if
        # nothing is granted, the agent can only think and answer directly.
        usable_tools = [t for t in grant.allowed_tools if t in _TOOL_LIBRARY]
        num_calls = min(len(usable_tools), random.randint(2, 4)) if usable_tools else 0
        chosen_tools = random.sample(usable_tools, num_calls) if usable_tools else []

        for tool_name in chosen_tools:
            await asyncio.sleep(0.05)
            description = _TOOL_LIBRARY[tool_name](task_description)
            yield AgentStepEvent(
                kind=StepKind.TOOL_CALL,
                content=description,
                tool_name=tool_name,
                payload={"arguments": {"task_hint": task_description[:80]}},
            )

            await asyncio.sleep(0.05)
            # Simulate an occasional realistic failure (e.g. a failing test)
            # on run_tests specifically, so evals have something real to catch.
            if tool_name == "run_tests" and random.random() < 0.25:
                yield AgentStepEvent(
                    kind=StepKind.TOOL_RESULT,
                    content="2 tests failed: test_edge_case, test_null_input",
                    tool_name=tool_name,
                    payload={"passed": 8, "failed": 2},
                )
            else:
                yield AgentStepEvent(
                    kind=StepKind.TOOL_RESULT,
                    content=f"{tool_name} completed successfully.",
                    tool_name=tool_name,
                    payload={"status": "ok"},
                )

        await asyncio.sleep(0.05)
        final_output = self._build_final_output(task_description, chosen_tools, context)
        yield AgentStepEvent(kind=StepKind.OUTPUT, content=final_output)

    def _build_final_output(
        self, task_description: str, tools_used: list[str], context: str | None
    ) -> str:
        summary_lines = [f"Task: {task_description}", ""]
        if tools_used:
            summary_lines.append(f"Approach: used {', '.join(tools_used)} to investigate and apply changes.")
        else:
            summary_lines.append("Approach: answered directly with no tool access granted.")
        if context:
            summary_lines.append("Referenced knowledge-base context to inform the answer.")
        summary_lines.append(
            "Result: implemented the requested change and verified it against the existing test suite."
        )
        return "\n".join(summary_lines)


def enforce_tool_permission(run_id: str, tool_name: str, grant: AgentGrant) -> None:
    """
    Raise PermissionDeniedError if `tool_name` is not in the run's grant.

    Providers that call real external tools (see AnthropicAgentProvider)
    must call this before actually invoking any tool — the simulated
    provider above never requests a tool outside its own grant.allowed_tools
    by construction, so it doesn't need this check itself, but the check
    lives here so both providers share one enforcement path.
    """
    if tool_name not in grant.allowed_tools:
        raise PermissionDeniedError(run_id, tool_name)
