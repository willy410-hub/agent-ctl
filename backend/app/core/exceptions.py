"""Domain-specific exceptions."""


class AgentCtlError(Exception):
    """Base class for all agentctl-domain errors."""


class PermissionDeniedError(AgentCtlError):
    """Raised when an agent run attempts to use a tool/MCP server it wasn't granted."""

    def __init__(self, run_id: str, resource: str):
        self.run_id = run_id
        self.resource = resource
        super().__init__(f"Run '{run_id}' is not permitted to use '{resource}'.")


class RunNotFoundError(AgentCtlError):
    """Raised when a referenced AgentRun does not exist."""


class ConcurrencyLimitExceededError(AgentCtlError):
    """Raised when starting a run would exceed the configured concurrency limit."""

    def __init__(self, limit: int):
        self.limit = limit
        super().__init__(f"Concurrent run limit ({limit}) reached. Try again shortly.")


class UnknownAgentProviderError(AgentCtlError):
    """Raised when a run requests an agent provider that isn't registered."""

    def __init__(self, provider: str):
        self.provider = provider
        super().__init__(f"Unknown agent provider: '{provider}'.")


class UnknownEvalProviderError(AgentCtlError):
    """Raised when a run requests an eval provider that isn't registered."""

    def __init__(self, provider: str):
        self.provider = provider
        super().__init__(f"Unknown eval provider: '{provider}'.")


class MissingAPIKeyError(AgentCtlError):
    """Raised when a real-provider run is requested but no API key is configured."""

    def __init__(self, provider: str):
        self.provider = provider
        super().__init__(
            f"No API key configured for provider '{provider}'. "
            f"Set AGENTCTL_ANTHROPIC_API_KEY in .env, or use the 'simulated' provider."
        )
