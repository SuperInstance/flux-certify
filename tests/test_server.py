"""Tests for the FLUX-Certify HTTP server's request handling."""
import json

from server import parse_request_body


def test_parse_request_body_accepts_a_json_object():
    """A JSON object body is decoded and returned."""
    raw = json.dumps({"guard": "speed > 5"}).encode()
    data, error = parse_request_body(raw)
    assert error is None
    assert data == {"guard": "speed > 5"}


def test_parse_request_body_rejects_malformed_json():
    """A body that is not JSON at all is rejected."""
    data, error = parse_request_body(b"{not json")
    assert data is None
    assert error == "Invalid JSON"


def test_parse_request_body_rejects_invalid_utf8():
    """A body that is not valid UTF-8 is rejected rather than raising."""
    data, error = parse_request_body(b"\xff\xfe\x00")
    assert data is None
    assert error == "Invalid JSON"


def test_parse_request_body_rejects_a_json_array():
    """A JSON array is not a request object and must be rejected."""
    data, error = parse_request_body(b'["speed > 5"]')
    assert data is None
    assert error == "Invalid JSON"


def test_parse_request_body_rejects_a_json_string():
    """A bare JSON string is not a request object and must be rejected."""
    data, error = parse_request_body(b'"speed > 5"')
    assert data is None
    assert error == "Invalid JSON"


def test_parse_request_body_rejects_a_json_number():
    """A bare JSON number is not a request object and must be rejected."""
    data, error = parse_request_body(b"42")
    assert data is None
    assert error == "Invalid JSON"


def test_parse_request_body_rejects_an_empty_body():
    """An empty body is rejected."""
    data, error = parse_request_body(b"")
    assert data is None
    assert error == "Invalid JSON"
