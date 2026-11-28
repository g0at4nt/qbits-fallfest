"""
Quantum Key Reservoir and Session Key Manager.
Manages Alice and Bob shared key buffers, HKDF-SHA256 privacy amplification,
and cryptographic session lifecycle.
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
import threading
import time

from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes


class InsufficientKeyError(Exception):
    """Raised when there are not enough quantum key bits in the reservoir."""
    pass


@dataclass
class KeyTelemetry:
    """Historical and real-time key telemetry."""
    total_qubits_transmitted: int = 0
    total_sifted_bits: int = 0
    total_raw_key_bits_generated: int = 0
    total_key_bytes_banked: int = 0
    total_key_bytes_consumed: int = 0
    eavesdropping_breaches_detected: int = 0
    successful_rounds: int = 0
    aborted_rounds: int = 0
    qber_history: List[Dict[str, Any]] = field(default_factory=list)


class KeyManager:
    """
    Synchronized quantum key manager for Alice and Bob.
    Maintains symmetric secret key pools derived from BB84 runs,
    and manages active 256-bit quantum session keys.
    """

    def __init__(self, max_history: int = 50):
        self._alice_pool = bytearray()
        self._bob_pool = bytearray()
        self._lock = threading.Lock()
        self.telemetry = KeyTelemetry()
        self.max_history = max_history
        self._active_session_key: Optional[bytes] = None
        self._session_key_id: Optional[str] = None
        self._session_key_compromised: bool = False

    @property
    def alice_key_bytes(self) -> bytes:
        with self._lock:
            return bytes(self._alice_pool)

    @property
    def bob_key_bytes(self) -> bytes:
        with self._lock:
            return bytes(self._bob_pool)

    @property
    def available_bytes(self) -> int:
        with self._lock:
            return len(self._alice_pool)

    @property
    def available_bits(self) -> int:
        with self._lock:
            return len(self._alice_pool) * 8

    @property
    def session_key_active(self) -> bool:
        with self._lock:
            return self._active_session_key is not None and not self._session_key_compromised

    @property
    def session_key_compromised(self) -> bool:
        with self._lock:
            return self._session_key_compromised

    @property
    def session_key_id(self) -> Optional[str]:
        with self._lock:
            return self._session_key_id

    def establish_session_key_from_pool(self) -> bytes:
        """
        Derive an active 256-bit (32-byte) session key from the reservoir using HKDF.
        """
        with self._lock:
            if len(self._alice_pool) == 0:
                raise InsufficientKeyError(
                    "Cannot establish session key: Quantum key reservoir is empty. "
                    "Please transmit BB84 photons first."
                )
            hkdf = HKDF(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b"QuantumWhisper-Session-Salt",
                info=b"QuantumWhisper-Active-Session-Key-256",
            )
            derived = hkdf.derive(bytes(self._alice_pool))
            self._active_session_key = derived
            self._session_key_id = derived[:6].hex().upper()
            self._session_key_compromised = False
            return derived

    def get_or_create_session_key(self) -> bytes:
        """
        Return the active session key. If not yet created, derive it from pool.
        """
        with self._lock:
            if self._session_key_compromised:
                raise InsufficientKeyError(
                    "Active session key was compromised by eavesdropping and discarded. "
                    "Please transmit BB84 photons to negotiate a new session key."
                )
            if self._active_session_key is not None:
                return self._active_session_key

            if len(self._alice_pool) > 0:
                hkdf = HKDF(
                    algorithm=hashes.SHA256(),
                    length=32,
                    salt=b"QuantumWhisper-Session-Salt",
                    info=b"QuantumWhisper-Active-Session-Key-256",
                )
                derived = hkdf.derive(bytes(self._alice_pool))
                self._active_session_key = derived
                self._session_key_id = derived[:6].hex().upper()
                self._session_key_compromised = False
                return derived

            raise InsufficientKeyError(
                "No active session key. Please transmit BB84 photons to establish a secure session key."
            )

    def discard_session_key(self, record_breach: bool = True) -> None:
        """
        Discard the active session key due to eavesdropping detection.
        """
        with self._lock:
            self._active_session_key = None
            self._session_key_id = None
            self._session_key_compromised = True
            if record_breach:
                self.telemetry.eavesdropping_breaches_detected += 1

    def record_eavesdropping_breach(
        self,
        measured_qber: float,
        qubits: int = 128,
        sifted: int = 64,
    ) -> None:
        """
        Atomically record eavesdropping breach and discard session key under lock.
        """
        with self._lock:
            self._active_session_key = None
            self._session_key_id = None
            self._session_key_compromised = True
            self.telemetry.eavesdropping_breaches_detected += 1
            self.telemetry.aborted_rounds += 1
            round_record = {
                "timestamp": time.time(),
                "qubits": qubits,
                "sifted": sifted,
                "qber": measured_qber,
                "aborted": True,
            }
            self.telemetry.qber_history.append(round_record)
            if len(self.telemetry.qber_history) > self.max_history:
                self.telemetry.qber_history.pop(0)

    @staticmethod
    def binary_entropy(p: float) -> float:
        """Compute binary Shannon entropy h(p) = -p*log2(p) - (1-p)*log2(1-p)."""
        import math
        if p <= 0.0 or p >= 1.0:
            return 0.0
        return -p * math.log2(p) - (1.0 - p) * math.log2(1.0 - p)

    def amplify_privacy(
        self,
        raw_bits: List[int],
        qber: float = 0.0,
        parity_bits_leaked: int = 0,
        salt: Optional[bytes] = None,
        output_length_bytes: Optional[int] = None
    ) -> bytes:
        """
        Privacy Amplification using HKDF-SHA256 with Cascade parity leakage accounting.
        Formula: N_secret = max(0, N_raw * (1 - h(QBER)) - parity_bits_leaked)
        """
        if not raw_bits:
            return b""

        bit_str = "".join(str(b) for b in raw_bits)
        padded_len = ((len(bit_str) + 7) // 8) * 8
        bit_str_padded = bit_str.ljust(padded_len, '0')
        raw_bytes = bytes(
            int(bit_str_padded[i:i + 8], 2) for i in range(0, len(bit_str_padded), 8)
        )

        if len(raw_bytes) == 0:
            return b""

        if output_length_bytes is None:
            h = self.binary_entropy(qber)
            raw_n = len(raw_bits)
            # Theoretical secret bits after removing Eve's quantum mutual info and Cascade classical parity equations
            if qber == 0.0 and parity_bits_leaked == 0:
                net_secret_bits = raw_n
            else:
                net_secret_bits = raw_n * (1.0 - 2.0 * h) - parity_bits_leaked

            secret_bits_count = int(max(0.0, net_secret_bits))
            if secret_bits_count < 8:
                return b""
            output_length_bytes = secret_bits_count // 8

        round_salt = salt if salt is not None else b"QuantumWhisperBB84DynamicSalt"
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=output_length_bytes,
            salt=round_salt,
            info=b"BB84PrivacyAmplifiedKey",
        )
        return hkdf.derive(raw_bytes)

    def bits_to_bytes_direct(self, bits: List[int]) -> bytes:
        """Pack raw bits directly into bytes without hash compression."""
        if not bits:
            return b""
        full_bytes_count = len(bits) // 8
        if full_bytes_count == 0:
            return b""
        return bytes(
            sum(bits[byte_idx * 8 + bit_idx] << (7 - bit_idx) for bit_idx in range(8))
            for byte_idx in range(full_bytes_count)
        )

    def deposit_round(
        self,
        raw_bits_alice: List[int],
        raw_bits_bob: List[int],
        qber: float,
        aborted: bool,
        apply_privacy_amplification: bool = True,
        qubits_count: int = 0,
        sifted_count: int = 0,
        parity_bits_leaked: int = 0,
        salt: Optional[bytes] = None,
    ) -> Dict[str, Any]:
        """
        Process the outcome of a BB84 round.
        If aborted due to eavesdropping, zero bits are added and breach is recorded.
        If secure, derives secret key bytes and deposits them into reservoirs.
        """
        self.telemetry.total_qubits_transmitted += qubits_count
        self.telemetry.total_sifted_bits += sifted_count

        round_record = {
            "timestamp": time.time(),
            "qubits": qubits_count,
            "sifted": sifted_count,
            "qber": qber,
            "aborted": aborted,
            "bits_alice": len(raw_bits_alice),
            "bits_bob": len(raw_bits_bob),
            "parity_leaked": parity_bits_leaked,
        }
        self.telemetry.qber_history.append(round_record)
        if len(self.telemetry.qber_history) > self.max_history:
            self.telemetry.qber_history.pop(0)

        if aborted:
            self.telemetry.aborted_rounds += 1
            self.telemetry.eavesdropping_breaches_detected += 1
            self.discard_session_key(record_breach=False)
            return {
                "success": False,
                "message": "Key exchange aborted due to eavesdropping (QBER exceeded 11% threshold).",
                "bytes_added": 0,
                "current_balance_bytes": len(self._alice_pool),
                "current_balance_bits": len(self._alice_pool) * 8,
                "balance_bytes_after": len(self._alice_pool),
                "session_key_active": False,
                "session_key_id": None,
            }

        self.telemetry.successful_rounds += 1
        self.telemetry.total_raw_key_bits_generated += len(raw_bits_alice)

        if apply_privacy_amplification:
            key_bytes_alice = self.amplify_privacy(
                raw_bits_alice,
                qber=qber,
                parity_bits_leaked=parity_bits_leaked,
                salt=salt,
            )
            key_bytes_bob = self.amplify_privacy(
                raw_bits_bob,
                qber=qber,
                parity_bits_leaked=parity_bits_leaked,
                salt=salt,
            )
        else:
            key_bytes_alice = self.bits_to_bytes_direct(raw_bits_alice)
            key_bytes_bob = self.bits_to_bytes_direct(raw_bits_bob)

        bytes_added = len(key_bytes_alice)
        with self._lock:
            self._alice_pool.extend(key_bytes_alice)
            self._bob_pool.extend(key_bytes_bob)
            bal_bytes = len(self._alice_pool)
        self.telemetry.total_key_bytes_banked += bytes_added

        # Automatically establish or refresh active session key only if reservoir has keys
        if bal_bytes > 0:
            self.establish_session_key_from_pool()
            session_active = True
            session_id = self._session_key_id
        else:
            session_active = False
            session_id = None

        msg = (
            f"Successfully deposited {bytes_added} secure bytes ({bytes_added * 8} bits)."
            if bytes_added > 0
            else "Round secure, but sifted bits were insufficient to yield a full secret byte."
        )

        return {
            "success": True,
            "message": msg,
            "bytes_added": bytes_added,
            "current_balance_bytes": bal_bytes,
            "current_balance_bits": bal_bytes * 8,
            "balance_bytes_after": bal_bytes,
            "session_key_active": session_active,
            "session_key_id": session_id,
        }

    def consume_key_bytes(self, num_bytes: int) -> Tuple[bytes, bytes]:
        """
        Consumes `num_bytes` from Alice's and Bob's synchronized pools.
        Raises InsufficientKeyError if not enough bytes are available.
        """
        if num_bytes <= 0:
            return b"", b""

        with self._lock:
            if len(self._alice_pool) < num_bytes or len(self._bob_pool) < num_bytes:
                raise InsufficientKeyError(
                    f"Insufficient quantum key reservoir: requested {num_bytes} bytes "
                    f"({num_bytes * 8} bits), but only {len(self._alice_pool)} bytes "
                    f"({len(self._alice_pool) * 8} bits) are available in the reservoir."
                )

            alice_slice = bytes(self._alice_pool[:num_bytes])
            bob_slice = bytes(self._bob_pool[:num_bytes])

            del self._alice_pool[:num_bytes]
            del self._bob_pool[:num_bytes]
            self.telemetry.total_key_bytes_consumed += num_bytes

        return alice_slice, bob_slice

    def get_status(self) -> Dict[str, Any]:
        """Telemetry snapshot for UI and REST queries."""
        with self._lock:
            avail_bytes = len(self._alice_pool)
            session_active = self._active_session_key is not None and not self._session_key_compromised
            session_id = self._session_key_id
            session_compromised = self._session_key_compromised
            recent_qber = [
                {"timestamp": r["timestamp"], "qber": r["qber"], "aborted": r["aborted"]}
                for r in self.telemetry.qber_history[-10:]
            ]

        return {
            "available_bytes": avail_bytes,
            "available_bits": avail_bytes * 8,
            "session_key_active": session_active,
            "session_key_id": session_id,
            "session_key_compromised": session_compromised,
            "telemetry": {
                "total_qubits_transmitted": self.telemetry.total_qubits_transmitted,
                "total_sifted_bits": self.telemetry.total_sifted_bits,
                "total_raw_key_bits_generated": self.telemetry.total_raw_key_bits_generated,
                "total_key_bytes_banked": self.telemetry.total_key_bytes_banked,
                "total_key_bytes_consumed": self.telemetry.total_key_bytes_consumed,
                "eavesdropping_breaches_detected": self.telemetry.eavesdropping_breaches_detected,
                "successful_rounds": self.telemetry.successful_rounds,
                "aborted_rounds": self.telemetry.aborted_rounds,
            },
            "recent_qber": recent_qber,
        }

    def reset(self) -> None:
        """Reset key pools, session key, and telemetry."""
        with self._lock:
            self._alice_pool.clear()
            self._bob_pool.clear()
            self._active_session_key = None
            self._session_key_id = None
            self._session_key_compromised = False
            self.telemetry = KeyTelemetry()
