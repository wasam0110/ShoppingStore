"""
Standardized API response builders.

Success:  {"success": true, "data": {}, "message": "..."}
Error:    {"success": false, "error": {"code": "...", "message": "..."}}
"""

from typing import Any

from fastapi import Response
from fastapi.responses import JSONResponse


def success_response(
    data: Any = None,
    message: str = "Operation successful",
    status_code: int = 200,
) -> dict:
    """Build a standard success response dict."""
    return {
        "success": True,
        "data": data,
        "message": message,
    }


def error_response(
    message: str,
    code: str = "ERROR",
    details: Any = None,
    status_code: int = 400,
) -> JSONResponse:
    """Build a standard error JSON response."""
    body: dict[str, Any] = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
        },
    }
    if details is not None:
        body["error"]["details"] = details

    return JSONResponse(status_code=status_code, content=body)


def paginated_response(
    items: list,
    total: int,
    page: int,
    limit: int,
    message: str = "Items retrieved successfully",
) -> dict:
    """Build a paginated success response."""
    import math
    total_pages = math.ceil(total / limit) if limit > 0 else 0

    return {
        "success": True,
        "data": {
            "items": items,
            "pagination": {
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": total_pages,
            },
        },
        "message": message,
    }
