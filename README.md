# Quantum Whisper: Qiskit BB84 QKD & Post-Quantum Cryptography Platform

> **A real-time cyber-defense and cryptographic messaging application coupling authentic Qiskit quantum circuit simulations with Bennett-Brassard 1984 (BB84) Quantum Key Distribution, Post-Quantum Lattice Key Encapsulation (NIST FIPS 203 ML-KEM-768), authenticated AES-256-GCM, and wiretap channel intelligence.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://python.org)
[![Qiskit](https://img.shields.io/badge/Qiskit-Aer%20Simulator-6929C4.svg)](https://qiskit.org)
[![Post-Quantum](https://img.shields.io/badge/PQC-ML--KEM--768%20(FIPS%20203)-4338ca.svg)](https://csrc.nist.gov/pubs/fips/203/final)
[![FastAPI](https://img.shields.io/badge/FastAPI-Modern%20Async-009688.svg)](https://fastapi.tiangolo.com)
[![WebSockets](https://img.shields.io/badge/WebSockets-Real--Time-E0234E.svg)](https://websockets.readthedocs.io)
[![Tests](https://img.shields.io/badge/Tests-24%20Passed-10b981.svg)](tests/)
[![License](https://img.shields.io/badge/License-MIT-gray.svg)](LICENSE)

---

## 1. System Overview

**Quantum Whisper** is an interactive, full-stack cryptographic platform that demonstrates why quantum mechanics makes silent communication wiretapping mathematically impossible.

In classical communications (copper wires, radio links, standard fiber-optic pulses), an eavesdropper can non-destructively tap lines, clone packet voltages, or divert optical fractions without alerting the communicating endpoints. In contrast, quantum communications operate under the laws of quantum measurement:
- **Heisenberg Uncertainty Principle**: Measurement of non-commuting conjugate observables ($\sigma_z$ and $\sigma_x$) irreversibly collapses quantum superpositions, injecting a characteristic 25% error into eavesdropped channels.
- **No-Cloning Theorem**: Arbitrary non-orthogonal quantum states cannot be duplicated ($U|\psi\rangle|0\rangle \neq |\psi\rangle|\psi\rangle$). Eve cannot copy passing photons while sending identical originals to Bob.
- **Shor-Preskill Security Threshold (11.0%)**: If the measured Quantum Bit Error Rate (QBER) exceeds 11.0%, the secret key generation rate drops to zero ($r = 1 - 2h(Q) \le 0$). The key negotiation is instantly aborted and compromised bits are purged.
- **Defense-in-Depth Hybrid Cryptography**: Shared quantum key material is combined with Post-Quantum Lattice Key Encapsulation (ML-KEM-768, Module Learning with Errors) and Authenticated AES-256-GCM to ensure quantum and classical forward secrecy.

---

## 2. BB84 Protocol & Mathematical Foundations

### 2.1 Conjugate Observables & Wavefunction Collapse

Alice encodes random classical bits $a_i \in \{0, 1\}$ into single-photon polarizations using two mutually unbiased bases:
1. **Computational ($Z$) Basis**: Eigenstates $\{|0\rangle, |1\rangle\}$.
2. **Hadamard / Diagonal ($X$) Basis**: Eigenstates $\{|+\rangle, |-\rangle\}$, where:
   $$|+\rangle = \frac{|0\rangle + |1\rangle}{\sqrt{2}}, \quad |-\rangle = \frac{|0\rangle - |1\rangle}{\sqrt{2}}$$

Because Pauli operators do not commute ($[\sigma_x, \sigma_z] = -2i\sigma_y \neq 0$), a photon prepared in the $X$ basis measured in the $Z$ basis yields completely random outcomes:
$$|\langle 0 | + \rangle|^2 = \left|\frac{1}{\sqrt{2}}\right|^2 = 0.50, \quad |\langle 1 | + \rangle|^2 = \left|\frac{1}{\sqrt{2}}\right|^2 = 0.50$$
The measurement forces state projection into $\{|0\rangle, |1\rangle\}$, permanently destroying the superposition.

### 2.2 Eavesdropping Detection & Theoretical QBER (25%)

When Eve intercepts passing photons with probability $p \in [0, 1]$, she must guess a measurement basis $b_E \in \{Z, X\}$:
1. With probability $0.5$, Eve guesses the correct basis ($b_E = b_A$). No error is introduced.
2. With probability $0.5$, Eve guesses the wrong basis ($b_E \neq b_A$). The photon state collapses into an orthogonal basis. When Bob subsequently measures in Alice's basis ($b_B = b_A$), he has a 50% probability of reading the wrong bit.

The expected Quantum Bit Error Rate on sifted bits is:
$$\mathbb{E}[\text{QBER}] = p \times \left(0.5 \times 0 + 0.5 \times 0.5\right) = \frac{p}{4} = 0.25 \times p$$
At full interception ($p = 1.0$), the channel error converges to **25.0%**, substantially higher than the 11.0% Shor-Preskill limit.

### 2.3 Shor-Preskill Security Bound & Privacy Amplification

The asymptotic secret key generation rate $r$ per sifted bit under one-way classical post-processing is given by:
$$r = 1 - 2 h_2(Q)$$
where $h_2(Q) = -Q \log_2(Q) - (1-Q)\log_2(1-Q)$ is the binary Shannon entropy function.
Setting $r = 0$:
$$1 - 2 h_2(Q) = 0 \implies h_2(Q) = 0.5 \implies Q \approx 11.0028\%$$
If $\text{QBER} \le 11.0\%$, Alice and Bob perform **HKDF-SHA256 Privacy Amplification** to distill a shorter, unconditionally secure secret key that eliminates any partial Rényi information leaked to Eve.

---

## 3. System Architecture & Protocol Pipeline

```
+===================================================================================================+
|                                    STAGE 1: PREPARE (ALICE)                                       |
|  - Generates random bit a_i in {0, 1} and random basis b_A in {Z, X}.                             |
|  - Builds Qiskit QuantumCircuit(1, 1):                                                            |
|      * Bit 1 -> X gate applied.                                                                   |
|      * Basis X -> H (Hadamard) gate applied.                                                      |
+===================================================================================================+
                                                 |
                                                 v
+===================================================================================================+
|                                    STAGE 2: TRANSIT (QUANTUM LINK)                                |
|  - Photons traverse simulated optical channel.                                                    |
|  - If Eve intercepts (probability p):                                                             |
|      * Eve applies H gate if basis b_E == X, measures in computational basis.                     |
|      * Wavefunction collapses; collapsed state is re-prepared and forwarded to Bob.               |
+===================================================================================================+
                                                 |
                                                 v
+===================================================================================================+
|                                    STAGE 3: MEASURE (BOB)                                         |
|  - Bob independently selects measurement basis b_B in {Z, X}.                                     |
|  - Bob applies H gate if b_B == X, then measures qubit in computational basis.                    |
|  - Circuit executed on Qiskit AerSimulator backend with 1 shot.                                   |
+===================================================================================================+
                                                 |
                                                 v
+===================================================================================================+
|                                    STAGE 4: SIFT (BASIS RECONCILIATION)                           |
|  - Alice and Bob announce basis choices b_A and b_B over authenticated classical channel.          |
|  - Sifting: Keep bits where b_A == b_B (~50% yield). Discard mismatched bases.                    |
+===================================================================================================+
                                                 |
                                                 v
+===================================================================================================+
|                                    STAGE 5: CHECK (ERROR ESTIMATION)                              |
|  - Alice and Bob randomly sample 50% of sifted bits to calculate QBER:                            |
|      * If QBER > 11.0%: BREACH! Key exchange aborted, compromised reservoir flushed.              |
|      * If QBER <= 11.0%: SECURE. Sample bits discarded, remaining bits form raw key.             |
+===================================================================================================+
                                                 |
                                                 v
+===================================================================================================+
|                                    STAGE 6: DERIVE KEY & HYBRID ENCRYPT                           |
|  - HKDF-SHA256 privacy amplification compresses surviving bits into a 256-bit symmetric key.     |
|  - Combined with NIST FIPS 203 ML-KEM-768 lattice secret for post-quantum hybrid defense.         |
|  - Messages encrypted using authenticated AES-256-GCM (12-byte nonce, 16-byte Poly1305/GHASH tag).|
+===================================================================================================+
```

---

## 4. UI Architecture & Features

The user interface follows a modern, responsive **3-panel horizontal layout**:

1. **Station 01 (Alice)**: Quantum transmitter chat interface with active session key status badge, input composer, and cipher selector indicator.
2. **Station 02 (Bob)**: Quantum receiver chat interface displaying synchronized key material, decrypted message feed, and wiretap verification.
3. **Security & Cryptography Control Panel**:
   - **Encryption Status Card**: Dedicated ON/OFF toggle and cipher mode selector (ML-KEM-768 vs AES-256-GCM).
   - **Key Reservoir Meter**: Real-time byte/bit balance tracking with dynamic progress bar.
   - **Qubit Batch Slider**: Configurable transmission size from 32 to 512 qubits.
   - **Key Establishment Breakdown**: Interactive stage-by-stage progression (`Prepare` -> `Transit` -> `Measure` -> `Sift` -> `Check` -> `ML-KEM` -> `Derive key`) with sample QBER gauge and 11% threshold indicator line.
   - **Qubit Log Table**: Real-time tabular inspector showing per-qubit Alice bit, Alice state ($|0\rangle, |1\rangle, |+\rangle, |-\rangle$), Bob basis ($Z, X$), Bob measurement, sifting verdict (`kept`/`dropped`), and error check tag.
   - **Eavesdropper Interception Station (Eve)**: Intercept toggle, slider (0% to 100%), quick presets (0%, 25%, 50%, 100%), and classical packet surveillance terminal.
   - **Material UI Dark Theme Toggle**: Functional Sun/Moon toggle utilizing authentic Material Design 3 surface elevations (`#121212`, `#1e1e1e`, `#242424`), high-contrast accessible typography, and persistent `localStorage` theme state.

---

## 5. REST & WebSocket API Specification

### REST Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/status` | Returns reservoir balance, active cipher mode, Eve configuration, and session key ID. |
| `POST` | `/api/qkd/exchange` | Triggers a BB84 transmission round with configurable `num_qubits` and `eve_intercept_rate`. |
| `GET` | `/api/qkd/circuit` | Returns ASCII and schema representation of the authentic Qiskit circuit for given basis combinations. |
| `POST` | `/api/chat/send` | Transmits an encrypted message from Alice or Bob using the active session key. |
| `POST` | `/api/system/reset` | Resets all key reservoirs, active session keys, and eavesdrop telemetry. |

### WebSocket Endpoint (`/ws`)

Clients establish a full-duplex WebSocket connection to receive real-time protocol events:
- `welcome`: Initial system state and reservoir balances upon connection.
- `qkd_batch_completed`: Broadcast of newly derived keys, sifting statistics, and qubit telemetry.
- `chat_message`: Real-time chat distribution with ciphertext hex and authentication tags.
- `eavesdropper_breach_alert`: Instant intrusion broadcast when QBER exceeds 11.0%.
- `system_reset`: Notification of telemetry and buffer purge.

---

## 6. Installation & Quickstart

### Prerequisites
- Python 3.10+ (Tested on Python 3.10 through Python 3.14)
- Modern web browser (Chrome, Firefox, Safari, Edge)

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

*(Packages: `fastapi`, `uvicorn`, `qiskit`, `qiskit-aer`, `cryptography>=50.0.0`, `pytest`, `httpx`)*

### Step 2: Start Service
```bash
python3 run.py
```
Or launch directly with Uvicorn:
```bash
uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

### Step 3: Access Platform
Open your browser to:
**`http://localhost:8000`**

---

## 7. Automated Test Suite

The test suite provides comprehensive coverage of quantum circuit construction, basis reconciliation, mathematical QBER bounds, cryptographic roundtrips, and REST endpoints.

Run all 24 tests:
```bash
python3 -m pytest tests -v
```

Expected output:
```
tests/test_app_integration.py::test_status_endpoint PASSED
tests/test_app_integration.py::test_qkd_exchange_clean_deposits_keys PASSED
tests/test_app_integration.py::test_qkd_exchange_eavesdropping_aborts PASSED
tests/test_app_integration.py::test_messaging_with_otp_and_aes PASSED
tests/test_app_integration.py::test_circuit_inspection_endpoint PASSED
tests/test_crypto_engine.py::test_otp_roundtrip_encryption_decryption PASSED
tests/test_crypto_engine.py::test_otp_insufficient_key_rejection PASSED
tests/test_crypto_engine.py::test_aes_gcm_roundtrip PASSED
tests/test_crypto_engine.py::test_aes_gcm_tamper_detection PASSED
tests/test_crypto_engine.py::test_eve_garble PASSED
tests/test_key_manager.py::test_key_manager_deposit_and_consume PASSED
tests/test_key_manager.py::test_key_manager_abort_on_eavesdropping PASSED
tests/test_key_manager.py::test_key_manager_insufficient_keys_exception PASSED
tests/test_qkd_engine.py::test_qkd_no_eavesdropper_perfect_fidelity PASSED
tests/test_qkd_engine.py::test_qkd_eavesdropper_breach_detection PASSED
tests/test_qkd_engine.py::test_qkd_circuit_builder PASSED
tests/test_qkd_engine.py::test_state_labels PASSED
...
======================== 24 passed in 3.92s =========================
```

---

## 8. Practical Security Model & Hardware Limitations

While Quantum Whisper executes authentic quantum circuit simulations with genuine state projection in Qiskit Aer, real-world physical QKD systems must address specific optical engineering challenges:

1. **Classical Channel Authentication**: BB84 assumes public basis reconciliation is authenticated. In production, this is achieved using Carter-Wegman polynomial MACs with a small pre-shared secret key.
2. **Photon-Number Splitting (PNS) Attacks**: Weak coherent laser pulses occasionally emit multi-photon pulses ($|\alpha\rangle$). An attacker can split off one photon and store it in a quantum memory while allowing the other to pass. Production networks counter this using **Decoy State Protocols** (varying laser intensities).
3. **Detector Blinding & Dark Counts**: Real avalanche photodiodes (APDs) have thermal dark count rates and can be blinded by high-intensity continuous-wave laser pulses. Hardware countermeasures include active bias monitoring and passive optical isolators.

---

## 9. Project Directory Layout

```
Quantum-whisper/
├── README.md                  # Comprehensive system documentation and guide
├── requirements.txt           # Python package dependencies
├── run.py                     # Application launcher
├── backend/
│   ├── __init__.py
│   ├── app.py                 # FastAPI REST routes and WebSocket manager
│   ├── crypto_engine.py       # Post-Quantum ML-KEM-768 and AES-256-GCM engine
│   ├── key_manager.py         # Sifting, QBER calculation, and privacy amplification
│   ├── qkd_engine.py          # Qiskit circuit builder and AerSimulator runner
│   └── websocket_manager.py   # WebSocket event broadcasting
├── static/
│   ├── index.html             # 3-panel responsive web interface
│   ├── css/
│   │   └── styles.css         # Material Design 3 Light and Dark theme styles
│   └── js/
│       ├── app.js             # Client application logic and WebSocket client
│       └── visualizer.js      # Quantum channel canvas animation
└── tests/
    ├── __init__.py
    ├── test_app_integration.py# End-to-end REST and WebSocket API tests
    ├── test_crypto_engine.py  # ML-KEM and AES-256-GCM unit tests
    ├── test_key_manager.py    # Key pool and error threshold tests
    └── test_qkd_engine.py     # Qiskit circuit and QBER validation tests
```

---

## 10. License

This project is licensed under the MIT License.
