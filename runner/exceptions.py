"""Typed domain exceptions for the AESR benchmark engine."""


class AESRError(Exception):
    """Base exception for all AESR benchmark errors."""


class TaskValidationError(AESRError):
    """Raised when a task specification fails schema or reference validation."""


class RepositoryError(AESRError):
    """Raised when git snapshot creation, diffing, or verification fails."""


class EnvironmentError(AESRError):
    """Raised when sandboxed container setup or teardown fails."""


class DockerUnavailableError(EnvironmentError):
    """Raised when Docker isolation is requested without an available Docker runtime."""


class ExecutionTimeoutError(AESRError):
    """Raised when an agent execution exceeds its configured wall-clock limit."""


class EvaluationError(AESRError):
    """Raised when clean-room independent evaluation fails unexpectedly."""


class SecurityViolationError(AESRError):
    """Raised on critical sandbox, tampering, or host-safety violations."""
