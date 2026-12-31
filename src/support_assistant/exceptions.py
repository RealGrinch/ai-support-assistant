"""Domain and integration errors."""


class SupportAssistantError(Exception):
    """Base error for the assistant."""


class ConfigurationError(SupportAssistantError):
    """Raised when required settings are missing or invalid."""


class IngestionError(SupportAssistantError):
    """Raised when a document cannot be read."""


class ProviderError(SupportAssistantError):
    """Raised when an LLM or embedding provider fails."""


class RetrievalError(SupportAssistantError):
    """Raised when the vector store cannot be queried."""
