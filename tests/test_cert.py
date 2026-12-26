"""Tests for the FLUX-Certify core certification logic."""
import hashlib

from flux_certify.cert import (
    GUARD_EXAMPLES,
    certify,
    compile_guard,
    generate_keypair,
    prove_guard,
    verify_cert,
)


def test_compile_guard_is_deterministic():
    """The same guard must always compile to the same bytecode and hash."""
    guard = "battery_temp in [15, 55] with priority HIGH"
    first = compile_guard(guard)
    second = compile_guard(guard)
    assert first == second
    assert first["guard"] == guard


def test_compile_guard_hash_matches_the_guard_text():
    """The reported hash is the documented prefix of the guard's SHA-256."""
    guard = "sonar_frequency in [10, 50] when depth < 100"
    result = compile_guard(guard)
    expected = "0x" + hashlib.sha256(guard.encode()).hexdigest()[:8].upper()
    assert result["guard_hash"] == expected


def test_compile_guard_emits_load_imm_then_verify_then_halt():
    """Bytecode is one LOAD_IMM per word, then VERIFY_GUARD, then HALT."""
    result = compile_guard("speed > 5")
    ops = result["bytecode"]
    assert ops[0].startswith("LOAD_IMM")
    assert ops[-2].startswith("VERIFY_GUARD")
    assert ops[-1].startswith("HALT")
    assert result["ops"] == len(ops)
    assert result["asm"] == "\n".join(ops)


def test_compile_guard_caps_the_number_of_immediates():
    """At most eight words are compiled, so a long guard cannot blow up."""
    guard = " ".join(f"w{i}" for i in range(50))
    result = compile_guard(guard)
    loads = [op for op in result["bytecode"] if op.startswith("LOAD_IMM")]
    assert len(loads) == 8
    assert result["ops"] == 10


def test_compile_guard_of_an_empty_guard_is_still_valid_bytecode():
    """An empty guard still produces a terminated program."""
    result = compile_guard("")
    assert result["bytecode"] == [
        "VERIFY_GUARD                  ; verify constraint",
        "HALT                          ; end",
    ]
    assert result["ops"] == 2


def test_prove_guard_reports_the_same_hash_as_compile_guard():
    """The proof and the bytecode must agree on which guard they describe."""
    guard = "deceleration in [0.1, 0.8] when speed > 5"
    assert prove_guard(guard)["guard_hash"] == compile_guard(guard)["guard_hash"]


def test_prove_guard_is_claimed_proven_and_is_unique_per_call():
    """Each proof gets its own task id but the same proven status."""
    first = prove_guard("speed > 5")
    second = prove_guard("speed > 5")
    assert first["verified"] is True
    assert first["theorem_status"] == "[PROVEN]"
    assert first["task_id"] != second["task_id"]


def test_certify_attaches_a_signer_and_a_signature():
    """A certificate is the proof plus a signer and a signature."""
    cert = certify("speed > 5")
    assert cert["signer"] == "FLUX-Certify-0.1.0"
    assert len(cert["signature"]) == 32
    assert cert["verified"] is True


def test_certify_honours_an_explicit_signer():
    """The signer is part of what gets signed."""
    cert = certify("speed > 5", signer_id="someone-else")
    assert cert["signer"] == "someone-else"
    assert verify_cert(cert) is True


def test_verify_cert_accepts_a_freshly_made_certificate():
    """A certificate produced by certify() verifies."""
    assert verify_cert(certify("speed > 5")) is True


def test_verify_cert_rejects_a_certificate_missing_a_required_field():
    """Every required field must be present."""
    cert = certify("speed > 5")
    for field in ("task_id", "constraint", "guard_hash", "verified", "prover", "theorem_status"):
        broken = dict(cert)
        broken.pop(field)
        assert verify_cert(broken) is False, field


def test_verify_cert_rejects_a_certificate_whose_verified_flag_is_false():
    """A proof that is not verified is not a valid certificate."""
    cert = certify("speed > 5")
    broken = dict(cert)
    broken["verified"] = False
    assert verify_cert(broken) is False


def test_verify_cert_rejects_a_tampered_constraint():
    """The signature covers the constraint: editing it must invalidate the cert."""
    cert = certify("speed > 5")
    tampered = dict(cert)
    tampered["constraint"] = "speed > 500"
    assert verify_cert(tampered) is False


def test_verify_cert_rejects_a_tampered_signer():
    """The signature covers the signer as well."""
    cert = certify("speed > 5")
    tampered = dict(cert)
    tampered["signer"] = "someone-else"
    assert verify_cert(tampered) is False


def test_verify_cert_accepts_an_unsigned_proof():
    """A proof carries no signature; only its structure is checked."""
    assert verify_cert(prove_guard("speed > 5")) is True


def test_generate_keypair_returns_distinct_secrets():
    """Two generated keypairs must not share a secret."""
    first = generate_keypair()
    second = generate_keypair()
    assert first["secret"] != second["secret"]
    assert len(first["secret"]) == 64


def test_generate_keypair_public_key_derives_from_the_secret():
    """The public key is the documented digest of the secret seed."""
    keys = generate_keypair()
    expected = hashlib.sha256(keys["secret"].encode()).hexdigest()[:32]
    assert keys["public"] == expected


def test_generate_keypair_public_key_is_32_hex_characters():
    """The public key is a fixed-width hex digest."""
    keys = generate_keypair()
    assert len(keys["public"]) == 32
    int(keys["public"], 16)


def test_guard_examples_all_compile_and_verify():
    """Every shipped example must be usable."""
    for guard in GUARD_EXAMPLES:
        assert compile_guard(guard)["ops"] > 0
        assert verify_cert(certify(guard)) is True
