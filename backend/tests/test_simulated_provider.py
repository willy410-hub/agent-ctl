import pytest

from app.agents.simulated import SimulatedAgentProvider, enforce_tool_permission
from app.core.exceptions import PermissionDeniedError
from app.models.enums import StepKind


@pytest.mark.asyncio
async def test_run_yields_at_least_a_thought_and_an_output(full_grant):
    provider = SimulatedAgentProvider()
    events = [e async for e in provider.run("Fix the bug", full_grant)]

    assert events[0].kind == StepKind.THOUGHT
    assert events[-1].kind == StepKind.OUTPUT
    assert events[-1].content  # non-empty final output


@pytest.mark.asyncio
async def test_run_never_calls_a_tool_outside_the_grant(empty_grant):
    provider = SimulatedAgentProvider()
    events = [e async for e in provider.run("Fix the bug", empty_grant)]

    tool_calls = [e for e in events if e.kind == StepKind.TOOL_CALL]
    assert tool_calls == []


@pytest.mark.asyncio
async def test_run_only_uses_granted_tools(full_grant):
    limited_grant = full_grant
    limited_grant.allowed_tools = ["read_file"]  # only one tool granted

    provider = SimulatedAgentProvider()
    events = [e async for e in provider.run("Fix the bug", limited_grant)]

    tool_calls = [e for e in events if e.kind == StepKind.TOOL_CALL]
    for call in tool_calls:
        assert call.tool_name in limited_grant.allowed_tools


@pytest.mark.asyncio
async def test_run_includes_context_thought_when_context_provided(full_grant):
    provider = SimulatedAgentProvider()
    events = [
        e async for e in provider.run("Fix the bug", full_grant, context="Some retrieved context")
    ]

    context_thoughts = [e for e in events if "context" in e.content.lower()]
    assert len(context_thoughts) >= 1


def test_enforce_tool_permission_allows_granted_tool(full_grant):
    # Should not raise
    enforce_tool_permission("run-1", "read_file", full_grant)


def test_enforce_tool_permission_denies_ungranted_tool(empty_grant):
    with pytest.raises(PermissionDeniedError):
        enforce_tool_permission("run-1", "read_file", empty_grant)
