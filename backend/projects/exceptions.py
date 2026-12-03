import logging

from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


class Conflict(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = "The requested resource conflicts with existing data."
    default_code = "conflict"


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        logger.error("Unhandled API exception", exc_info=(type(exc), exc, exc.__traceback__))
        from rest_framework.response import Response
        from rest_framework import status

        return Response(
            {"success": False, "message": "An unexpected error occurred."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    response.data = {
        "success": False,
        "message": response.data.get("detail", "Request failed.") if isinstance(response.data, dict) else "Request failed.",
        "details": response.data if not (isinstance(response.data, dict) and "detail" in response.data) else None,
    }
    if response.data["details"] is None:
        response.data.pop("details")
    return response
