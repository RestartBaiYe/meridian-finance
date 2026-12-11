"""
Capture crisp 3:2 (1500x1000) live screenshot(s) of the running Meridian web workstation
for the Devpost Image Gallery (Best User Interface showcase).
"""

from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = PROJECT_ROOT / "devpost-media"
EDGE_PATH = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    port = 8021
    proc = subprocess.Popen(
        [sys.executable, str(PROJECT_ROOT / "run.py"), "--port", str(port)],
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        # Wait for health + warm initial arena cache so page renders live KPIs immediately
        for _ in range(30):
            try:
                r = requests.get(f"http://127.0.0.1:{port}/api/health", timeout=2)
                if r.status_code == 200:
                    break
            except Exception:
                time.sleep(0.4)

        # Warm default arena endpoint so the SPA loads in <150ms during headless capture
        requests.post(
            f"http://127.0.0.1:{port}/api/arena/run",
            json={
                "universe_id": "etf_multi_asset",
                "start_date": "2007-06-01",
                "end_date": None,
                "rebalance_freq": "monthly",
                "cost_bps": 10,
                "slippage_bps": 5,
                "execution_lag_days": 1,
                "lookback_days": 126,
                "initial_capital": 10000,
                "strategies": [
                    "equal_weight",
                    "benchmark_60_40",
                    "min_variance_lw",
                    "hrp",
                    "meridian_hmm_hrp",
                    "meridian_conformal_bl",
                ],
                "focus_strategy": "meridian_hmm_hrp",
                "audience": "beginner",
            },
            timeout=90,
        )

        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            profile_dir = Path(tmp) / "edge_profile"
            out_png = OUT_DIR / "07_live_ui_workstation_3x2.png"
            cmd = [
                str(EDGE_PATH),
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                f"--user-data-dir={profile_dir}",
                "--virtual-time-budget=6000",
                "--window-size=1500,1000",
                f"--screenshot={out_png}",
                f"http://127.0.0.1:{port}/",
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        print(f"Captured live UI screenshot: {out_png} ({out_png.stat().st_size / 1024:.1f} KB)")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    sys.exit(main())
