"""Input checks shared by the API modules."""
import math
from typing import Annotated

from fastapi import Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import AfterValidator


def check_storable_text(value: str) -> str:
    """PostgreSQL text cannot hold NUL, and a lone surrogate cannot be encoded as UTF-8."""
    if any(c == '\x00' or '\ud800' <= c <= '\udfff' for c in value):
        raise ValueError('Remove the unsupported characters')
    return value


SafeStr = Annotated[str, AfterValidator(check_storable_text)]


def _json_safe(value):
    """A 422 reply repeats the rejected input, which may not be writable as JSON."""
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, str):
        return value.encode('utf-8', 'replace').decode('utf-8')
    if isinstance(value, dict):
        return {_json_safe(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    return value


class SafeRoute(APIRoute):
    """Set on each router, so its 422 replies can always be written."""

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def safe_handler(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as exc:
                raise RequestValidationError(_json_safe(jsonable_encoder(exc.errors()))) from None

        return safe_handler
