"""One-command launcher starting FastAPI API Gateway (:8000) and Streamlit UI (:8501)."""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    api_proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(ROOT),
    )
    print("API Gateway running at http://127.0.0.1:8000 (Swagger Docs: /docs)")
    time.sleep(1.5)

    ui_proc = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"), "--server.port", "8501"],
        cwd=str(ROOT),
    )
    print("Streamlit UI running at http://localhost:8501")

    try:
        ui_proc.wait()
    except KeyboardInterrupt:
        print("\nStopping CourtPulse Analytics...")
    finally:
        for proc in (ui_proc, api_proc):
            if proc.poll() is None:
                proc.terminate()


if __name__ == "__main__":
    main()
