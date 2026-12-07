import json 
import re
from typing import Any

ALLOWED_VERDICTS = {"NORMAL", "WARNING", "CRITICAL", "SUSPICIOUS"}
REQUIRED_FIELDS = {"verdict", "confidence", "reason"}

class ParseError(ValueError):
    """Raised when raw model output cannot be parsed into a JSON object."""


class ValidationError(ValueError):
    """Raised when parsed JSON violates the expected schema or constraints."""


def parse_response(raw_text: str) -> dict[str, Any]:
    """Parse raw model text into a Python dictionary.

    Handles raw JSON as well as accidental Markdown ```json ... ``` fences.
    Raises ParseError if the output is empty, invalid JSON, or not a JSON object.
    """
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise ParseError("Response text is empty or not a string.")

    cleaned = raw_text.strip()

    # Strip optional markdown code fences if the model included them
    fence_match = re.match(r"^```(?:json)?\s*\n?(.*?)\n?```$", cleaned, flags=re.DOTALL | re.IGNORECASE)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ParseError(f"Invalid JSON: {exc.msg} at pos {exc.pos}") from exc

    if not isinstance(data, dict):
        raise ParseError(f"Expected a JSON object, got {type(data).__name__}.")

    return data


def validate(data: dict[str, Any]) -> dict[str, Any]:
    """Validate schema, types, and value constraints of a parsed classification dict.

    Returns the validated dictionary if valid; raises ValidationError otherwise.
    """
    if not isinstance(data, dict):
        raise ValidationError("Input must be a dictionary.")

    keys = set(data.keys())
    missing = REQUIRED_FIELDS - keys
    if missing:
        raise ValidationError(f"Missing required field(s): {sorted(missing)}")

    extra = keys - REQUIRED_FIELDS
    if extra:
        raise ValidationError(f"Unexpected extra field(s): {sorted(extra)}")

    # Validate verdict
    verdict = data["verdict"]
    if not isinstance(verdict, str) or verdict not in ALLOWED_VERDICTS:
        raise ValidationError(
            f"Invalid verdict {verdict!r}; must be one of {sorted(ALLOWED_VERDICTS)}."
        )

    # Validate confidence (note: bool is a subclass of int in Python, so reject it explicitly)
    confidence = data["confidence"]
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)):
        raise ValidationError(
            f"Invalid confidence type {type(confidence).__name__}; must be a number."
        )
    if not (0.0 <= float(confidence) <= 1.0):
        raise ValidationError(
            f"Confidence {confidence} out of range; must be between 0.0 and 1.0."
        )

    # Validate reason
    reason = data["reason"]
    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError("Reason must be a non-empty string.")

    return {
        "verdict": verdict,
        "confidence": float(confidence),
        "reason": reason.strip(),
    }