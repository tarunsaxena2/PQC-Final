"""PyInstaller runtime hook: let liboqs-python find the oqs.dll that build_exe_v2.bat put next to the program.
liboqs-python searches PATH and ~/_oqs; inside a one-file exe the bundle folder is neither, so add it to PATH first."""
import os
import sys

base = getattr(sys, "_MEIPASS", None)
if base:
    os.environ["PATH"] = base + os.pathsep + os.environ.get("PATH", "")
    if hasattr(os, "add_dll_directory"):
        try:
            os.add_dll_directory(base)
        except OSError:
            pass
