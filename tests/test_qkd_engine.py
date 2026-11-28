"""
Unit tests for QKDEngine: BB84 protocol simulation via Qiskit Aer.
"""

import pytest
from backend.qkd_engine import QKDEngine


def test_qkd_no_eavesdropper_perfect_fidelity():
    """When Eve is absent (prob=0.0), matching bases must yield identical bits (QBER = 0.0%)."""
    engine = QKDEngine()
    result = engine.run_qkd_batch(num_qubits=128, eve_intercept_prob=0.0)

    assert result.total_qubits == 128
    assert result.sifted_count > 0
    assert result.test_sample_count > 0
    # In ideal simulation without noise or Eve, QBER must be strictly 0
    assert result.qber == 0.0
    assert result.test_errors_count == 0
    assert not result.aborted
    assert result.security_status == "SECURE"
    assert result.raw_key_length > 0
    # Alice and Bob raw key bits must match identically
    assert result.raw_key_bits_alice == result.raw_key_bits_bob


def test_qkd_eavesdropper_breach_detection():
    """When Eve intercepts 100% of qubits, expected QBER is ~25%, exceeding 11% threshold and aborting."""
    engine = QKDEngine(seed=1337)
    result = engine.run_qkd_batch(num_qubits=256, eve_intercept_prob=1.0)

    assert result.total_qubits == 256
    assert result.sifted_count > 0
    # Theoretical QBER is 25%. In 256 qubits, QBER comfortably exceeds 11%
    assert result.qber > 0.11
    assert result.aborted is True
    assert result.security_status == "ABORT_EAVESDROPPER_DETECTED"
    # When aborted, raw keys must be discarded (empty)
    assert len(result.raw_key_bits_alice) == 0
    assert len(result.raw_key_bits_bob) == 0


def test_qkd_circuit_builder():
    """Verify circuit generation has expected gates."""
    engine = QKDEngine()
    # Alice bit 1 in X basis (|->), Eve intercepts in Z basis, Bob in X basis
    qc, cr_eve, cr_bob = engine.build_qubit_circuit(
        alice_bit=1,
        alice_basis='X',
        eve_intercepted=True,
        eve_basis='Z',
        bob_basis='X',
    )
    ascii_art = qc.draw(output='text').__str__()
    assert "photon" in ascii_art
    assert "eve" in ascii_art
    assert "bob" in ascii_art
    assert "X" in ascii_art
    assert "H" in ascii_art


def test_state_labels():
    """Verify Dirac ket state labels."""
    assert QKDEngine.get_state_label(0, 'Z') == '|0>'
    assert QKDEngine.get_state_label(1, 'Z') == '|1>'
    assert QKDEngine.get_state_label(0, 'X') == '|+>'
    assert QKDEngine.get_state_label(1, 'X') == '|->'
