"""T13: --selftest and --cli --quick of the benchmark script exit 0 (skipped if the script is not in the repo)."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "code" / "pqc_stego_benchmark.py"


@pytest.mark.skipif(not SCRIPT.is_file(), reason="code/pqc_stego_benchmark.py not in the repo")
def test_benchmark_selftest_exits_zero():
    r = subprocess.run([sys.executable, str(SCRIPT), "--selftest"], capture_output=True, text=True, timeout=900, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-400:] + r.stderr[-400:]


@pytest.mark.skipif(not SCRIPT.is_file(), reason="code/pqc_stego_benchmark.py not in the repo")
def test_benchmark_cli_quick_exits_zero(tmp_path):
    r = subprocess.run([sys.executable, str(SCRIPT), "--cli", "--quick", "--out", str(tmp_path / "q.xlsx"),
                        "--json", str(tmp_path / "q.json")], capture_output=True, text=True, timeout=1800, cwd=ROOT)
    assert r.returncode == 0, r.stdout[-400:] + r.stderr[-400:]
    assert (tmp_path / "q.json").is_file()
