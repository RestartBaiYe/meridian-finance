"""
Meridian One-Command Local Launcher.

Starts the Meridian FastAPI backend + prebuilt web workstation on http://127.0.0.1:8000
with zero API keys and zero external network requirements.

Usage:
    python run.py
    python run.py --port 8080
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "backend"))


def main() -> None:
    parser = argparse.ArgumentParser(description="Launch Meridian Evidence-First AI Finance Workbench")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port to serve on (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable hot reload for backend development")
    args = parser.parse_args()

    print("\n" + "=" * 72)
    print("  MERIDIAN — Evidence-First AI Lab for Investing & Financial Decisions")
    print("=" * 72)
    print(f"  Web Workstation : http://{args.host}:{args.port}")
    print(f"  Interactive API : http://{args.host}:{args.port}/docs")
    print("  Mode            : Educational Research Demo (Zero PII, Offline-Ready)")
    print("=" * 72 + "\n")

    uvicorn.run("meridian.api.app:app", host=args.host, port=args.port, reload=args.reload)


if __name__ == "__main__":
    main()
