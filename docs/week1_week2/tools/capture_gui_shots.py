r"""
capture_gui_shots.py - save the Day 1 GUI screenshots as PNG files, no manual capture.

Run from the repo root with the venv active (Windows cmd):

  python docs\week1_week2\tools\capture_gui_shots.py tabs
  python docs\week1_week2\tools\capture_gui_shots.py benchmark

tabs       opens code\gui_tabs.py, makes a key pair, hides and extracts a small test
           file, and saves 04_keygen.png, 05_hide.png, 06_extract.png
benchmark  opens the merged GUI of code\pqc_stego_benchmark.py (Benchmark tab), sets KEM trials 3,
           pipeline trials 2, ticks "Skip pure-Python", presses Run benchmark, waits for
           it to finish and saves 01_log.png, 02_results.png, 03_plots.png

Screenshots go to results\gui_shots\ and show the window only (not your browser or
other apps). Leave the mouse and keyboard alone while it runs and do not cover the
window. Needs Pillow (installed with matplotlib).

Options: --code-dir code   --out-dir results\gui_shots   --timeout 900
"""
import argparse
import sys
import time
import tkinter as tk
from pathlib import Path
from tkinter import ttk

from PIL import ImageGrab


PASSPHRASE = "correct horse"   # test passphrase for the screenshots


def make_dpi_aware():
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def walk(widget):
    for child in widget.winfo_children():
        yield child
        yield from walk(child)


def find_button(root, text):
    for w in walk(root):
        if w.winfo_class() == "TButton" and str(w.cget("text")) == text:
            return w
    raise RuntimeError("button not found: " + text)


def entries_by_row(frame):
    items = [w for w in walk(frame) if w.winfo_class() == "TEntry"]
    return sorted(items, key=lambda w: int(w.grid_info().get("row", 0)))


def set_entry(root, entry, value):
    root.setvar(str(entry.cget("textvariable")), value)


def pump(root, seconds):
    end = time.time() + seconds
    while time.time() < end:
        root.update()
        time.sleep(0.03)


def grab_window(root, path):
    root.lift()
    root.attributes("-topmost", True)
    pump(root, 0.8)
    x, y = root.winfo_rootx(), root.winfo_rooty()
    w, h = root.winfo_width(), root.winfo_height()
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(str(path))
    print("saved", path)


def wait_until(root, test, timeout):
    end = time.time() + timeout
    while time.time() < end:
        root.update()
        if test():
            return True
        time.sleep(0.05)
    return False


def capture_tabs(code_dir, out_dir):
    sys.path.insert(0, str(code_dir.resolve()))
    import gui_tabs

    work = Path("tmp_test")
    work.mkdir(exist_ok=True)
    carrier = (work / "carrier.wav").resolve()
    carrier.write_bytes(b"RIFFfake")
    msg = (work / "msg.txt").resolve()
    msg.write_bytes(b"hello from the screenshot tool")
    keys = (work / "shot_keys").resolve()

    make_dpi_aware()
    root = tk.Tk()
    root.title("PQC Stego tool - Keygen / Hide / Extract (MOCK facade)")
    root.geometry("760x420")
    nb = gui_tabs.build_tabs(root)
    nb.pack(fill="both", expand=True)
    pump(root, 0.5)
    tab = {i: root.nametowidget(p) for i, p in enumerate(nb.tabs())}

    # Keygen
    nb.select(0)
    pump(root, 0.3)
    kent = entries_by_row(tab[0])  # folder, passphrase, repeat passphrase
    for e, v in zip(kent, [str(keys), PASSPHRASE, PASSPHRASE]):
        set_entry(root, e, v)
    find_button(tab[0], "Generate keys").invoke()
    pump(root, 0.5)
    grab_window(root, out_dir / "04_keygen.png")

    # Hide
    nb.select(1)
    pump(root, 0.3)
    ent = entries_by_row(tab[1])  # carrier, file, ek, qkd, out
    stego = (work / "shot_stego.bin").resolve()
    for e, v in zip(ent, [carrier, msg, keys / "ek_768.bin", "", stego]):
        set_entry(root, e, str(v))
    find_button(tab[1], "Hide file").invoke()
    pump(root, 0.5)
    grab_window(root, out_dir / "05_hide.png")

    # Extract
    nb.select(2)
    pump(root, 0.3)
    ent = entries_by_row(tab[2])  # stego, dk, qkd, out
    got = (work / "shot_got.txt").resolve()
    for e, v in zip(ent, [stego, keys / "dk_768.bin", PASSPHRASE, "", got]):  # stego, dk, passphrase, qkd, out
        set_entry(root, e, str(v))
    find_button(tab[2], "Extract file").invoke()
    pump(root, 0.5)
    grab_window(root, out_dir / "06_extract.png")
    root.destroy()


def capture_benchmark(code_dir, out_dir, timeout):
    sys.path.insert(0, str(code_dir.resolve()))
    import tkinter.messagebox as mb

    import pqc_stego_benchmark as B

    mb.showinfo = lambda *a, **k: None  # the "Done" pop-up would block the script
    mb.showerror = lambda *a, **k: None
    make_dpi_aware()
    xlsx = str((Path("results") / "gui_run.xlsx").resolve())

    def automate(root, n=0):
        pump(root, 1.0)
        main_nb = next(w for w in walk(root) if w.winfo_class() == "TNotebook")
        bench = root.nametowidget(main_nb.tabs()[0])  # the Benchmark tab of the merged GUI
        nb = next(w for w in walk(bench) if w.winfo_class() == "TNotebook")  # Log / Results / Plots
        ents = entries_by_row(bench)  # rows 1..8: audio, seconds, trials, ptrials, payload, qubits, qber, out
        set_entry(root, ents[2], "3")
        set_entry(root, ents[3], "2")
        set_entry(root, ents[7], xlsx)
        cb = next(w for w in walk(bench) if w.winfo_class() == "TCheckbutton")
        root.setvar(str(cb.cget("variable")), 1)
        pump(root, 0.3)
        logbox = next(w for w in walk(bench) if w.winfo_class() == "Text")
        find_button(bench, "Run benchmark").invoke()
        done = wait_until(
            root,
            lambda: "Excel written" in logbox.get("1.0", "end") or "ERROR" in logbox.get("1.0", "end"),
            timeout)
        pump(root, 2.0)  # let the tables and plots be drawn
        if not done:
            print("WARNING: benchmark did not finish within the timeout")
        for i, name in enumerate(["01_log.png", "02_results.png", "03_plots.png"]):
            nb.select(i)
            pump(root, 1.0)
            grab_window(root, out_dir / name)
        root.destroy()

    tk.Tk.mainloop = automate
    B.run_gui()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=["tabs", "benchmark"])
    ap.add_argument("--code-dir", default="code")
    ap.add_argument("--out-dir", default=str(Path("results") / "gui_shots"))
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args()
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    code_dir = Path(a.code_dir)
    if a.what == "tabs":
        capture_tabs(code_dir, out_dir)
    else:
        capture_benchmark(code_dir, out_dir, a.timeout)
    print("Done. Check:", out_dir)


if __name__ == "__main__":
    main()
