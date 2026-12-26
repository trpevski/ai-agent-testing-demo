class ApplicationError(Exception):
    code = "application_error"


class TransientProviderError(ApplicationError):
    code = "provider_transient"


class PermanentProviderError(ApplicationError):
    code = "provider_permanent"


class ScriptExhaustedError(PermanentProviderError):
    code = "script_exhausted"


class ToolTimeoutError(ApplicationError):
    code = "tool_timeout"


class ToolExecutionError(ApplicationError):
    code = "tool_failure"


class AuthorizationError(ApplicationError):
    code = "unauthorized"


class InvalidModelOutputError(ApplicationError):
    code = "invalid_output"


class ReservationNotFoundError(ApplicationError):
    code = "reservation_unavailable"


class RetryLimitExceededError(ApplicationError):
    code = "retry_limit_exceeded"


class ConflictError(ApplicationError):
    code = "conflict"


class BudgetError(ApplicationError):
    code = "budget_exceeded"


class UnknownOutcomeError(ApplicationError):
    code = "outcome_unknown"
