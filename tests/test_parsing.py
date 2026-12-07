# tests/test_parsing.py
import pytest
from src.parsing import ParseError, ValidationError, parse_response, validate


# --- parse_response tests ---


def test_parse_valid_raw_json():
    raw = '{"verdict": "NORMAL", "confidence": 0.98, "reason": "Routine health check succeeded."}'
    result = parse_response(raw)
    assert result == {
        "verdict": "NORMAL",
        "confidence": 0.98,
        "reason": "Routine health check succeeded.",
    }


def test_parse_strips_markdown_json_fences():
    raw = '```json\n{"verdict": "CRITICAL", "confidence": 0.95, "reason": "OOM crash."}\n```'
    result = parse_response(raw)
    assert result["verdict"] == "CRITICAL"


def test_parse_strips_plain_fences_and_whitespace():
    raw = '   ```\n{"verdict": "WARNING", "confidence": 0.8, "reason": "High disk usage."}\n```  '
    result = parse_response(raw)
    assert result["verdict"] == "WARNING"


@pytest.mark.parametrize("bad_input", ["", "   ", "\n\t"])
def test_parse_empty_or_whitespace_raises(bad_input):
    with pytest.raises(ParseError, match="empty"):
        parse_response(bad_input)


def test_parse_malformed_json_raises():
    raw = '{"verdict": "NORMAL", "confidence": 0.9,'  # truncated JSON
    with pytest.raises(ParseError, match="Invalid JSON"):
        parse_response(raw)


def test_parse_prose_wrapped_json_raises():
    raw = 'Here is the classification: {"verdict": "NORMAL", "confidence": 0.9, "reason": "OK"}'
    with pytest.raises(ParseError, match="Invalid JSON"):
        parse_response(raw)


def test_parse_non_object_json_raises():
    with pytest.raises(ParseError, match="Expected a JSON object"):
        parse_response('["NORMAL", 0.9, "OK"]')


# --- validate tests ---


@pytest.mark.parametrize("verdict", ["NORMAL", "WARNING", "CRITICAL", "SUSPICIOUS"])
def test_validate_accepts_all_allowed_verdicts(verdict):
    payload = {"verdict": verdict, "confidence": 0.85, "reason": "Valid explanation."}
    validated = validate(payload)
    assert validated["verdict"] == verdict
    assert validated["confidence"] == 0.85


@pytest.mark.parametrize("boundary", [0, 1, 0.0, 1.0])
def test_validate_accepts_confidence_boundaries(boundary):
    payload = {"verdict": "NORMAL", "confidence": boundary, "reason": "Boundary test."}
    validated = validate(payload)
    assert validated["confidence"] == float(boundary)


def test_validate_missing_field_raises():
    payload = {"verdict": "NORMAL", "confidence": 0.9}
    with pytest.raises(ValidationError, match="Missing required field"):
        validate(payload)


def test_validate_extra_field_raises():
    payload = {
        "verdict": "NORMAL",
        "confidence": 0.9,
        "reason": "OK",
        "severity_code": 1,
    }
    with pytest.raises(ValidationError, match="Unexpected extra field"):
        validate(payload)


def test_validate_invalid_verdict_raises():
    payload = {"verdict": "ERROR", "confidence": 0.9, "reason": "Invalid enum value."}
    with pytest.raises(ValidationError, match="Invalid verdict"):
        validate(payload)


def test_validate_lowercase_verdict_raises():
    payload = {"verdict": "normal", "confidence": 0.9, "reason": "Wrong case."}
    with pytest.raises(ValidationError, match="Invalid verdict"):
        validate(payload)


@pytest.mark.parametrize("bad_conf", [-0.01, 1.01, 95])
def test_validate_confidence_out_of_range_raises(bad_conf):
    payload = {"verdict": "WARNING", "confidence": bad_conf, "reason": "Out of bounds."}
    with pytest.raises(ValidationError, match="out of range"):
        validate(payload)


@pytest.mark.parametrize("bad_type", ["0.9", None, True, False, [0.9]])
def test_validate_confidence_wrong_type_raises(bad_type):
    payload = {"verdict": "WARNING", "confidence": bad_type, "reason": "Wrong type."}
    with pytest.raises(ValidationError, match="Invalid confidence type"):
        validate(payload)


@pytest.mark.parametrize("bad_reason", ["", "   ", None, 123])
def test_validate_empty_or_non_string_reason_raises(bad_reason):
    payload = {"verdict": "CRITICAL", "confidence": 0.99, "reason": bad_reason}
    with pytest.raises(ValidationError, match="Reason must be a non-empty string"):
        validate(payload)