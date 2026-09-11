"""Provider registry: resolves an AgentProvider enum value to its implementation."""
from app.agents.anthropic_provider import AnthropicAgentProvider
from app.agents.base import AgentProviderBase
from app.agents.simulated import SimulatedAgentProvider
from app.core.exceptions import UnknownAgentProviderError
from app.models.enums import AgentProvider

_REGISTRY: dict[AgentProvider, AgentProviderBase] = {
    AgentProvider.SIMULATED: SimulatedAgentProvider(),
    AgentProvider.ANTHROPIC: AnthropicAgentProvider(),
}


def get_agent_provider(provider: AgentProvider) -> AgentProviderBase:
    """Return the provider implementation for the given enum value."""
    impl = _REGISTRY.get(provider)
    if impl is None:
        raise UnknownAgentProviderError(provider.value)
    return impl
