"""
gui_tabs.py - Keygen, Hide and Extract tabs on the MOCK facade.

Run on its own:   python code\\gui_tabs.py
<<<<<<< HEAD
build_tabs(parent, notebook=nb) adds the three tabs to an existing notebook
(the merged GUI in pqc_stego_benchmark.py does this). Integration day: change only the facade import.
=======
Later, build_tabs(parent) is dropped into the main window next to the
existing Benchmark tab. Integration day: change only the facade import.
>>>>>>> origin/main

The run_* functions hold the logic and return (ok, message), so they can be
tested without opening a window:   python code\\gui_tabs.py --selftest
"""
import sys
from pathlib import Path

import facade_mock as facade  # swap for the real facade on integration day


# ---------------------------------------------------------------- logic
def _need(value, what):
    if not str(value).strip():
        return "Please choose the %s." % what
    return None


<<<<<<< HEAD
def _banner(backend):
    return facade.backend_banner(backend)


def run_keygen(level, out_dir, passphrase, confirm, backend="auto"):
    msg = _need(out_dir, "folder for the key files")
    if msg:
        return False, msg
    if passphrase != confirm:
        return False, "The two passphrases are not the same."
    try:
        ek, dk = facade.keygen(int(level), out_dir, passphrase, backend=backend)
    except facade.WeakPassphraseError as err:
        return False, str(err)
=======
def run_keygen(level, out_dir):
    msg = _need(out_dir, "folder for the key files")
    if msg:
        return False, msg
    try:
        ek, dk = facade.keygen(int(level), out_dir)
>>>>>>> origin/main
    except facade.FacadeError as err:
        return False, str(err)
    except OSError as err:
        return False, "Could not write the key files: %s" % err
<<<<<<< HEAD
    return True, ("Keys created.\nPublic key (give to sender): %s\nPrivate key (keep secret, protected by your passphrase): %s\n%s"
                  % (ek, dk, _banner(backend)))


def run_hide(carrier, file, ek, level, mode, qkd_key_file, out, backend="auto"):
=======
    return True, "Keys created.\nPublic key (give to sender): %s\nPrivate key (keep secret): %s" % (ek, dk)


def run_hide(carrier, file, ek, level, mode, qkd_key_file, out):
>>>>>>> origin/main
    for value, what in ((carrier, "carrier audio file"), (file, "file to hide"),
                        (ek, "receiver's public key")):
        msg = _need(value, what)
        if msg:
            return False, msg
    try:
        path = facade.hide(carrier, file, ek, int(level), mode,
                           qkd_key_file=(qkd_key_file.strip() or None),
<<<<<<< HEAD
                           out=(out.strip() or None), backend=backend)
=======
                           out=(out.strip() or None))
>>>>>>> origin/main
    except facade.PayloadTooLargeError as err:
        return False, "The file is too big for this carrier. %s" % err
    except facade.FacadeError as err:
        return False, str(err)
    except OSError as err:
        return False, "File problem: %s" % err
<<<<<<< HEAD
    return True, "Done. Stego file written to:\n%s\n%s" % (path, _banner(backend))


def run_extract(stego, dk, passphrase, qkd_key_file, out, backend="auto"):
=======
    return True, "Done. Stego file written to:\n%s" % path


def run_extract(stego, dk, qkd_key_file, out):
>>>>>>> origin/main
    for value, what in ((stego, "stego file"), (dk, "private key file")):
        msg = _need(value, what)
        if msg:
            return False, msg
<<<<<<< HEAD
    if not passphrase:
        return False, "Please type the passphrase of the private key."
    try:
        path = facade.extract(stego, dk, passphrase, qkd_key_file=(qkd_key_file.strip() or None),
                              out=(out.strip() or None), backend=backend)
    except facade.WrongPassphraseError:
        return False, "Wrong passphrase. Nothing was extracted."
=======
    try:
        path = facade.extract(stego, dk, qkd_key_file=(qkd_key_file.strip() or None),
                              out=(out.strip() or None))
