"""
Unit tests for KeyManager: privacy amplification, buffer updates, and consumption accounting.
"""

import pytest
from backend.key_manager import KeyManager, InsufficientKeyError


def test_key_manager_deposit_and_consume():
    """Verify key deposit when round is secure and consumption synchronization."""
    km = KeyManager()
    assert km.available_bytes == 0
    assert km.available_bits == 0

    # Simulate 64 raw matching bits
    alice_bits = [1, 0, 1, 1, 0, 0, 1, 0] * 8
    bob_bits = list(alice_bits)

    res = km.deposit_round(
        raw_bits_alice=alice_bits,
        raw_bits_bob=bob_bits,
        qber=0.0,
        aborted=False,
        apply_privacy_amplification=True,
        qubits_count=128,
        sifted_count=64,
    )

    assert res["success"] is True
    assert res["bytes_added"] > 0
    assert km.available_bytes == res["bytes_added"]

    # Consume 2 bytes
    alice_key, bob_key = km.consume_key_bytes(2)
    assert len(alice_key) == 2
    assert len(bob_key) == 2
    assert alice_key == bob_key
    assert km.available_bytes == res["bytes_added"] - 2


def test_key_manager_abort_on_eavesdropping():
    """Verify aborted rounds deposit zero keys and record breach telemetry."""
    km = KeyManager()
    res = km.deposit_round(
        raw_bits_alice=[1, 1, 0, 0],
        raw_bits_bob=[1, 0, 1, 0],
        qber=0.25,
        aborted=True,
        apply_privacy_amplification=True,
        qubits_count=128,
        sifted_count=64,
    )

    assert res["success"] is False
    assert res["bytes_added"] == 0
    assert km.available_bytes == 0
    assert km.telemetry.aborted_rounds == 1
    assert km.telemetry.eavesdropping_breaches_detected == 1


def test_key_manager_insufficient_keys_exception():
    """Verify exception raised when requesting more keys than buffered."""
    km = KeyManager()
    with pytest.raises(InsufficientKeyError):
        km.consume_key_bytes(10)


def test_key_manager_privacy_amplification_leakage_subtraction():
    """Verify that classical parity bits leaked during Cascade reduce secret key output."""
    km = KeyManager()
    alice_bits = [1, 0, 1, 1, 0, 0, 1, 0] * 12  # 96 bits

    # Without leakage:
    key_no_leak = km.amplify_privacy(alice_bits, qber=0.03, parity_bits_leaked=0)
    # With 32 bits of leaked parity equations:
    key_with_leak = km.amplify_privacy(alice_bits, qber=0.03, parity_bits_leaked=32)

    assert len(key_no_leak) > len(key_with_leak)
