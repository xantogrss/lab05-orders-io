"""Custom exception hierarchy for the application."""


class ApplicationError(Exception):
    """Base application error."""


class ConfigurationError(ApplicationError):
    """Configuration is invalid or missing."""


class DataError(ApplicationError):
    """Base data error."""


class DataValidationError(DataError):
    """Data validation failed."""


class DataImportError(DataError):
    """Input data cannot be imported."""


class DataExportError(DataError):
    """Output cannot be written."""


class RecordValidationError(DataValidationError):
    """Single record validation error with line and field context."""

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