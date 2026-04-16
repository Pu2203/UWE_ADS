"""Custom exceptions for PAMS.
Author: Aceline - 24019399
"""


class PAMSError(Exception):
    """Base exception for all PAMS errors."""
    pass


class ValidationError(PAMSError):
    """Raised when user input fails validation."""
    pass


class DuplicateError(PAMSError):
    """Raised when a unique constraint would be violated (e.g. duplicate NI)."""
    pass


class NotFoundError(PAMSError):
    """Raised when a requested entity doesn't exist."""
    pass