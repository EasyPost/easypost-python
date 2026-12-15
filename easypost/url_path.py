from typing import Any
from urllib.parse import quote

from easypost.constant import INVALID_PATH_PARAMETER_ERROR
from easypost.errors import InvalidParameterError


def encode_path_segment(value: Any) -> str:
    """Encode a caller-supplied value (usually an object ID) so it stays a single URL path segment.

    `quote(..., safe="")` escapes `/`, `?`, `#` and `%`, but leaves `.` alone, so the dot
    segments `.` and `..` (and the empty string) are rejected outright. Without this, an ID
    such as `../api_keys/ak_123` would be resolved by the HTTP stack into a different API path.
    """
    segment = str(value)
    if segment in ("", ".", ".."):
        raise InvalidParameterError(INVALID_PATH_PARAMETER_ERROR.format(segment))
    return quote(segment, safe="")