>>>>>>> origin/main
    except facade.KeyMismatchError:
        return False, "Wrong key: this private key does not open this stego file. Nothing was extracted."
    except facade.FacadeError as err:
        return False, str(err)
    except OSError as err:
        return False, "File problem: %s" % err
<<<<<<< HEAD
    return True, "Done. Hidden file written to:\n%s\n%s" % (path, _banner(backend))


# ---------------------------------------------------------------- UI
def build_tabs(parent, notebook=None):
    import tkinter as tk
    from tkinter import ttk, filedialog

    nb = notebook if notebook is not None else ttk.Notebook(parent)
=======
    return True, "Done. Hidden file written to:\n%s" % path


# ---------------------------------------------------------------- UI
def build_tabs(parent):
    import tkinter as tk
    from tkinter import ttk, filedialog

    nb = ttk.Notebook(parent)
>>>>>>> origin/main

    def make_tab(title):
        f = ttk.Frame(nb, padding=10)
        nb.add(f, text=title)
        return f

<<<<<<< HEAD
    def field(frame, label, var, r, browse=None, save=False, secret=False):
        ttk.Label(frame, text=label).grid(row=r, column=0, sticky="w", pady=3)
        e = ttk.Entry(frame, textvariable=var, width=52, show=("*" if secret else ""))
=======
    def field(frame, label, var, r, browse=None, save=False):
        ttk.Label(frame, text=label).grid(row=r, column=0, sticky="w", pady=3)
        e = ttk.Entry(frame, textvariable=var, width=52)
>>>>>>> origin/main
        e.grid(row=r, column=1, pady=3, padx=4)
        if browse == "file":
            def pick():
                p = (filedialog.asksaveasfilename() if save else filedialog.askopenfilename())
                if p:
                    var.set(p)
            ttk.Button(frame, text="...", width=3, command=pick).grid(row=r, column=2)
        elif browse == "dir":
            def pick_dir():
                p = filedialog.askdirectory()
                if p:
                    var.set(p)
            ttk.Button(frame, text="...", width=3, command=pick_dir).grid(row=r, column=2)
        return e

    def status_box(frame, r):
        lbl = ttk.Label(frame, text="", wraplength=620, justify="left")
        lbl.grid(row=r, column=0, columnspan=3, sticky="w", pady=10)
        return lbl

    def show(lbl, result):
        ok, message = result
        lbl.config(text=message, foreground=("#1a7f37" if ok else "#c62828"))

    # ---- Keygen
    t = make_tab("Keygen")
    level = tk.StringVar(value="768")
    kdir = tk.StringVar(value=str(Path("keys").resolve()))
<<<<<<< HEAD
    kpass, kconf = tk.StringVar(), tk.StringVar()
    kback = tk.StringVar(value="auto")
=======
>>>>>>> origin/main
    ttk.Label(t, text="Security level").grid(row=0, column=0, sticky="w", pady=3)
    ttk.Combobox(t, textvariable=level, values=[str(x) for x in facade.LEVELS],
                 state="readonly", width=8).grid(row=0, column=1, sticky="w", padx=4)
    field(t, "Save keys in folder", kdir, 1, browse="dir")
<<<<<<< HEAD
    field(t, "Passphrase (min 8 characters)", kpass, 2, secret=True)
    field(t, "Repeat passphrase", kconf, 3, secret=True)
    ttk.Label(t, text="Back-end").grid(row=4, column=0, sticky="w", pady=3)
    ttk.Combobox(t, textvariable=kback, values=list(facade.BACKENDS),
                 state="readonly", width=14).grid(row=4, column=1, sticky="w", padx=4)
    k_status = status_box(t, 6)
    ttk.Button(t, text="Generate keys",
               command=lambda: show(k_status, run_keygen(level.get(), kdir.get(), kpass.get(),
                                                         kconf.get(), kback.get()))
               ).grid(row=5, column=0, sticky="w", pady=6)
