"""
Real Anthropic API agent provider.

Demonstrates an actual tool-calling agent loop against Claude: the
model is given a small set of tool schemas (scoped to exactly what
the run's permission grant allows), and each tool_use block Claude
returns is checked against enforce_tool_permission() *before* being
"executed" — proving the permission system isn't just decorative
metadata but actually gates what happens at the point of tool
invocation, for a real model's tool calls, not just the simulator's.

The tool implementations themselves are intentionally simple/sandboxed
(no real filesystem or shell access) — the point of this provider is
to demonstrate the real agent-loop and permission-enforcement pattern
end-to-end, not to ship an unrestricted code-execution agent.
"""
import json
from typing import AsyncIterator

from app.agents.base import AgentGrant, AgentProviderBase, AgentStepEvent
from app.core.config import get_settings
from app.core.exceptions import MissingAPIKeyError, PermissionDeniedError
from app.core.logging import get_logger
from app.models.enums import StepKind

logger = get_logger(__name__)

# Tool schemas advertised to Claude. Only tools present in the run's
# grant.allowed_tools are actually included in the request (see _build_tool_schemas).
_ALL_TOOL_SCHEMAS = {
    "read_file": {
        "name": "read_file",
        "description": "Read the contents of a named file in the project (sandboxed/simulated content).",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string"}},
            "required": ["path"],
        },
    },
    "search_code": {
        "name": "search_code",
        "description": "Search the codebase for a symbol or text pattern.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    },
    "run_tests": {
        "name": "run_tests",
        "description": "Run the project's test suite (sandboxed/simulated result).",
        "input_schema": {"type": "object", "properties": {}},
    },
}


def _build_tool_schemas(grant: AgentGrant) -> list[dict]:
    return [_ALL_TOOL_SCHEMAS[t] for t in grant.allowed_tools if t in _ALL_TOOL_SCHEMAS]


def _execute_sandboxed_tool(tool_name: str, tool_input: dict) -> str:
    """A minimal, side-effect-free stand-in for real tool execution."""
    if tool_name == "read_file":
        return f"[simulated content of {tool_input.get('path', 'unknown file')}]"
    if tool_name == "search_code":
        return f"[simulated search results for '{tool_input.get('query', '')}']"
    if tool_name == "run_tests":
        return "[simulated test run: 10 passed, 0 failed]"
    return "[no output]"


class AnthropicAgentProvider(AgentProviderBase):
    """Runs a real, tool-calling agent loop against the Claude API."""

    name = "anthropic"

    async def run(
        self, task_description: str, grant: AgentGrant, context: str | None = None
    ) -> AsyncIterator[AgentStepEvent]:
        settings = get_settings()
        if not settings.anthropic_api_key:
            raise MissingAPIKeyError("anthropic")

        from anthropic import AsyncAnthropic

        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        tools = _build_tool_schemas(grant)

        system_prompt = (
            "You are a coding assistant operating inside a sandboxed task runner. "
            "Use the available tools as needed, then provide a concise final summary "
            "of what you did and the outcome."
        )
        if context:
            system_prompt += f"\n\nRelevant background context:\n{context}"

        messages: list[dict] = [{"role": "user", "content": task_description}]

        yield AgentStepEvent(kind=StepKind.THOUGHT, content="Sending task to Claude.")

        # Bounded agent loop: at most a handful of tool round-trips before
        # forcing a final answer, so a misbehaving loop can't run forever.
        for _ in range(6):
            response = await client.messages.create(
                model="claude-opus-4-1",
                max_tokens=1024,
                system=system_prompt,
                messages=messages,
                tools=tools or None,
            )

            tool_use_blocks = [b for b in response.content if b.type == "tool_use"]
            text_blocks = [b for b in response.content if b.type == "text"]

            for block in text_blocks:
                if block.text.strip():
                    yield AgentStepEvent(kind=StepKind.THOUGHT, content=block.text.strip())

            if not tool_use_blocks:
                final_text = " ".join(b.text for b in text_blocks).strip() or "(no output)"
                yield AgentStepEvent(kind=StepKind.OUTPUT, content=final_text)
                return

            messages.append({"role": "assistant", "content": response.content})
            tool_results = []

            for block in tool_use_blocks:
                try:
                    from app.agents.simulated import enforce_tool_permission

                    enforce_tool_permission("current", block.name, grant)
                except PermissionDeniedError as exc:
                    yield AgentStepEvent(
                        kind=StepKind.ERROR,
                        content=str(exc),
                        tool_name=block.name,
                    )
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": block.id,
                            "content": f"Permission denied: {exc}",
                            "is_error": True,
                        }
                    )
                    continue

                yield AgentStepEvent(
                    kind=StepKind.TOOL_CALL,
                    content=f"Calling {block.name} with {json.dumps(block.input)}",
                    tool_name=block.name,
                    payload={"arguments": block.input},
                )
                result_text = _execute_sandboxed_tool(block.name, block.input)
                yield AgentStepEvent(
                    kind=StepKind.TOOL_RESULT, content=result_text, tool_name=block.name
                )
                tool_results.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result_text}
                )

            messages.append({"role": "user", "content": tool_results})

        yield AgentStepEvent(
            kind=StepKind.OUTPUT,
            content="Reached the maximum number of tool round-trips without a final answer.",
        )
