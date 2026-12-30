r"""
smoke_t12_gui.py - T12 GUI smoke test: Benchmark tab, Keygen, Hide, Extract (and a wrong-key check).

Run from the repo root with the venv active (needs a screen; do not touch the mouse while it runs):
    python docs\week1_week2\tools\smoke_t12_gui.py
Prints PASS/FAIL per step, writes results\t12_gui_smoke.txt, exit code 0 only if every step passed.
Uses the facade imported by code\gui_tabs.py (the mock until integration day).
"""
import sys
import tkinter as tk
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import capture_gui_shots as C  # shared helpers: walk, pump, find_button, entries_by_row ...

RESULTS = []
PW = "correct horse"   # test passphrase (at least 8 characters)


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print(("PASS" if ok else "FAIL"), name, detail)


def status_text(tab):
    for w in C.walk(tab):
        if w.winfo_class() == "TLabel" and str(w.cget("wraplength")) == "620":
            return str(w.cget("text"))
    return ""


def main():
    code_dir = Path("code").resolve()
    sys.path.insert(0, str(code_dir))
    import tkinter.messagebox as mb

    import pqc_stego_benchmark as B

    mb.showinfo = lambda *a, **k: None
    mb.showerror = lambda *a, **k: None
    C.make_dpi_aware()
    work = Path("tmp_test").resolve()
    work.mkdir(exist_ok=True)
    carrier, msg = work / "t12_carrier.wav", work / "t12_msg.txt"
    carrier.write_bytes(b"RIFFfake")
    msg.write_bytes(b"t12 smoke test payload")
    keys, keys2 = work / "t12_keys", work / "t12_keys2"
    stego, got = work / "t12_stego.bin", work / "t12_got.txt"
    xlsx = work / "t12_run.xlsx"

    def automate(root, n=0):
        C.pump(root, 1.0)
        main_nb = next(w for w in C.walk(root) if w.winfo_class() == "TNotebook")
        titles = [main_nb.tab(i, "text") for i in range(main_nb.index("end"))]
        check("four tabs present", titles == ["Benchmark", "Keygen", "Hide", "Extract"], str(titles))
        if len(titles) < 4:
            root.destroy()
            return
        tabs = [root.nametowidget(p) for p in main_nb.tabs()]

        # Benchmark tab: short run
        bench = tabs[0]
        ents = C.entries_by_row(bench)
        C.set_entry(root, ents[2], "2")
        C.set_entry(root, ents[3], "2")
        C.set_entry(root, ents[4], "1,4")
        C.set_entry(root, ents[7], str(xlsx))
        cb = next(w for w in C.walk(bench) if w.winfo_class() == "TCheckbutton")
        root.setvar(str(cb.cget("variable")), 1)
        logbox = next(w for w in C.walk(bench) if w.winfo_class() == "Text")
        C.find_button(bench, "Run benchmark").invoke()
        done = C.wait_until(root, lambda: "Excel written" in logbox.get("1.0", "end")
                            or "ERROR" in logbox.get("1.0", "end"), 600)
        C.pump(root, 1.0)
        trees = [w for w in C.walk(bench) if w.winfo_class() == "Treeview"]
        rows = sum(len(t.get_children()) for t in trees)
        check("Benchmark run finished and wrote Excel", done and xlsx.exists())
        check("Benchmark tables have rows", rows > 0, "%d rows" % rows)

        # Keygen
        main_nb.select(1)
        C.pump(root, 0.3)
        kent = C.entries_by_row(tabs[1])  # folder, passphrase, repeat passphrase
        for e, v in zip(kent, [str(keys), PW, PW]):
            C.set_entry(root, e, v)
        C.find_button(tabs[1], "Generate keys").invoke()
        C.pump(root, 0.5)
        check("Keygen tab", status_text(tabs[1]).startswith("Keys created"), status_text(tabs[1])[:60])
        C.set_entry(root, kent[0], str(keys2))
        C.find_button(tabs[1], "Generate keys").invoke()
        C.pump(root, 0.5)
        C.set_entry(root, kent[1], "short")
        C.set_entry(root, kent[2], "short")
        C.find_button(tabs[1], "Generate keys").invoke()
        C.pump(root, 0.5)
        check("Keygen rejects a short passphrase", "at least 8" in status_text(tabs[1]), status_text(tabs[1])[:60])

        # Hide
        main_nb.select(2)
        C.pump(root, 0.3)
        for e, v in zip(C.entries_by_row(tabs[2]), [carrier, msg, keys / "ek_768.bin", "", stego]):
            C.set_entry(root, e, str(v))
        C.find_button(tabs[2], "Hide file").invoke()
        C.pump(root, 0.5)
        check("Hide tab", status_text(tabs[2]).startswith("Done"), status_text(tabs[2])[:60])

        # Extract (right key, then wrong key)
        main_nb.select(3)
        C.pump(root, 0.3)
        ent = C.entries_by_row(tabs[3])
        for e, v in zip(ent, [stego, keys / "dk_768.bin", PW, "", got]):  # stego, dk, passphrase, qkd, out
            C.set_entry(root, e, str(v))
        C.find_button(tabs[3], "Extract file").invoke()
        C.pump(root, 0.5)
        check("Extract tab", status_text(tabs[3]).startswith("Done") and got.exists()
              and got.read_bytes() == msg.read_bytes(), status_text(tabs[3])[:60])
        C.set_entry(root, ent[1], str(keys2 / "dk_768.bin"))
        C.find_button(tabs[3], "Extract file").invoke()
        C.pump(root, 0.5)
        check("Extract with wrong key fails cleanly", "Wrong key" in status_text(tabs[3]), status_text(tabs[3])[:60])
        C.set_entry(root, ent[1], str(keys / "dk_768.bin"))
        C.set_entry(root, ent[2], "not the passphrase")
        C.find_button(tabs[3], "Extract file").invoke()
        C.pump(root, 0.5)
        check("Extract with wrong passphrase fails cleanly", "Wrong passphrase" in status_text(tabs[3]), status_text(tabs[3])[:60])
        root.destroy()

    tk.Tk.mainloop = automate
    B.run_gui()
    Path("results").mkdir(exist_ok=True)
    lines = ["%s  %s  %s" % ("PASS" if ok else "FAIL", n, d) for n, ok, d in RESULTS]
    lines.append("T12 overall: " + ("PASS" if RESULTS and all(ok for _, ok, _ in RESULTS) else "FAIL"))
    (Path("results") / "t12_gui_smoke.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n" + lines[-1] + "  -> results\\t12_gui_smoke.txt")
    sys.exit(0 if RESULTS and all(ok for _, ok, _ in RESULTS) else 1)


if __name__ == "__main__":
    main()