=======
    k_status = status_box(t, 3)
    ttk.Button(t, text="Generate keys",
               command=lambda: show(k_status, run_keygen(level.get(), kdir.get()))
               ).grid(row=2, column=0, sticky="w", pady=6)
>>>>>>> origin/main

    # ---- Hide
    t = make_tab("Hide")
    carrier, hfile, hek = tk.StringVar(), tk.StringVar(), tk.StringVar()
    hlevel, hmode = tk.StringVar(value="768"), tk.StringVar(value="pqc")
    hqkd, hout = tk.StringVar(), tk.StringVar()
    field(t, "Carrier audio", carrier, 0, browse="file")
    field(t, "File to hide", hfile, 1, browse="file")
    field(t, "Receiver public key (ek)", hek, 2, browse="file")
    ttk.Label(t, text="Security level").grid(row=3, column=0, sticky="w", pady=3)
    ttk.Combobox(t, textvariable=hlevel, values=[str(x) for x in facade.LEVELS],
                 state="readonly", width=8).grid(row=3, column=1, sticky="w", padx=4)
    ttk.Label(t, text="Mode").grid(row=4, column=0, sticky="w", pady=3)
    ttk.Combobox(t, textvariable=hmode, values=sorted(facade.MODES),
                 state="readonly", width=18).grid(row=4, column=1, sticky="w", padx=4)
    qkd_entry = field(t, "QKD key file (simulation)", hqkd, 5, browse="file")
    field(t, "Output file (optional)", hout, 6, browse="file", save=True)
<<<<<<< HEAD
    hback = tk.StringVar(value="auto")
    ttk.Label(t, text="Back-end").grid(row=7, column=0, sticky="w", pady=3)
    ttk.Combobox(t, textvariable=hback, values=list(facade.BACKENDS),
                 state="readonly", width=14).grid(row=7, column=1, sticky="w", padx=4)
    h_status = status_box(t, 9)
=======
    h_status = status_box(t, 8)
>>>>>>> origin/main

    def sync_qkd(*_):
        qkd_entry.config(state=("normal" if hmode.get() == "hybrid-qkdsim" else "disabled"))
    hmode.trace_add("write", sync_qkd)
    sync_qkd()
    ttk.Button(t, text="Hide file",
               command=lambda: show(h_status, run_hide(carrier.get(), hfile.get(), hek.get(),
                                                       hlevel.get(), hmode.get(), hqkd.get(),
<<<<<<< HEAD
                                                       hout.get(), hback.get()))
               ).grid(row=8, column=0, sticky="w", pady=6)

    # ---- Extract
    t = make_tab("Extract")
    stego, edk, epass, eqkd, eout = (tk.StringVar() for _ in range(5))
    eback = tk.StringVar(value="auto")
    field(t, "Stego file", stego, 0, browse="file")
    field(t, "Private key (dk)", edk, 1, browse="file")
    field(t, "Passphrase", epass, 2, secret=True)
    field(t, "QKD key file (hybrid-qkdsim only)", eqkd, 3, browse="file")
    field(t, "Output file (optional)", eout, 4, browse="file", save=True)
    ttk.Label(t, text="Back-end").grid(row=5, column=0, sticky="w", pady=3)
    ttk.Combobox(t, textvariable=eback, values=list(facade.BACKENDS),
                 state="readonly", width=14).grid(row=5, column=1, sticky="w", padx=4)
    e_status = status_box(t, 7)
    ttk.Button(t, text="Extract file",
               command=lambda: show(e_status, run_extract(stego.get(), edk.get(), epass.get(),
                                                          eqkd.get(), eout.get(), eback.get()))
               ).grid(row=6, column=0, sticky="w", pady=6)
