#!/usr/bin/env python3
"""
Quantum Whisper Server Launcher.
Starts the FastAPI application and WebSocket service.
"""

import os
import sys
from pathlib import Path
import uvicorn

# Ensure repository root is on sys.path regardless of execution CWD
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def main():
    port = int(os.environ.get("PORT", 8000))
    host = os.environ.get("HOST", "0.0.0.0")

    print("=" * 72)
    print(" QUANTUM WHISPER: BB84 QKD & Post-Quantum Cryptography Service")
    print("=" * 72)
    print(f" URL: http://localhost:{port}")
    print(f" Qiskit Aer Simulator: Ready")
    print(f" WebSocket: ws://localhost:{port}/ws")
    print("=" * 72)

    uvicorn.run("backend.app:app", host=host, port=port, reload=False, log_level="info")


if __name__ == "__main__":
    main()
