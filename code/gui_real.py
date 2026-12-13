r"""GUI (real): four tabs, Keygen, Hide, Extract, Benchmark. Uses facade_real, so it runs the real pipeline.

    python code\gui_real.py
Passphrase fields are masked and cleared after each action. Every error is shown in plain language and nothing is
written on failure. Only liboqs results are headline results: the banner at the top says which back-end is active.
"""
import queue
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import facade_real as F  # noqa: E402

MODES = ("pqc", "hybrid-x25519", "hybrid-qkdsim")
LEVELS = ("512", "768", "1024")
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")


class App(tk.Tk):
    def __init__(self, interactive=True):
        super().__init__()
        self.interactive = interactive
        self.title("PQC (ML-KEM) hybrid audio steganography")
        self.geometry("760x640")
        self.v = {k: tk.StringVar(value=val) for k, val in dict(
            backend="auto", kg_level="768", kg_out="keys", kg_pass="", kg_pass2="", hy_carrier="", hy_file="", hy_ek="",
            hy_level="768", hy_mode="pqc", hy_qkd="", hy_out="", ex_stego="", ex_dk="", ex_qkd="", ex_out="",
            ex_pass="", status="Ready.", banner="", info="").items()}
        self.kg_hybrid, self.hy_gcm = tk.BooleanVar(value=False), tk.BooleanVar(value=False)
        self._q = queue.Queue()
        self._bench_running = False
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Label(top, text="ML-KEM back-end:").pack(side="left")
        cb = ttk.Combobox(top, textvariable=self.v["backend"], values=BACKENDS, width=12, state="readonly")
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_banner())
        ttk.Label(top, textvariable=self.v["banner"], foreground="#444").pack(side="left", padx=8)
        nb = ttk.Notebook(self)
        self.nb = nb
        nb.pack(fill="both", expand=True, padx=8, pady=4)
        self.tabs = {}
        for name, builder in (("Keygen", self._tab_keygen), ("Hide", self._tab_hide), ("Extract", self._tab_extract),
                              ("Benchmark", self._tab_bench)):
            f = ttk.Frame(nb, padding=10)
            nb.add(f, text=name)
            builder(f)
            self.tabs[name] = f
        ttk.Label(self, textvariable=self.v["status"], relief="sunken", anchor="w", padding=4).pack(fill="x", side="bottom")
        self.log = tk.Text(self, height=7, state="disabled")
        self.log.pack(fill="x", padx=8, pady=4, side="bottom")
        self.refresh_banner()

    # ------------------------------------------------------------------ layout helpers
    def _row(self, parent, r, label, key, browse=None, show=None, values=None, width=48):
        ttk.Label(parent, text=label).grid(row=r, column=0, sticky="w", pady=3)
        if values:
            w = ttk.Combobox(parent, textvariable=self.v[key], values=values, width=12, state="readonly")
        else:
            w = ttk.Entry(parent, textvariable=self.v[key], width=width, show=show or "")
        w.grid(row=r, column=1, sticky="w", padx=4)
        if browse:
            ttk.Button(parent, text="Browse...", command=lambda: self.browse(key, browse)).grid(row=r, column=2)

    def _tab_keygen(self, f):
        self._row(f, 0, "Security level", "kg_level", values=LEVELS)
        self._row(f, 1, "Output folder", "kg_out", browse="dir")
        self._row(f, 2, "Passphrase (min 8 chars)", "kg_pass", show="*")
        self._row(f, 3, "Repeat passphrase", "kg_pass2", show="*")
        ttk.Checkbutton(f, text="Hybrid X25519 + ML-KEM-768 key pair (level 768)", variable=self.kg_hybrid).grid(row=4, column=1, sticky="w")
        ttk.Button(f, text="Generate keys", command=self.run_keygen).grid(row=5, column=1, sticky="w", pady=8)

    def _tab_hide(self, f):
        self._row(f, 0, "Carrier (16-bit mono WAV)", "hy_carrier", browse="open")
        self._row(f, 1, "File to hide", "hy_file", browse="open")
        self._row(f, 2, "Receiver public key (.ek)", "hy_ek", browse="open")
        self._row(f, 3, "Security level", "hy_level", values=LEVELS)
        self._row(f, 4, "Mode", "hy_mode", values=MODES)
        self._row(f, 5, "Simulated-QKD key file", "hy_qkd", browse="open")
        self._row(f, 6, "Output stego WAV", "hy_out", browse="save")
        ttk.Checkbutton(f, text="AES-GCM instead of AES-CBC + HMAC", variable=self.hy_gcm).grid(row=7, column=1, sticky="w")
        ttk.Label(f, textvariable=self.v["info"], foreground="#444").grid(row=8, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Button(f, text="Hide file", command=self.run_hide).grid(row=9, column=1, sticky="w", pady=8)

    def _tab_extract(self, f):
        self._row(f, 0, "Stego WAV", "ex_stego", browse="open")
        self._row(f, 1, "Secret key (.dk.enc)", "ex_dk", browse="open")
        self._row(f, 2, "Passphrase", "ex_pass", show="*")
        self._row(f, 3, "Simulated-QKD key file", "ex_qkd", browse="open")
        self._row(f, 4, "Save recovered file as", "ex_out", browse="save")
        ttk.Button(f, text="Extract file", command=self.run_extract).grid(row=5, column=1, sticky="w", pady=8)

    def _tab_bench(self, f):
        ttk.Label(f, text="Quick benchmark check (3 trials, a dry run: not report data).\nThe real timing runs use tools\\harness.py "
                          "on a quiet machine.", justify="left").pack(anchor="w")
        ttk.Button(f, text="Run quick benchmark (E1 + E4, dry run)", command=self.run_benchmark).pack(anchor="w", pady=8)

    def select_tab(self, name):
        self.nb.select(self.tabs[name])
        self.update_idletasks()

    # ------------------------------------------------------------------ status helpers
    def say(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def ok(self, msg):
        self.v["status"].set("OK: " + msg)
        self.say("OK: " + msg)

    def fail(self, msg):
        self.v["status"].set("Error: " + msg)
        self.say("Error: " + msg)
        if self.interactive:
            messagebox.showerror("Error", msg)

    def refresh_banner(self):
        try:
            self.v["banner"].set(F.backend_banner(self.v["backend"].get()))
        except F.FacadeError as exc:
            self.v["banner"].set(str(exc))

    def browse(self, key, kind):
        if kind == "dir":
            p = filedialog.askdirectory()
        elif kind == "save":
            p = filedialog.asksaveasfilename()
        else:
            p = filedialog.askopenfilename()
        if p:
            self.v[key].set(p)
            if key == "hy_carrier":
                self.show_capacity()

    def show_capacity(self):
        try:
            lv, mode = int(self.v["hy_level"].get()), self.v["hy_mode"].get()
            cap = F.capacity(self.v["hy_carrier"].get())
            mx = F.max_payload_bytes(self.v["hy_carrier"].get(), lv, mode, self.hy_gcm.get())
            self.v["info"].set("Carrier capacity %d B; largest file for this setting: %d B" % (cap, mx))
        except F.FacadeError as exc:
            self.v["info"].set(str(exc))

    # ------------------------------------------------------------------ actions
    def run_keygen(self):
        try:
            if self.v["kg_pass"].get() != self.v["kg_pass2"].get():
                raise F.FacadeError("The two passphrases differ.")
            ek, dk = F.keygen(int(self.v["kg_level"].get()), self.v["kg_out"].get(), self.v["kg_pass"].get(),
                              backend=self.v["backend"].get(), hybrid=self.kg_hybrid.get())
            self.v["hy_ek"].set(str(ek))
            self.v["ex_dk"].set(str(dk))
            self.ok("keys written: %s and %s" % (Path(ek).name, Path(dk).name))
        except (F.FacadeError, ValueError) as exc:
            self.fail(str(exc))
        finally:
            self.v["kg_pass"].set("")
            self.v["kg_pass2"].set("")

    def run_hide(self):
        try:
            out = F.hide(self.v["hy_carrier"].get(), self.v["hy_file"].get(), self.v["hy_ek"].get(),
                         int(self.v["hy_level"].get()), self.v["hy_mode"].get(),
                         qkd_key_file=self.v["hy_qkd"].get() or None, out=self.v["hy_out"].get() or None,
                         backend=self.v["backend"].get(), gcm=self.hy_gcm.get())
            self.v["ex_stego"].set(str(out))
            self.ok("stego file written: %s" % out)
        except (F.FacadeError, ValueError) as exc:
            self.fail(str(exc))

    def run_extract(self):
        try:
            out = F.extract(self.v["ex_stego"].get(), self.v["ex_dk"].get(), self.v["ex_pass"].get(),
                            qkd_key_file=self.v["ex_qkd"].get() or None, out=self.v["ex_out"].get() or None,
                            backend=self.v["backend"].get())
            self.ok("file recovered: %s" % out)
        except (F.FacadeError, ValueError) as exc:
            self.fail(str(exc))
        finally:
            self.v["ex_pass"].set("")

    def run_benchmark(self, command=None):
        if self._bench_running:
            return
        self._bench_running = True
        root = HERE.parent
        cmds = [command] if command else [
            [sys.executable, str(root / "tools" / "harness.py"), "--only", "E1,E4", "--dry-run", "--machine", "gui"]]
        self.v["status"].set("Running benchmark...")

        def work():
            rc = 0
            for cmd in cmds:
                p = subprocess.Popen(cmd, cwd=str(root), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                for line in p.stdout:
                    self._q.put(line.rstrip())
                rc = p.wait() or rc
            self._q.put(("done", rc))
        threading.Thread(target=work, daemon=True).start()
        self.after(100, self._poll)

    def _poll(self):
        try:
            while True:
                item = self._q.get_nowait()
                if isinstance(item, tuple):
                    self._bench_running = False
                    (self.ok if item[1] == 0 else self.fail)("benchmark finished" if item[1] == 0 else "benchmark failed")
                    return
                self.say(item)
        except queue.Empty:
            pass
        self.after(100, self._poll)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--screenshots" in argv:                       # python code\gui_real.py --screenshots [--out DIR]
        import gui_screenshots
        out = argv[argv.index("--out") + 1] if "--out" in argv else None
        return gui_screenshots.main(out)
    App().mainloop()


if __name__ == "__main__":
    sys.exit(main())
