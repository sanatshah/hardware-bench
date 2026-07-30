"""Extract structured answers from agent replies."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, Optional, Tuple

JSON_FENCE_RE = re.compile(
    r"```(?:json)?\s*(\{.*?\})\s*```",
    re.DOTALL | re.IGNORECASE,
)


def extract_json_fence(reply: str) -> Tuple[Optional[Dict[str, Any]], Optional[str]]:
    matches = JSON_FENCE_RE.findall(reply)
    if not matches:
        return None, "missing_json_fence"
    raw = matches[-1]
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as err:
        return None, f"invalid_json: {err}"
    if not isinstance(parsed, dict):
        return None, "json_not_object"
    return parsed, None
