"""
Unit tests for CryptoEngine: OTP XOR and AES-256-GCM.
"""

import pytest
from backend.crypto_engine import CryptoEngine
from backend.key_manager import InsufficientKeyError


def test_otp_roundtrip_encryption_decryption():
    """Verify bitwise XOR OTP encryption and decryption recovers exact plaintext."""
    plaintext = "Quantum Whisper Secret Directive #42"
    key = b"A" * len(plaintext.encode('utf-8'))

    enc = CryptoEngine.encrypt_otp(plaintext, key)
    assert enc["cipher_mode"] == "OTP"
    assert enc["ciphertext_hex"] != plaintext.encode('utf-8').hex()

    dec = CryptoEngine.decrypt_otp(enc["ciphertext_hex"], key)
    assert dec["decrypted_text"] == plaintext
    assert dec["valid"] is True


def test_otp_insufficient_key_rejection():
    """Verify OTP raises InsufficientKeyError when key is shorter than message."""
    plaintext = "Long secret message requiring many bytes"
    short_key = b"short"

    with pytest.raises(InsufficientKeyError):
        CryptoEngine.encrypt_otp(plaintext, short_key)


def test_aes_gcm_roundtrip():
    """Verify authenticated AES-256-GCM encryption and decryption with tag validation."""
    plaintext = "Confidential Top Secret Payload"
    key_32 = b"\x01" * 32

    enc = CryptoEngine.encrypt_aes_gcm(plaintext, key_32)
    assert enc["cipher_mode"] == "AES-256-GCM"
    assert "nonce_hex" in enc
    assert "payload_hex" in enc

    dec = CryptoEngine.decrypt_aes_gcm(enc["payload_hex"], enc["nonce_hex"], key_32)
    assert dec["valid"] is True
    assert dec["auth_tag_verified"] is True
    assert dec["decrypted_text"] == plaintext


def test_aes_gcm_tamper_detection():
    """Verify tampering with ciphertext fails GCM authentication."""
    plaintext = "Tamper Proof Data"
    key_32 = b"\x02" * 32

    enc = CryptoEngine.encrypt_aes_gcm(plaintext, key_32)
    # Tamper with first byte of ciphertext payload
    tampered_bytes = bytearray.fromhex(enc["payload_hex"])
    tampered_bytes[0] ^= 0xFF
    tampered_hex = tampered_bytes.hex()

    dec = CryptoEngine.decrypt_aes_gcm(tampered_hex, enc["nonce_hex"], key_32)
    assert dec["valid"] is False
    assert dec["auth_tag_verified"] is False
    assert "AUTHENTICATION FAILED" in dec["decrypted_text"]


def test_eve_garble():
    """Verify Eve garble obfuscation."""
    raw_hex = "0001020304050607"
    garbled = CryptoEngine.eve_intercept_garble(raw_hex)
    assert len(garbled) > 0


def test_ml_kem_roundtrip():
    """Verify Post-Quantum ML-KEM-768 hybrid encryption and decapsulation."""
    plaintext = "Post-Quantum Secure Lattice Transmission (FIPS 203)"
    qkd_key_32 = b"\x07" * 32

    enc = CryptoEngine.encrypt_ml_kem(plaintext, recipient_name="Bob", qkd_key_bytes=qkd_key_32)
    assert enc["cipher_mode"] == "ML-KEM-768"
    assert enc["kem_bytes_count"] == 1088
    assert "kem_ciphertext_hex" in enc
    assert "payload_hex" in enc
    assert "nonce_hex" in enc

    dec = CryptoEngine.decrypt_ml_kem(
        payload_hex=enc["payload_hex"],
        kem_ciphertext_hex=enc["kem_ciphertext_hex"],
        nonce_hex=enc["nonce_hex"],
        recipient_name="Bob",
        qkd_key_bytes=qkd_key_32,
    )
    assert dec["valid"] is True
    assert dec["auth_tag_verified"] is True
    assert dec["decrypted_text"] == plaintext


def test_ml_kem_tamper_detection():
    """Verify tampering with ML-KEM encapsulation or payload fails decryption."""
    plaintext = "Lattice Encapsulation Tamper Test"
    qkd_key_32 = b"\x09" * 32

    enc = CryptoEngine.encrypt_ml_kem(plaintext, recipient_name="Alice", qkd_key_bytes=qkd_key_32)
    # Corrupt payload
    tampered_payload = bytearray.fromhex(enc["payload_hex"])
    tampered_payload[0] ^= 0x55

    dec = CryptoEngine.decrypt_ml_kem(
        payload_hex=tampered_payload.hex(),
        kem_ciphertext_hex=enc["kem_ciphertext_hex"],
        nonce_hex=enc["nonce_hex"],
        recipient_name="Alice",
        qkd_key_bytes=qkd_key_32,
    )
    assert dec["valid"] is False
    assert dec["auth_tag_verified"] is False

