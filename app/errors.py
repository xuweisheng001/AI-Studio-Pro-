"""统一错误码与异常。"""
from __future__ import annotations


class AppError(Exception):
    code = "INTERNAL_ERROR"
    message = "internal error"
    http_status = 500

    def __init__(self, message: str | None = None) -> None:
        self.message = message or self.message
        super().__init__(self.message)

    def to_dict(self) -> dict:
        return {"code": self.code, "message": self.message}


class ValidationError(AppError):
    code = "VALIDATION_ERROR"
    http_status = 400


class IdempotencyConflict(AppError):
    code = "IDEMPOTENCY_CONFLICT"
    http_status = 409


class BusinessRuleError(AppError):
    code = "BUSINESS_RULE_ERROR"
    http_status = 422


class UpstreamUnavailable(AppError):
    code = "UPSTREAM_UNAVAILABLE"
    http_status = 503


class UnsafeParams(AppError):
    code = "UNSAFE_PARAMS"
    http_status = 422


class ToolError(AppError):
    code = "TOOL_ERROR"
    http_status = 500


class CircuitOpenError(AppError):
    code = "CIRCUIT_OPEN"
    http_status = 503
