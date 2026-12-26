"""Tests for the FLUX-Certify command line interface."""
import json

from click.testing import CliRunner

from flux_certify.cli import main
from flux_certify.cert import certify


def run(*args):
    """Invoke the CLI and return the result."""
    return CliRunner().invoke(main, list(args))


def test_compile_prints_the_guard_hash_and_ops():
    """The compile command reports the guard, its hash and the op count."""
    result = run("compile", "speed > 5")
    assert result.exit_code == 0
    assert "GUARD: speed > 5" in result.output
    assert "HASH: 0x" in result.output
    assert "OPS:" in result.output


def test_compile_prints_the_assembly():
    """The compile command prints the FLUX-C assembly."""
    result = run("compile", "speed > 5")
    assert "FLUX-C Assembly:" in result.output
    assert "HALT" in result.output


def test_prove_prints_a_certificate_as_json():
    """The prove command emits a certificate that parses as JSON."""
    result = run("prove", "speed > 5")
    assert result.exit_code == 0
    payload = json.loads(result.output)
    assert payload["constraint"] == "speed > 5"
    assert payload["verified"] is True


def test_certify_reports_the_certificate_as_valid():
    """A freshly signed certificate is reported as valid."""
    result = run("certify", "speed > 5")
    assert result.exit_code == 0
    assert "Certificate verified: VALID" in result.output


def test_verify_accepts_a_valid_certificate_file(tmp_path):
    """The verify command accepts a certificate it wrote itself."""
    cert_file = tmp_path / "cert.json"
    cert_file.write_text(json.dumps(certify("speed > 5")), encoding="utf-8")
    result = run("verify", str(cert_file))
    assert result.exit_code == 0
    assert "Certificate VALID" in result.output
    assert "speed > 5" in result.output


def test_verify_rejects_a_tampered_certificate_file(tmp_path):
    """A certificate whose constraint was edited must not verify."""
    cert = certify("speed > 5")
    cert["constraint"] = "speed > 500"
    cert_file = tmp_path / "cert.json"
    cert_file.write_text(json.dumps(cert), encoding="utf-8")
    result = run("verify", str(cert_file))
    assert result.exit_code == 0
    assert "Certificate INVALID" in result.output


def test_examples_lists_the_shipped_examples():
    """The examples command lists the example guards."""
    result = run("examples")
    assert result.exit_code == 0
    assert "battery_temp" in result.output


def test_keygen_prints_a_public_key_and_a_warning():
    """The keygen command prints both keys and a warning."""
    result = run("keygen")
    assert result.exit_code == 0
    assert "Public key:" in result.output
    assert "Secret seed:" in result.output
    assert "WARNING" in result.output


def test_status_reports_the_theorem():
    """The status command reports the theorem and the proven status."""
    result = run("status", "speed > 5")
    assert result.exit_code == 0
    assert "Theorem:" in result.output
    assert "[PROVEN]" in result.output
