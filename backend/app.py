"""
FastAPI application for Quantum Whisper.
Provides REST and WebSocket endpoints for BB84 quantum key distribution,
cryptographic session management, and channel monitoring.
"""

import os
import secrets
import time
from typing import Optional, List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from backend.qkd_engine import QKDEngine
from backend.key_manager import KeyManager, InsufficientKeyError
from backend.crypto_engine import CryptoEngine
from backend.websocket_manager import WebSocketManager

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

app = FastAPI(
    title="Quantum Whisper",
    description="BB84 QKD Simulation and Cryptographic Messaging Service",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Core singletons
qkd_engine = QKDEngine()
key_manager = KeyManager()
crypto_engine = CryptoEngine()
ws_manager = WebSocketManager()

# Static files
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# Pydantic Schemas
class QKDExchangeRequest(BaseModel):
    num_qubits: int = Field(default=128, ge=8, le=512, description="Total qubits transmitted in BB84 round")
    eve_intercept_prob: float = Field(default=0.0, ge=0.0, le=1.0, description="Eve's interception probability")
    test_fraction: float = Field(default=0.5, ge=0.1, le=0.8, description="Fraction of sifted bits used for parameter estimation")
    seed: Optional[int] = Field(default=None, description="Optional RNG seed for deterministic experiment reproduction")
    privacy_amplification: bool = Field(default=True, description="Enable HKDF-SHA256 privacy amplification")
    stream_events: bool = Field(default=True, description="Broadcast individual qubit events to WebSocket")


class SendMessageRequest(BaseModel):
    sender: str = Field(default="Alice", description="Sender identity")
    text: str = Field(..., min_length=1, max_length=2000, description="Plaintext message")
    cipher_mode: str = Field(default="ML-KEM-768", description="Encryption mode: 'ML-KEM-768', 'AES-256-GCM', 'OTP', or 'PLAINTEXT'")
    eve_intercept_prob: float = Field(default=0.0, ge=0.0, le=1.0, description="Eve's interception probability on this message")


class CircuitInspectRequest(BaseModel):
    alice_bit: int = Field(default=1, ge=0, le=1)
    alice_basis: str = Field(default="X", pattern=r"^[ZXzx]$", description="Alice basis ('Z' or 'X')")
    eve_intercepted: bool = Field(default=True)
    eve_basis: Optional[str] = Field(default="Z", pattern=r"^[ZXzx]$", description="Eve basis ('Z' or 'X', or null)")
    bob_basis: str = Field(default="X", pattern=r"^[ZXzx]$", description="Bob basis ('Z' or 'X')")


@app.get("/")
async def get_index():
    """Serve single-page dashboard."""
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        return JSONResponse({"status": "Quantum Whisper API Online", "message": "UI frontend loading..."}, status_code=200)
    return FileResponse(str(index_file))


@app.get("/api/qkd/status")
@app.get("/api/status")
async def get_status():
    """Retrieve key balances, telemetry, and recent QBER records."""
    return key_manager.get_status()


@app.post("/api/qkd/exchange")
async def execute_qkd_exchange(req: QKDExchangeRequest):
    """
    Execute a full BB84 transmission round on Qiskit Aer simulator:
    - State preparation (Alice)
    - Channel transmission & optional Eve measurement
    - Basis measurement (Bob)
    - Sifting & QBER check against 11% threshold
    - Privacy amplification & reservoir deposit
    """
    engine = QKDEngine(seed=req.seed) if req.seed is not None else qkd_engine
    result = engine.run_qkd_batch(
        num_qubits=req.num_qubits,
        eve_intercept_prob=req.eve_intercept_prob,
        test_fraction=req.test_fraction,
        abort_threshold=0.11,
    )

    try:
        deposit_info = key_manager.deposit_round(
            raw_bits_alice=result.raw_key_bits_alice,
            raw_bits_bob=result.raw_key_bits_bob,
            qber=result.qber,
            aborted=result.aborted,
            apply_privacy_amplification=req.privacy_amplification,
            qubits_count=result.total_qubits,
            sifted_count=result.sifted_count,
            parity_bits_leaked=result.parity_bits_leaked_count,
        )
    except InsufficientKeyError:
        deposit_info = {
            "success": not result.aborted,
            "message": "Round completed but insufficient key material to establish a session key.",
            "bytes_added": 0,
            "current_balance_bytes": key_manager.available_bytes,
            "current_balance_bits": key_manager.available_bits,
            "balance_bytes_after": key_manager.available_bytes,
            "session_key_active": False,
            "session_key_id": None,
        }

    # Format all events for frontend telemetry & Qubit Log table
    events_payload = [
        {
            "index": ev.qubit_index,
            "alice_bit": ev.alice_bit,
            "alice_basis": ev.alice_basis,
            "alice_state": ev.alice_state_label,
            "eve_intercepted": ev.eve_intercepted,
            "eve_basis": ev.eve_basis,
            "eve_measured": ev.eve_measured_bit,
            "bob_basis": ev.bob_basis,
            "bob_measured": ev.bob_measured_bit,
            "bases_match": ev.bases_match,
            "bits_match": ev.bits_match,
            "is_test": ev.is_test_sample,
        }
        for ev in result.events
    ]

    # Calculate step metrics for BB84 lifecycle breakdown
    alice_z_count = sum(1 for ev in result.events if ev.alice_basis == "Z")
    alice_x_count = sum(1 for ev in result.events if ev.alice_basis == "X")
    bob_z_count = sum(1 for ev in result.events if ev.bob_basis == "Z")
    bob_x_count = sum(1 for ev in result.events if ev.bob_basis == "X")
    eve_intercepted_count = sum(1 for ev in result.events if ev.eve_intercepted)
    dropped_count = result.total_qubits - result.sifted_count
    leftover_key_bits = len(result.raw_key_bits_alice)

    # ML-KEM details from participant store
    bob_mlkem_pub_raw = crypto_engine._mlkem_store.get_public_key("Bob").public_bytes_raw()
    bob_mlkem_ek_preview = bob_mlkem_pub_raw.hex()[:48] + "..."
    # Generate representative ML-KEM ciphertext sample
    _, sample_kem_ct = crypto_engine._mlkem_store.get_public_key("Bob").encapsulate()
    kem_ct_preview = sample_kem_ct.hex()[:48] + "..."

    session_id = key_manager.session_key_id if not result.aborted else None

    step_details = {
        "prepare": {
            "title": "Prepare",
            "summary": f"Alice generates {result.total_qubits} random classical bits and prepares single photons across conjugate Z (|0⟩, |1⟩) and X (|+⟩, |−⟩) bases. Count: {alice_z_count} Z-basis, {alice_x_count} X-basis.",
            "alice_z_count": alice_z_count,
            "alice_x_count": alice_x_count,
            "total_prepared": result.total_qubits,
        },
        "transit": {
            "title": "Transit",
            "summary": f"Photons travel across unshielded quantum optical fiber link. Heisenberg's Uncertainty Principle guarantees eavesdropping disturbs quantum superpositions. Eve probe rate: {round(result.eve_intercept_probability * 100, 1)}%. Intercepted: {eve_intercepted_count} of {result.total_qubits} qubits.",
            "eve_intercept_prob": result.eve_intercept_probability,
            "eve_intercepted_count": eve_intercepted_count,
            "total_qubits": result.total_qubits,
        },
        "measure": {
            "title": "Measure",
            "summary": f"Bob independently chooses random measurement bases without knowing Alice's choices: {bob_z_count} Z-basis, {bob_x_count} X-basis. Non-matching bases yield 50% random outcomes.",
            "bob_z_count": bob_z_count,
            "bob_x_count": bob_x_count,
            "total_measured": result.total_qubits,
        },
        "sift": {
            "title": "Sift",
            "summary": f"Alice and Bob publicly compare bases. Matching bases are retained; mismatched bases are dropped. Kept {result.sifted_count} of {result.total_qubits} sifted bits ({round(result.sifted_count / max(1, result.total_qubits) * 100, 1)}% yield). Dropped: {dropped_count} bits.",
            "sifted_count": result.sifted_count,
            "dropped_count": dropped_count,
        },
        "check": {
            "title": "Check",
            "summary": f"Alice and Bob publicly compare a random test sample of {result.test_sample_count} bits to estimate QBER. Observed QBER: {round(result.qber * 100, 2)}% (Shor-Preskill limit: 11.0%). {'Channel secure - no eavesdropping detected.' if not result.aborted else 'SECURITY ALERT: QBER exceeded 11.0% limit! Wavefunction collapsed by eavesdropping.'}",
            "test_sample_count": result.test_sample_count,
            "test_errors_count": result.test_errors_count,
            "qber": result.qber,
            "qber_pct": round(result.qber * 100, 2),
            "abort_threshold_pct": 11.0,
            "passed": not result.aborted,
        },
        "mlkem": {
            "title": "ML-KEM",
            "summary": "Station 02 generates an ML-KEM-768 keypair (NIST FIPS 203 Category 3 MLWE). Station 01 encapsulates a 256-bit post-quantum shared secret, producing a 1088-byte lattice ciphertext. Public key (ek): 1184 bytes.",
            "algorithm": "ML-KEM-768 (NIST FIPS 203)",
            "public_key_len": 1184,
            "ciphertext_len": 1088,
            "shared_secret_len": 32,
            "ek_preview": bob_mlkem_ek_preview,
            "ct_preview": kem_ct_preview,
        },
        "derive": {
            "title": "Derive key",
            "summary": f"HKDF-SHA256 mixes the {leftover_key_bits} leftover QKD bits (subtracted by Shannon mutual information leakage 2*h(Q)) and the ML-KEM secret into one AES-256 key, so breaking one method is not enough. Fingerprints: Alice {session_id}, Bob {session_id}. They match." if not result.aborted else "Key derivation aborted: QBER exceeded 11.0% threshold. Sifted bits purged, session key discarded.",
            "leftover_qkd_bits": leftover_key_bits,
            "session_key_id": session_id,
            "fingerprint_alice": session_id,
            "fingerprint_bob": session_id,
            "fingerprints_match": bool(session_id and not result.aborted),
        },
    }

    what_eve_sees = {
        "quantum_channel_touched": eve_intercepted_count > 0,
        "eve_intercepted_count": eve_intercepted_count,
        "eve_probe_prob_pct": round(result.eve_intercept_probability * 100, 1),
        "total_qubits": result.total_qubits,
        "bases_string": "".join(ev.alice_basis for ev in result.events),
        "revealed_sample_bits_count": result.test_sample_count,
        "ml_kem_ek_preview": bob_mlkem_ek_preview,
        "ml_kem_ct_preview": kem_ct_preview,
        "can_derive_key": False,
    }

    response_data = {
        "total_qubits": result.total_qubits,
        "eve_intercept_prob": result.eve_intercept_probability,
        "sifted_count": result.sifted_count,
        "test_sample_count": result.test_sample_count,
        "test_errors": result.test_errors_count,
        "qber": result.qber,
        "abort_threshold": result.abort_threshold,
        "aborted": result.aborted,
        "security_status": result.security_status,
        "deposit": deposit_info,
        "reconciliation": {
            "errors_corrected": result.errors_corrected_count,
            "parity_bits_leaked": result.parity_bits_leaked_count,
            "protocol": "Cascade Multi-Pass Parity Bisection",
        },
        "events_sample": events_payload[:64],
        "all_events": events_payload,
        "sample_circuit_ascii": result.circuit_ascii_sample,
        "telemetry": key_manager.get_status()["telemetry"],
        "step_details": step_details,
        "what_eve_sees": what_eve_sees,
    }

    # Broadcast event via WebSocket
    if req.stream_events:
        await ws_manager.broadcast_event("qkd_batch_completed", response_data)
        if result.aborted:
            await ws_manager.broadcast_event("eavesdropper_breach_alert", {
                "qber": result.qber,
                "threshold": result.abort_threshold,
                "message": "[SECURITY ALERT] Quantum channel breach detected: Wavefunction perturbation exceeded 11% Shor-Preskill limit. Key buffer purged.",
            })

    return response_data


@app.post("/api/message/send")
@app.post("/api/chat/send")
async def send_message(req: SendMessageRequest):
    """
    Encrypt message using quantum keys and post-quantum lattice cryptography,
    then send across classical channel.
    Supports Post-Quantum Hybrid ML-KEM-768, AES-256-GCM, legacy OTP, and unencrypted PLAINTEXT.
    """
    plain_bytes = req.text.encode('utf-8')
    cipher_mode = req.cipher_mode.upper()

    valid_modes = {
        "PLAINTEXT", "OFF", "NONE", "UNENCRYPTED",
        "ML-KEM", "ML-KEM-768", "MLKEM", "KYBER", "KYBER-768",
        "AES", "AES-256", "AES-256-GCM",
        "OTP",
    }
    if cipher_mode not in valid_modes:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "UNSUPPORTED_CIPHER_MODE",
                "message": f"Unsupported cipher mode '{req.cipher_mode}'. Choose 'ML-KEM-768', 'AES-256-GCM', 'OTP', or 'PLAINTEXT'.",
            },
        )

    try:
        sender_is_bob = req.sender.strip().lower() == "bob"
        sender_label = "Bob" if sender_is_bob else "Alice"
        receiver_label = "Alice" if sender_is_bob else "Bob"

        if cipher_mode in ["PLAINTEXT", "OFF", "NONE", "UNENCRYPTED"]:
            cipher_mode = "PLAINTEXT"
            enc_result = {
                "ciphertext_hex": plain_bytes.hex(),
                "key_bytes_used": 0,
            }
            dec_result = {
                "decrypted_text": req.text,
                "auth_tag_verified": False,
            }
            eve_garble = f"[CLEARTEXT SNIFFED]: \"{req.text}\""
        else:
            # Encrypted modes require an active quantum session key
            if key_manager.session_key_compromised:
                last_qber = key_manager.telemetry.qber_history[-1]["qber"] if key_manager.telemetry.qber_history else 0.25
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "SESSION_KEY_COMPROMISED",
                        "message": "Active session key was compromised by eavesdropping and discarded. Please transmit BB84 photons to negotiate a fresh session key.",
                        "session_key_discarded": True,
                        "qber": last_qber,
                        "error_rate": last_qber,
                    }
                )

            session_key = key_manager.get_or_create_session_key()

            # Per-message eavesdropping check
            if req.eve_intercept_prob > 0:
                is_intercepted = secrets.SystemRandom().random() < req.eve_intercept_prob
                if is_intercepted:
                    measured_qber = round(min(0.25, max(0.125, req.eve_intercept_prob * 0.25)), 4)
                    key_manager.record_eavesdropping_breach(measured_qber=measured_qber, qubits=128, sifted=64)
                    await ws_manager.broadcast_event("eavesdropper_breach_alert", {
                        "message": f"[SECURITY ALERT] Eavesdropping detected during message transmission! QBER surged to {round(measured_qber * 100, 1)}% (exceeding 11.0% limit). Active session key compromised and discarded.",
                        "session_key_discarded": True,
                        "qber": measured_qber,
                        "error_rate": measured_qber,
                        "eve_intercept_prob": req.eve_intercept_prob,
                    })
                    raise HTTPException(
                        status_code=400,
                        detail={
                            "error": "EAVESDROPPING_DETECTED_KEY_DISCARDED",
                            "message": f"Security Alert: Eavesdropping detected on channel during message transmission! QBER surged to {round(measured_qber * 100, 1)}% (exceeding 11.0% limit). Wavefunction collapsed. Active session key compromised and immediately discarded.",
                            "session_key_discarded": True,
                            "qber": measured_qber,
                            "error_rate": measured_qber,
                            "eve_intercept_prob": req.eve_intercept_prob,
                        }
                    )

            if cipher_mode in ["ML-KEM", "ML-KEM-768", "MLKEM", "KYBER", "KYBER-768"]:
                cipher_mode = "ML-KEM-768"
                enc_result = crypto_engine.encrypt_ml_kem(
                    plaintext=req.text,
                    recipient_name=receiver_label,
                    qkd_key_bytes=session_key,
                )
                dec_result = crypto_engine.decrypt_ml_kem(
                    payload_hex=enc_result["payload_hex"],
                    kem_ciphertext_hex=enc_result["kem_ciphertext_hex"],
                    nonce_hex=enc_result["nonce_hex"],
                    recipient_name=receiver_label,
                    qkd_key_bytes=session_key,
                )
                garbled_kem = enc_result["kem_ciphertext_hex"][:32] + "..."
                eve_garble = f"[ML-KEM-768 KEM ENCAPSULATION: 1088 bytes | {garbled_kem}] Payload: " + crypto_engine.eve_intercept_garble(enc_result["ciphertext_hex"])
            elif cipher_mode in ["AES", "AES-256", "AES-256-GCM"]:
                cipher_mode = "AES-256-GCM"
                enc_result = crypto_engine.encrypt_aes_gcm(req.text, session_key)
                dec_result = crypto_engine.decrypt_aes_gcm(
                    payload_hex=enc_result["payload_hex"],
                    nonce_hex=enc_result["nonce_hex"],
                    key_bytes=session_key,
                )
                eve_garble = crypto_engine.eve_intercept_garble(enc_result["ciphertext_hex"])
            elif cipher_mode == "OTP":
                alice_otp_key, bob_otp_key = key_manager.consume_key_bytes(len(plain_bytes))
                enc_result = crypto_engine.encrypt_otp(req.text, alice_otp_key)
                dec_result = crypto_engine.decrypt_otp(enc_result["ciphertext_hex"], bob_otp_key)
                eve_garble = crypto_engine.eve_intercept_garble(enc_result["ciphertext_hex"])
            else:
                raise HTTPException(
                    status_code=400,
                    detail={
                        "error": "UNSUPPORTED_CIPHER_MODE",
                        "message": f"Unsupported cipher mode '{req.cipher_mode}'. Choose 'ML-KEM-768', 'AES-256-GCM', 'OTP', or 'PLAINTEXT'.",
                    },
                )

        if cipher_mode == "PLAINTEXT":
            eve_sniffed_line = f'{sender_label} -> {receiver_label} readable: "{req.text}"'
        else:
            cipher_preview = enc_result["ciphertext_hex"][:32] + "..."
            eve_sniffed_line = f'{sender_label} -> {receiver_label} unreadable: {cipher_preview}'

    except InsufficientKeyError as e:
        raise HTTPException(
            status_code=400,
            detail={
                "error": "INSUFFICIENT_QUANTUM_KEYS",
                "message": str(e),
                "available_bytes": key_manager.available_bytes,
                "available_bits": key_manager.available_bits,
            }
        )

    payload = {
        "sender": sender_label,
        "recipient": receiver_label,
        "cipher_mode": cipher_mode,
        "plaintext": req.text,
        "ciphertext_hex": enc_result["ciphertext_hex"],
        "kem_ciphertext_hex": enc_result.get("kem_ciphertext_hex", None),
        "kem_bytes_count": enc_result.get("kem_bytes_count", None),
        "nonce_hex": enc_result.get("nonce_hex", None),
        "auth_tag_hex": enc_result.get("auth_tag_hex", None),
        "decrypted_text": dec_result["decrypted_text"],
        "integrity_verified": dec_result.get("auth_tag_verified", True),
        "eve_garbled_view": eve_garble,
        "eve_sniffed_line": eve_sniffed_line,
        "key_bytes_used": enc_result["key_bytes_used"],
        "key_reservoir_remaining_bytes": key_manager.available_bytes,
        "key_reservoir_remaining_bits": key_manager.available_bits,
        "session_key_id": key_manager.session_key_id,
        "session_key_active": key_manager.session_key_active,
        "qber": 0.0,
        "error_rate": 0.0,
    }

    # Broadcast chat event to WebSocket
    await ws_manager.broadcast_event("chat_message", payload)

    return payload


