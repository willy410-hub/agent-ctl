"""Shared pytest fixtures for the test suite."""
import pytest

from app.agents.base import AgentGrant


@pytest.fixture
def full_grant() -> AgentGrant:
    return AgentGrant(
        allowed_tools=["read_file", "write_file", "run_tests", "search_code"],
        allowed_mcp_servers=["filesystem"],
    )


@pytest.fixture
def empty_grant() -> AgentGrant:
    return AgentGrant(allowed_tools=[], allowed_mcp_servers=[])
