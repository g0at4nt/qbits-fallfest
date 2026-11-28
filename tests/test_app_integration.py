"""
Integration tests for FastAPI endpoints: QKD exchange, messaging, and circuit inspection.
"""

from fastapi.testclient import TestClient
from backend.app import app, key_manager

client = TestClient(app)


def setup_function():
    """Reset key manager before each test."""
    key_manager.reset()


def test_status_endpoint():
    """Verify /api/qkd/status returns expected schema."""
    resp = client.get("/api/qkd/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "available_bytes" in data
    assert "available_bits" in data
    assert "telemetry" in data


def test_qkd_exchange_clean_deposits_keys():
    """Verify QKD exchange with Eve=0% succeeds and deposits keys."""
    payload = {
        "num_qubits": 64,
        "eve_intercept_prob": 0.0,
        "privacy_amplification": True,
        "stream_events": False,
    }
    resp = client.post("/api/qkd/exchange", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["aborted"] is False
    assert data["security_status"] == "SECURE"
    assert data["qber"] == 0.0
    assert data["deposit"]["bytes_added"] > 0
    assert key_manager.available_bytes > 0


def test_qkd_exchange_eavesdropping_aborts():
    """Verify QKD exchange with Eve=100% detects breach and deposits no keys."""
    payload = {
        "num_qubits": 128,
        "eve_intercept_prob": 1.0,
        "privacy_amplification": True,
        "stream_events": False,
    }
    resp = client.post("/api/qkd/exchange", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["aborted"] is True
    assert data["security_status"] == "ABORT_EAVESDROPPER_DETECTED"
    assert data["qber"] > 0.11
    assert data["deposit"]["bytes_added"] == 0


def test_messaging_with_otp_and_aes():
    """Verify end-to-end messaging using both OTP and AES-256-GCM."""
    # First generate sufficient quantum keys (512 qubits yields ~32 bytes)
    client.post("/api/qkd/exchange", json={
        "num_qubits": 512,
        "eve_intercept_prob": 0.0,
        "privacy_amplification": True,
        "stream_events": False,
    })
    assert key_manager.available_bytes >= 10

    # 1. Test OTP messaging
    otp_resp = client.post("/api/message/send", json={
        "sender": "Alice",
        "text": "Hello Bob!",
        "cipher_mode": "OTP",
    })
    assert otp_resp.status_code == 200
    otp_data = otp_resp.json()
    assert otp_data["cipher_mode"] == "OTP"
    assert otp_data["decrypted_text"] == "Hello Bob!"
    assert "ciphertext_hex" in otp_data
    assert "eve_garbled_view" in otp_data

    # Generate keys across rounds until 32 bytes are banked for AES-256
    while key_manager.available_bytes < 32:
        client.post("/api/qkd/exchange", json={
            "num_qubits": 512,
            "eve_intercept_prob": 0.0,
            "privacy_amplification": False,
            "stream_events": False,
        })
    assert key_manager.available_bytes >= 32

    # 2. Test AES-256-GCM messaging
    aes_resp = client.post("/api/message/send", json={
        "sender": "Alice",
        "text": "Top secret AES transmission",
        "cipher_mode": "AES-256-GCM",
    })
    assert aes_resp.status_code == 200
    aes_data = aes_resp.json()
    assert aes_data["cipher_mode"] == "AES-256-GCM"
    assert aes_data["decrypted_text"] == "Top secret AES transmission"
    assert aes_data["integrity_verified"] is True
    assert "auth_tag_hex" in aes_data

    # 3. Test ML-KEM-768 messaging
    while key_manager.available_bytes < 32:
        client.post("/api/qkd/exchange", json={
            "num_qubits": 512,
            "eve_intercept_prob": 0.0,
            "privacy_amplification": False,
            "stream_events": False,
        })
    mlkem_resp = client.post("/api/message/send", json={
        "sender": "Alice",
        "text": "Post-Quantum lattice message",
        "cipher_mode": "ML-KEM-768",
    })
    assert mlkem_resp.status_code == 200
    mlkem_data = mlkem_resp.json()
    assert mlkem_data["cipher_mode"] == "ML-KEM-768"
    assert mlkem_data["decrypted_text"] == "Post-Quantum lattice message"
    assert mlkem_data["integrity_verified"] is True
    assert mlkem_data["kem_bytes_count"] == 1088
    assert "kem_ciphertext_hex" in mlkem_data



def test_circuit_inspection_endpoint():
    """Verify /api/qkd/circuit generates ASCII circuit diagram."""
    payload = {
        "alice_bit": 1,
        "alice_basis": "X",
        "eve_intercepted": True,
        "eve_basis": "Z",
        "bob_basis": "X",
    }
    resp = client.post("/api/qkd/circuit", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "circuit_ascii" in data
    assert "photon" in data["circuit_ascii"]


def test_bob_to_alice_reply_messaging():
    """Verify true bi-directional messaging from Bob to Alice."""
    # Ensure keys are available
    while key_manager.available_bytes < 32:
        client.post("/api/qkd/exchange", json={
            "num_qubits": 256,
            "eve_intercept_prob": 0.0,
            "privacy_amplification": True,
            "stream_events": False,
        })

    resp = client.post("/api/message/send", json={
        "sender": "Bob",
        "text": "Roger that Alice!",
        "cipher_mode": "OTP",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["sender"] == "Bob"
    assert data["recipient"] == "Alice"
    assert data["decrypted_text"] == "Roger that Alice!"


def test_seeded_qkd_exchange_determinism():
    """Verify deterministic QKD exchange results when seed is provided."""
    resp1 = client.post("/api/qkd/exchange", json={
        "num_qubits": 64,
        "eve_intercept_prob": 0.25,
        "seed": 4242,
        "privacy_amplification": False,
        "stream_events": False,
    })
    assert resp1.status_code == 200
    data1 = resp1.json()

    resp2 = client.post("/api/qkd/exchange", json={
        "num_qubits": 64,
        "eve_intercept_prob": 0.25,
        "seed": 4242,
        "privacy_amplification": False,
        "stream_events": False,
    })
    assert resp2.status_code == 200
    data2 = resp2.json()

    assert data1["sifted_count"] == data2["sifted_count"]
    assert data1["qber"] == data2["qber"]
    assert data1["test_errors"] == data2["test_errors"]


def test_plaintext_toggle_unencrypted_messaging():
    """Verify that when encryption is turned OFF (PLAINTEXT), messaging succeeds without consuming keys, and Eve sees cleartext."""
    # Reset keys to 0 to prove plaintext does not require quantum keys
    client.post("/api/qkd/reset")
    assert key_manager.available_bytes == 0

    resp = client.post("/api/message/send", json={
        "sender": "Alice",
        "text": "Hello Bob over unencrypted channel!",
        "cipher_mode": "PLAINTEXT",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["cipher_mode"] == "PLAINTEXT"
    assert data["key_bytes_used"] == 0
    assert data["decrypted_text"] == "Hello Bob over unencrypted channel!"
    assert "[CLEARTEXT SNIFFED]" in data["eve_garbled_view"]
    assert "Hello Bob over unencrypted channel!" in data["eve_garbled_view"]

    # Also test cipher_mode="OFF"
    resp_off = client.post("/api/message/send", json={
        "sender": "Bob",
        "text": "Roger Alice unencrypted!",
        "cipher_mode": "OFF",
    })
    assert resp_off.status_code == 200
    data_off = resp_off.json()
    assert data_off["cipher_mode"] == "PLAINTEXT"
    assert data_off["key_bytes_used"] == 0


def test_active_session_key_and_per_message_eavesdrop_discard():
    """Verify session key reuse across messages, and that eavesdropping on a message causes immediate key discard."""
    # 1. Establish session key via clean BB84 round
    exch = client.post("/api/qkd/exchange", json={
        "num_qubits": 128,
        "eve_intercept_prob": 0.0,
        "privacy_amplification": True,
        "stream_events": False,
    })
    assert exch.status_code == 200
    assert key_manager.session_key_active is True

    # 2. Transmit multiple messages using the same active session key
    for i in range(3):
        msg = client.post("/api/message/send", json={
            "sender": "Alice",
            "text": f"Session message number {i}",
            "cipher_mode": "ML-KEM-768",
            "eve_intercept_prob": 0.0,
        })
        assert msg.status_code == 200
        assert msg.json()["session_key_active"] is True
        assert msg.json()["decrypted_text"] == f"Session message number {i}"

    # 3. Transmit a message while Eve is intercepting (100% intercept probability)
    intercepted_resp = client.post("/api/message/send", json={
        "sender": "Alice",
        "text": "Secret under eavesdrop attack",
        "cipher_mode": "ML-KEM-768",
        "eve_intercept_prob": 1.0,
    })
    assert intercepted_resp.status_code == 400
    assert intercepted_resp.json()["detail"]["error"] == "EAVESDROPPING_DETECTED_KEY_DISCARDED"
    assert key_manager.session_key_active is False
    assert key_manager.session_key_compromised is True

    # 4. Subsequent encrypted send attempts are blocked because the key was discarded
    blocked_resp = client.post("/api/message/send", json={
        "sender": "Alice",
        "text": "Attempted send with discarded key",
        "cipher_mode": "ML-KEM-768",
        "eve_intercept_prob": 0.0,
    })
    assert blocked_resp.status_code == 400
    assert blocked_resp.json()["detail"]["error"] == "SESSION_KEY_COMPROMISED"


