"""Domain-specific exception hierarchy for the application."""


class ApplicationError(Exception):
    """Base exception for all application errors."""


class ConfigurationError(ApplicationError):
    """Raised when configuration file is missing, malformed, or invalid."""


class DataError(ApplicationError):
    """Base exception for data processing errors."""


class DataImportError(DataError):
    """Raised when input data cannot be opened, read, or parsed."""


class RecordValidationError(DataError):
    """Raised when a single record fails domain or schema validation."""

    def __init__(
        self,
        message: str,
        *,
        line_number: int | None = None,
        field: str | None = None,
    ) -> None:
        super().__init__(message)
        self.line_number = line_number
        self.field = field


class DataExportError(DataError):
    """Raised when output data cannot be serialized or atomically written."""
