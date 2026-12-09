"""Gestionnaire d'exceptions DRF conforme au contrat d'interface du DAT."""

from typing import Any

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

from ecoreno.exceptions import (
    BusinessRuleError,
    InvalidTransitionError,
    PermissionDeniedError,
    ResourceNotFoundError,
)


def custom_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """
    Transforme les exceptions métiers et DRF au format :
        {code, message}.
    """
    if isinstance(exc, InvalidTransitionError):
        return Response(
            {"code": "INVALID_TRANSITION", "message": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, BusinessRuleError):
        return Response(
            {"code": "BUSINESS_RULE_VIOLATION", "message": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if isinstance(exc, PermissionDeniedError):
        return Response(
            {"code": "FORBIDDEN", "message": str(exc)},
            status=status.HTTP_403_FORBIDDEN,
        )
    if isinstance(exc, ResourceNotFoundError):
        return Response(
            {"code": "NOT_FOUND", "message": str(exc)},
            status=status.HTTP_404_NOT_FOUND,
        )
    response = exception_handler(exc, context)
    if response is not None:
        code_map = {
            400: "VALIDATION_ERROR",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            405: "METHOD_NOT_ALLOWED",
        }
        code = code_map.get(response.status_code, "API_ERROR")
        detail = response.data
        message = detail.get("detail", str(detail)) if isinstance(detail, dict) else str(detail)
        response.data = {"code": code, "message": str(message)}
    return response
