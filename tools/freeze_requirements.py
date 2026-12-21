r"""Pin the exact package versions of this machine into requirements.txt (Python 3.14, Windows).

    python tools\freeze_requirements.py              # shows what would be written and any change
    python tools\freeze_requirements.py --write      # writes requirements.txt
Only the packages the project imports are pinned; pip installs their own dependencies. liboqs-python builds liboqs on
first import, so it needs Git, CMake and the Visual Studio C++ Build Tools (see README.md).
"""
import argparse
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ["numpy", "scipy", "cryptography", "openpyxl", "matplotlib", "psutil", "pytest", "liboqs-python"]


def pinned():
    lines, missing = [], []
    for p in PACKAGES:
        try:
            lines.append(f"{p}=={metadata.version(p)}")
        except metadata.PackageNotFoundError:
            missing.append(p)
    return lines, missing


def render(lines):
    head = [f"# Python {sys.version_info.major}.{sys.version_info.minor} on Windows 10/11 64-bit",
            "# Pinned from the machine that produced the results. Install: pip install -r requirements.txt",
            "# liboqs-python needs Git, CMake on PATH and Visual Studio C++ Build Tools (it builds liboqs on first import;",
            "# run that first import from an x64 Native Tools prompt, otherwise it fails and liboqs is reported as not available)."]
    return "\n".join(head + lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    lines, missing = pinned()
    if missing:
        sys.exit("Not installed in this environment: " + ", ".join(missing))
    text = render(lines)
    target = ROOT / "requirements.txt"
    old = target.read_text(encoding="utf-8-sig") if target.exists() else ""
    print(text)
    if old == text:
        print("requirements.txt is already up to date.")
    elif a.write:
        target.write_text(text, encoding="utf-8")
        print("wrote requirements.txt")
    else:
        print("requirements.txt differs: run with --write to replace it.")


if __name__ == "__main__":
    main()
