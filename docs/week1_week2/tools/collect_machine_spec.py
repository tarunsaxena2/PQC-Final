r"""
collect_machine_spec.py - record the machine and software versions for a result sheet (V7-9).

Usage (cmd, venv active, from the repo root):
  python docs\week1_week2\tools\collect_machine_spec.py
Writes results\machine_spec_<COMPUTERNAME>.json and prints a Markdown table.
Does not change any system setting. The power plan, Defender and Windows Update
items are manual: tick them in timing_machine_proposal.md.
"""
import json
import os
import platform
import subprocess
import sys
from importlib import metadata as md
from pathlib import Path

PKGS = ["cryptography", "numpy", "scipy", "psutil", "matplotlib", "openpyxl",
        "pytest", "liboqs-python"]


def run(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return out.stdout.strip() or None
    except Exception:
        return None


def cpu_name():
    if os.name == "nt":
        name = run(["powershell", "-NoProfile", "-Command",
                    "(Get-CimInstance Win32_Processor).Name"])
        if name:
            return name
    return platform.processor() or "unknown"


def main():
    info = {"python": sys.version.split()[0], "platform": platform.platform(),
            "machine": platform.machine(), "cpu": cpu_name()}
    try:
        import psutil
        info["cores_physical"] = psutil.cpu_count(logical=False)
        info["cores_logical"] = psutil.cpu_count(logical=True)
        info["ram_gib"] = round(psutil.virtual_memory().total / 2**30, 1)
    except Exception as err:
        info["psutil_error"] = str(err)
    if os.name == "nt":
        info["power_plan"] = run(["powercfg", "/getactivescheme"])
    for p in PKGS:
        try:
            info[p] = md.version(p)
        except md.PackageNotFoundError:
            info[p] = "not installed"
    name = os.environ.get("COMPUTERNAME", platform.node() or "machine")
    out = Path("results") / ("machine_spec_%s.json" % name)
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(info, indent=2), encoding="utf-8")
    print("| Item | Value |\n|---|---|")
    for k, v in info.items():
        print("| %s | %s |" % (k, v))
    print("\nWritten:", out)


if __name__ == "__main__":
    main()
