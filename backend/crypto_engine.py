"""
Cryptographic Engine for Quantum Whisper.
Implements ML-KEM-768 (NIST FIPS 203) post-quantum key encapsulation,
AES-256-GCM authenticated encryption, and One-Time Pad operations.
"""

from typing import Dict, Any, Optional
import os
import secrets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from backend.key_manager import InsufficientKeyError


class MLKEMParticipantStore:
    """
    Maintains persistent station key pairs for Alice and Bob for ML-KEM-768 (NIST FIPS 203).
    """

    def __init__(self):
        self._keys: Dict[str, Any] = {}
        self.init_participants(["Alice", "Bob"])

    def init_participants(self, names):
        for name in names:
            priv = mlkem.MLKEM768PrivateKey.generate()
            self._keys[name.lower()] = {
                "private": priv,
                "public": priv.public_key(),
                "public_bytes": priv.public_key().public_bytes_raw(),
            }

    def get_public_key(self, name: str):
        key_data = self._keys.get(name.lower())
        if not key_data:
            priv = mlkem.MLKEM768PrivateKey.generate()
            key_data = {
                "private": priv,
                "public": priv.public_key(),
                "public_bytes": priv.public_key().public_bytes_raw(),
            }
            self._keys[name.lower()] = key_data
        return key_data["public"]

    def get_private_key(self, name: str):
        key_data = self._keys.get(name.lower())
        if not key_data:
            self.get_public_key(name)
            key_data = self._keys.get(name.lower())
        return key_data["private"]


