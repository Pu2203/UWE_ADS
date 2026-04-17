from __future__ import annotations


class PAMSError(Exception):
    """Base exception for all application-level errors."""


class NotFoundError(PAMSError):
    """Raised when a requested record does not exist."""


class ValidationError(PAMSError):
    """Raised when input data fails business-rule validation."""


class OperationNotAllowedError(PAMSError):
    """Raised when an operation is blocked by a business rule (e.g. deleting an occupied apartment)."""

class DuplicateError(PAMSError):
    """Raised when a unique constraint would be violated (e.g. duplicate NI)."""