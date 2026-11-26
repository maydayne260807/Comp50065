"""Convenience launcher starting FastAPI API Gateway (:8000) and Streamlit UI (:8501)."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    api_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "backend.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
    ]
    ui_cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(ROOT / "frontend" / "app.py"),
        "--server.port",
        "8501",
    ]

    print("Starting FastAPI API Gateway on http://127.0.0.1:8000 ...")
    api_proc = subprocess.Popen(api_cmd, cwd=str(ROOT))
    time.sleep(2.0)

    print("Starting Streamlit + Plotly UI on http://localhost:8501 ...")
    ui_proc = subprocess.Popen(ui_cmd, cwd=str(ROOT))

    try:
        ui_proc.wait()
    except KeyboardInterrupt:
        print("\nShutting down CourtPulse Analytics...")
    finally:
        for proc in (ui_proc, api_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    main()