class CryptoEngine:
    """
    Encrypts and decrypts messages using keys harvested from BB84 QKD
    and Post-Quantum ML-KEM-768 lattice cryptography.
    """

    _mlkem_store = MLKEMParticipantStore()

    @classmethod
    def encrypt_ml_kem(
        cls,
        plaintext: str,
        recipient_name: str,
        qkd_key_bytes: bytes,
    ) -> Dict[str, Any]:
        """
        Post-quantum hybrid encryption using ML-KEM-768 (NIST FIPS 203)
        combined with BB84 Quantum Key Distribution key material.
        Consumes 32 bytes (256 bits) from BB84 key reservoir.
        """
        if len(qkd_key_bytes) < 32:
            raise InsufficientKeyError(
                f"ML-KEM-768 hybrid mode requires 32 bytes (256 bits) from the quantum reservoir, "
                f"but only {len(qkd_key_bytes)} bytes were provided."
            )

        recipient_pub = cls._mlkem_store.get_public_key(recipient_name)
        pqc_shared_secret, kem_ciphertext = recipient_pub.encapsulate()

        # Hybrid Key Derivation: combine PQC secret with BB84 quantum key
        hybrid_session_key = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=qkd_key_bytes[:32],
            info=b"QuantumWhisper-ML-KEM-768-Hybrid-KEM-DEM",
        ).derive(pqc_shared_secret)

        nonce = secrets.token_bytes(12)
        aesgcm = AESGCM(hybrid_session_key)
        plain_bytes = plaintext.encode("utf-8")
        encrypted_payload = aesgcm.encrypt(nonce, plain_bytes, associated_data=b"QuantumWhisper-MLKEM768")

        raw_ciphertext = encrypted_payload[:-16]
        auth_tag = encrypted_payload[-16:]

        return {
            "cipher_mode": "ML-KEM-768",
            "plaintext": plaintext,
            "nonce_hex": nonce.hex(),
            "auth_tag_hex": auth_tag.hex(),
            "ciphertext_hex": raw_ciphertext.hex(),
            "payload_hex": encrypted_payload.hex(),
            "kem_ciphertext_hex": kem_ciphertext.hex(),
            "kem_bytes_count": len(kem_ciphertext),
            "key_bytes_used": 32,
            "eve_intercepted_cipher": encrypted_payload.hex(),
        }

    @classmethod
    def decrypt_ml_kem(
        cls,
        payload_hex: str,
        kem_ciphertext_hex: str,
        nonce_hex: str,
        recipient_name: str,
        qkd_key_bytes: bytes,
    ) -> Dict[str, Any]:
        """
        Post-quantum hybrid decapsulation and decryption using ML-KEM-768 (NIST FIPS 203)
        combined with BB84 Quantum Key Distribution key material.
        """
        if len(qkd_key_bytes) < 32:
            raise InsufficientKeyError(
                "ML-KEM-768 hybrid mode requires 32 bytes from the quantum reservoir."
            )

        recipient_priv = cls._mlkem_store.get_private_key(recipient_name)

        try:
            kem_ciphertext = bytes.fromhex(kem_ciphertext_hex)
            nonce = bytes.fromhex(nonce_hex)
            encrypted_data = bytes.fromhex(payload_hex)
        except Exception as e:
            return {
                "cipher_mode": "ML-KEM-768",
                "decrypted_text": "[ML-KEM DECAPSULATION FAILED: INVALID HEX CIPHERTEXT]",
                "valid": False,
                "auth_tag_verified": False,
                "error": str(e),
            }

        try:
            pqc_shared_secret = recipient_priv.decapsulate(kem_ciphertext)
        except Exception as e:
            return {
                "cipher_mode": "ML-KEM-768",
                "decrypted_text": "[ML-KEM DECAPSULATION FAILED: INVALID CIPHERTEXT]",
                "valid": False,
                "auth_tag_verified": False,
                "error": str(e),
            }

        hybrid_session_key = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=qkd_key_bytes[:32],
            info=b"QuantumWhisper-ML-KEM-768-Hybrid-KEM-DEM",
        ).derive(pqc_shared_secret)

        aesgcm = AESGCM(hybrid_session_key)

        try:
            plain_bytes = aesgcm.decrypt(nonce, encrypted_data, associated_data=b"QuantumWhisper-MLKEM768")
            return {
                "cipher_mode": "ML-KEM-768",
                "decrypted_text": plain_bytes.decode("utf-8"),
                "valid": True,
                "auth_tag_verified": True,
            }
        except Exception as e:
            return {
                "cipher_mode": "ML-KEM-768",
                "decrypted_text": "[AUTHENTICATION FAILED: CORRUPTED OR TAMPERED CIPHERTEXT]",
                "valid": False,
                "auth_tag_verified": False,
                "error": str(e),
            }

    @staticmethod
    def encrypt_otp(plaintext: str, key_bytes: bytes) -> Dict[str, Any]:
        """
        One-Time Pad encryption via bitwise XOR.
        Consumes exactly len(plaintext_bytes) of quantum key.
        """
        plain_bytes = plaintext.encode("utf-8")
        if len(key_bytes) < len(plain_bytes):
            raise InsufficientKeyError(
                f"OTP requires exactly {len(plain_bytes)} key bytes for {len(plain_bytes)} message bytes, "
                f"but only {len(key_bytes)} key bytes were supplied."
            )

        cipher_bytes = bytes(p ^ k for p, k in zip(plain_bytes, key_bytes[: len(plain_bytes)]))

        return {
            "cipher_mode": "OTP",
            "plaintext": plaintext,
            "ciphertext_hex": cipher_bytes.hex(),
            "key_used_hex": key_bytes[: len(plain_bytes)].hex(),
            "key_bytes_used": len(plain_bytes),
            "eve_intercepted_cipher": cipher_bytes.hex(),
        }

    @staticmethod
    def decrypt_otp(ciphertext_hex: str, key_bytes: bytes) -> Dict[str, Any]:
        """
        One-Time Pad decryption via bitwise XOR.
        """
        try:
            cipher_bytes = bytes.fromhex(ciphertext_hex)
        except Exception as e:
            return {
                "cipher_mode": "OTP",
                "ciphertext_hex": ciphertext_hex,
                "decrypted_text": "[DECRYPTION FAILED: INVALID HEX CIPHERTEXT]",
                "valid": False,
                "auth_tag_verified": False,
                "error": str(e),
            }

        if len(key_bytes) < len(cipher_bytes):
            raise InsufficientKeyError(
                f"OTP decryption requires {len(cipher_bytes)} key bytes, "
                f"but only {len(key_bytes)} were supplied."
            )

        plain_bytes = bytes(c ^ k for c, k in zip(cipher_bytes, key_bytes[: len(cipher_bytes)]))
        decrypted_text = plain_bytes.decode("utf-8", errors="replace")

        return {
            "cipher_mode": "OTP",
            "ciphertext_hex": ciphertext_hex,
            "decrypted_text": decrypted_text,
            "valid": True,
            "auth_tag_verified": True,
        }

    @staticmethod
    def encrypt_aes_gcm(plaintext: str, key_bytes: bytes, nonce: Optional[bytes] = None) -> Dict[str, Any]:
        """
        AES-256-GCM authenticated encryption.
        Requires 32 key bytes (256 bits). Nonce is 12 bytes.
        """
        if len(key_bytes) < 32:
            raise InsufficientKeyError(
                f"AES-256-GCM requires a 32-byte (256-bit) key, but only {len(key_bytes)} bytes were provided."
            )

        key_256 = key_bytes[:32]
        if nonce is None:
            nonce = secrets.token_bytes(12)

        aesgcm = AESGCM(key_256)
        plain_bytes = plaintext.encode("utf-8")
        encrypted_data = aesgcm.encrypt(nonce, plain_bytes, associated_data=b"QuantumWhisperAuthChannel")

        raw_ciphertext = encrypted_data[:-16]
        auth_tag = encrypted_data[-16:]

        return {
            "cipher_mode": "AES-256-GCM",
            "plaintext": plaintext,
            "nonce_hex": nonce.hex(),
            "auth_tag_hex": auth_tag.hex(),
            "ciphertext_hex": raw_ciphertext.hex(),
            "payload_hex": encrypted_data.hex(),
            "key_bytes_used": 32,
            "eve_intercepted_cipher": encrypted_data.hex(),
        }

    @staticmethod
    def decrypt_aes_gcm(payload_hex: str, nonce_hex: str, key_bytes: bytes) -> Dict[str, Any]:
        """
        AES-256-GCM authenticated decryption.
        Verifies the 16-byte cryptographic tag.
        """
        if len(key_bytes) < 32:
            raise InsufficientKeyError("AES-256-GCM decryption requires a 32-byte key.")

        try:
            key_256 = key_bytes[:32]
            nonce = bytes.fromhex(nonce_hex)
            encrypted_data = bytes.fromhex(payload_hex)
            aesgcm = AESGCM(key_256)
            plain_bytes = aesgcm.decrypt(nonce, encrypted_data, associated_data=b"QuantumWhisperAuthChannel")
            return {
                "cipher_mode": "AES-256-GCM",
                "decrypted_text": plain_bytes.decode("utf-8"),
                "valid": True,
                "auth_tag_verified": True,
            }
        except Exception as e:
            return {
                "cipher_mode": "AES-256-GCM",
                "decrypted_text": "[AUTHENTICATION FAILED: CORRUPTED OR TAMPERED CIPHERTEXT]",
                "valid": False,
                "auth_tag_verified": False,
                "error": str(e),
            }

    @staticmethod
    def eve_intercept_garble(ciphertext_hex: str) -> str:
        """
        Simulate Eve's attempt to decipher without the key.
        Produces high-entropy representation.
        """
        try:
            b = bytes.fromhex(ciphertext_hex)
            chars = []
            for byte_val in b:
                if 32 <= byte_val <= 126 and chr(byte_val) not in "\"'`\\":
                    chars.append(chr(byte_val))
                else:
                    chars.append(".")
            return "".join(chars)
        except Exception:
            return "[IRRECOVERABLE HIGH ENTROPY NOISE]"