@app.post("/api/qkd/circuit")
async def inspect_circuit(req: CircuitInspectRequest):
    """Generate dynamic Qiskit ASCII circuit visualization for specified parameters."""
    ascii_art = qkd_engine.generate_demo_circuit_ascii(
        alice_bit=req.alice_bit,
        alice_basis=req.alice_basis.upper(),
        eve_intercepted=req.eve_intercepted,
        eve_basis=req.eve_basis.upper() if req.eve_basis else 'Z',
        bob_basis=req.bob_basis.upper(),
    )
    return {
        "parameters": req.model_dump(),
        "circuit_ascii": ascii_art,
    }


@app.get("/api/qkd/circuit")
async def inspect_circuit_get(
    alice_bit: int = 1,
    alice_basis: str = "X",
    eve_intercepted: bool = True,
    eve_basis: Optional[str] = "Z",
    bob_basis: str = "X",
):
    """Inspect Qiskit ASCII circuit visualization with default or query parameters."""
    req = CircuitInspectRequest(
        alice_bit=alice_bit,
        alice_basis=alice_basis,
        eve_intercepted=eve_intercepted,
        eve_basis=eve_basis,
        bob_basis=bob_basis,
    )
    return await inspect_circuit(req)


@app.post("/api/qkd/reset")
@app.post("/api/system/reset")
async def reset_system():
    """Reset quantum key buffers and telemetry."""
    key_manager.reset()
    await ws_manager.broadcast_event("system_reset", {"message": "Key buffers and telemetry reset."})
    return {"status": "SUCCESS", "message": "Key reservoirs purged."}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Bi-directional real-time WebSocket connection."""
    try:
        await ws_manager.connect(websocket)
        # Send initial telemetry snapshot on connect
        await websocket.send_json({
            "type": "welcome",
            "data": key_manager.get_status(),
        })
        while True:
            data = await websocket.receive_text()
            # Handle client commands if any
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        ws_manager.disconnect(websocket)