=======
                                                       hout.get()))
               ).grid(row=7, column=0, sticky="w", pady=6)

    # ---- Extract
    t = make_tab("Extract")
    stego, edk, eqkd, eout = tk.StringVar(), tk.StringVar(), tk.StringVar(), tk.StringVar()
    field(t, "Stego file", stego, 0, browse="file")
    field(t, "Private key (dk)", edk, 1, browse="file")
    field(t, "QKD key file (hybrid-qkdsim only)", eqkd, 2, browse="file")
    field(t, "Output file (optional)", eout, 3, browse="file", save=True)
    e_status = status_box(t, 5)
    ttk.Button(t, text="Extract file",
               command=lambda: show(e_status, run_extract(stego.get(), edk.get(),
                                                          eqkd.get(), eout.get()))
               ).grid(row=4, column=0, sticky="w", pady=6)
>>>>>>> origin/main
    return nb


def _selftest():
    import tempfile
<<<<<<< HEAD
    PW = "correct horse"
=======
>>>>>>> origin/main
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        carrier = td / "c.wav"
        carrier.write_bytes(b"RIFFfake")
        msg = td / "m.txt"
        msg.write_bytes(b"gui test")
        qkd = td / "q.key"
        qkd.write_bytes(b"simulation")
<<<<<<< HEAD
        ok, m = run_keygen("768", td / "k", "short", "short")
        assert not ok and "at least 8" in m
        ok, m = run_keygen("768", td / "k", PW, "different one")
        assert not ok and "not the same" in m
        ok, _ = run_keygen("768", td / "k", PW, PW)
        assert ok
        ek, dk = td / "k" / "ek_768.bin", td / "k" / "dk_768.bin"
        ok, _ = run_keygen("768", td / "k2", PW, PW)
=======
        ok, _ = run_keygen("768", td / "k")
        assert ok
        ek, dk = td / "k" / "ek_768.bin", td / "k" / "dk_768.bin"
        ok, _ = run_keygen("768", td / "k2")
>>>>>>> origin/main
        dk_other = td / "k2" / "dk_768.bin"

        ok, m = run_hide("", msg, ek, "768", "pqc", "", "")
        assert not ok and "carrier" in m
        ok, _ = run_hide(carrier, msg, ek, "768", "pqc", "", str(td / "s.bin"))
        assert ok
<<<<<<< HEAD
        ok, m = run_extract(td / "s.bin", dk_other, PW, "", "")
        assert not ok and "Wrong key" in m
        ok, m = run_extract(td / "s.bin", dk, "not the passphrase", "", "")
        assert not ok and "Wrong passphrase" in m
        ok, m = run_extract(td / "s.bin", dk, "", "", "")
        assert not ok and "passphrase" in m
        ok, _ = run_extract(td / "s.bin", dk, PW, "", str(td / "out.txt"))
=======
        ok, m = run_extract(td / "s.bin", dk_other, "", "")
        assert not ok and "Wrong key" in m
        ok, _ = run_extract(td / "s.bin", dk, "", str(td / "out.txt"))
>>>>>>> origin/main
        assert ok and (td / "out.txt").read_bytes() == b"gui test"
        ok, m = run_hide(carrier, msg, ek, "768", "hybrid-qkdsim", "", "")
        assert not ok and "simulated-QKD" in m
        ok, _ = run_hide(carrier, msg, ek, "768", "hybrid-qkdsim", str(qkd), str(td / "s2.bin"))
        assert ok
        big = td / "big.bin"
        big.write_bytes(b"x" * (facade.MOCK_CAPACITY + 1))
        ok, m = run_hide(carrier, big, ek, "768", "pqc", "", "")
        assert not ok and "too big" in m
    print("gui_tabs selftest: PASS")


def main():
    if "--selftest" in sys.argv:
        _selftest()
        return
    import tkinter as tk
    root = tk.Tk()
    root.title("PQC Stego tool - Keygen / Hide / Extract (MOCK facade)")
<<<<<<< HEAD
    root.geometry("780x520")
=======
    root.geometry("760x420")
>>>>>>> origin/main
    build_tabs(root).pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
