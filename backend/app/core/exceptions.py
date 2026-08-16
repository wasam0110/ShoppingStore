"""
Centralized exception hierarchy for the Fashion Store API.
All application exceptions derive from AppException.
HTTP exceptions are translated in the exception handlers.
"""

from typing import Any


class AppException(Exception):
    """Base application exception."""

    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        status_code: int = 500,
        details: Any = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        super().__init__(message)


# ===========================
# Authentication / Authorization
# ===========================

class AuthenticationError(AppException):
    def __init__(self, message: str = "Authentication required", details: Any = None):
        super().__init__(
            message=message,
            code="AUTHENTICATION_REQUIRED",
            status_code=401,
            details=details,
        )


class InvalidTokenError(AppException):
    def __init__(self, message: str = "Invalid or expired token", details: Any = None):
        super().__init__(
            message=message,
            code="INVALID_TOKEN",
            status_code=401,
            details=details,
        )


class PermissionDeniedError(AppException):
    def __init__(self, message: str = "Permission denied", details: Any = None):
        super().__init__(
            message=message,
            code="PERMISSION_DENIED",
            status_code=403,
            details=details,
        )


class AdminRequiredError(AppException):
    def __init__(self, message: str = "Admin access required", details: Any = None):
        super().__init__(
            message=message,
            code="ADMIN_REQUIRED",
            status_code=403,
            details=details,
        )


# ===========================
# Resource Errors
# ===========================

class NotFoundError(AppException):
    def __init__(self, resource: str = "Resource", resource_id: Any = None):
        message = f"{resource} not found"
        if resource_id:
            message = f"{resource} '{resource_id}' not found"
        super().__init__(
            message=message,
            code=f"{resource.upper().replace(' ', '_')}_NOT_FOUND",
            status_code=404,
        )


class ConflictError(AppException):
    def __init__(self, message: str, code: str = "CONFLICT", details: Any = None):
        super().__init__(
            message=message,
            code=code,
            status_code=409,
            details=details,
        )


class ValidationError(AppException):
    def __init__(self, message: str, details: Any = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            status_code=422,
            details=details,
        )


# ===========================
# Business Logic Errors
# ===========================

class InsufficientStockError(AppException):
    def __init__(self, variant_id: str | None = None, available: int = 0, requested: int = 0):
        message = "Insufficient stock available"
        if available is not None:
            message = f"Only {available} items available"
        super().__init__(
            message=message,
            code="INSUFFICIENT_STOCK",
            status_code=409,
            details={"variant_id": variant_id, "available": available, "requested": requested},
        )


class CartError(AppException):
    def __init__(self, message: str, code: str = "CART_ERROR"):
        super().__init__(message=message, code=code, status_code=400)


class CheckoutError(AppException):
    def __init__(self, message: str, code: str = "CHECKOUT_ERROR", details: Any = None):
        super().__init__(message=message, code=code, status_code=400, details=details)


class PaymentError(AppException):
    def __init__(self, message: str, code: str = "PAYMENT_ERROR", details: Any = None):
        super().__init__(message=message, code=code, status_code=402, details=details)


class OrderError(AppException):
    def __init__(self, message: str, code: str = "ORDER_ERROR"):
        super().__init__(message=message, code=code, status_code=400)


class CouponError(AppException):
    def __init__(self, message: str, code: str = "COUPON_ERROR"):
        super().__init__(message=message, code=code, status_code=400)


class ReviewError(AppException):
    def __init__(self, message: str, code: str = "REVIEW_ERROR"):
        super().__init__(message=message, code=code, status_code=400)


class StorageError(AppException):
    def __init__(self, message: str, code: str = "STORAGE_ERROR"):
        super().__init__(message=message, code=code, status_code=500)


class FileValidationError(AppException):
    def __init__(self, message: str):
        super().__init__(message=message, code="FILE_VALIDATION_ERROR", status_code=400)


class RateLimitError(AppException):
    def __init__(self, message: str = "Too many requests. Please try again later."):
        super().__init__(message=message, code="RATE_LIMIT_EXCEEDED", status_code=429)


class ServiceUnavailableError(AppException):
    def __init__(self, service: str = "Service"):
        super().__init__(
            message=f"{service} is temporarily unavailable",
            code="SERVICE_UNAVAILABLE",
            status_code=503,
        )
