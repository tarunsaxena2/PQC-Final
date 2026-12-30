r"""GUI (real): four tabs, Keygen, Hide, Extract, Benchmark. Uses facade_cv2 (container v2): every hide is
signed and every extract checks the pinned sender.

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

import facade_cv2 as F  # noqa: E402
import facade_v2 as R  # noqa: E402  (error classes)
from key_layer import ek_file_info  # noqa: E402

MODES = ("auto", "pqc", "hybrid-x25519", "hybrid-qkdsim")
LEVELS = ("512", "768", "1024")
BACKENDS = ("auto", "liboqs", "openssl", "pure-python")


class Core:
    """Widgets and actions. Used by App (own window) and Embedded (tabs inside another window)."""

    def setup(self, host, nb, interactive):
        self.interactive = interactive
        self.v = {k: tk.StringVar(self, value=val) for k, val in dict(
            sk_name="sender", sk_pass="", sk_pass2="", pin_store=str(Path("keys") / "pins.json"), pin_vk="", pin_fp="",
            pin_name="sender", hy_rpins=str(Path("keys") / "receiver_pins.json"), hy_receiver="receiver", rk_vk="", rk_fp="", rx_name="receiver", stego_key="", rx_pass="", rx_pass2="", hy_sign="", hy_signpass="", ex_ek="", ex_pins=str(Path("keys") / "pins.json"),
            ex_sender="sender",
            backend="auto", kg_level="768", kg_out="keys", kg_pass="", kg_pass2="", hy_carrier="", hy_file="", hy_ek="",
            hy_level="768", hy_mode="auto", hy_qkd="", hy_out="", ex_stego="", ex_dk="", ex_qkd="", ex_out="",
            ex_pass="", status="Ready.", banner="", info="").items()}
        self.kg_hybrid = tk.BooleanVar(self, value=True)
        self._q = queue.Queue()
        self._bench_running = False
        top = ttk.Frame(host)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Label(top, text="ML-KEM back-end:").pack(side="left")
        cb = ttk.Combobox(top, textvariable=self.v["backend"], values=BACKENDS, width=12, state="readonly")
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.refresh_banner())
        ttk.Label(top, textvariable=self.v["banner"], foreground="#444").pack(side="left", padx=8)
        if nb is None:
            nb = ttk.Notebook(host)
            nb.pack(fill="both", expand=True, padx=8, pady=4)
        self.nb = nb
        self.tabs = {}
        for name, builder in (("Keygen", self._tab_keygen), ("Hide", self._tab_hide), ("Extract", self._tab_extract),
                              ("Benchmark", self._tab_bench)):
            f = ttk.Frame(nb, padding=10)
            nb.add(f, text=name)
            builder(f)
            self.tabs[name] = f
        ttk.Label(host, textvariable=self.v["status"], relief="sunken", anchor="w", padding=4).pack(fill="x", side="bottom")
        self.log = tk.Text(host, height=5, state="disabled")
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
        self._row(f, 2, "Passphrase (min 12 chars)", "kg_pass", show="*")
        self._row(f, 3, "Repeat passphrase", "kg_pass2", show="*")
        ttk.Checkbutton(f, text="Hybrid X25519 + ML-KEM-768 key pair (level 768)", variable=self.kg_hybrid).grid(row=4, column=1, sticky="w")
        ttk.Button(f, text="Generate keys", command=self.run_keygen).grid(row=5, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Sender: create a signing key").grid(row=6, column=0, sticky="w", pady=(10, 2))
        self._row(f, 7, "Sender name", "sk_name")
        self._row(f, 8, "Signing passphrase", "sk_pass", show="*")
        self._row(f, 9, "Repeat passphrase", "sk_pass2", show="*")
        ttk.Button(f, text="Create signing key", command=self.run_sign_keygen).grid(row=10, column=1, sticky="w", pady=4)
        ttk.Label(f, text="Receiver: pin the sender").grid(row=11, column=0, sticky="w", pady=(10, 2))
        self._row(f, 12, "Sender key (.sigvk)", "pin_vk", browse="open")
        self._row(f, 13, "Fingerprint (from sender)", "pin_fp")
        self._row(f, 14, "Sender name", "pin_name")
        self._row(f, 15, "Pin store (pins.json)", "pin_store")
        ttk.Button(f, text="Pin sender", command=self.run_pin).grid(row=16, column=1, sticky="w", pady=4)

    def _tab_hide(self, f):
        self._row(f, 0, "Carrier (16-bit mono WAV)", "hy_carrier", browse="open")
        self._row(f, 1, "File to hide", "hy_file", browse="open")
        self._row(f, 2, "Receiver public key (.ek)", "hy_ek", browse="open")
        self._row(f, 3, "Security level", "hy_level", values=LEVELS)
        self._row(f, 4, "Mode", "hy_mode", values=MODES)
        self._row(f, 5, "Simulated-QKD key file", "hy_qkd", browse="open")
        self._row(f, 6, "Output stego WAV", "hy_out", browse="save")
        self._row(f, 7, "Signing key (.sigsk.enc)", "hy_sign", browse="open")
        self._row(f, 17, "Secret stego key file", "stego_key", browse="open")
        self._row(f, 10, "Signing passphrase", "hy_signpass", show="*")
        self._row(f, 8, "Receiver pin store", "hy_rpins", browse="open")
        self._row(f, 9, "Pinned receiver name", "hy_receiver")
        ttk.Label(f, textvariable=self.v["info"], foreground="#444").grid(row=11, column=0, columnspan=3, sticky="w", pady=4)
        ttk.Button(f, text="Hide file", command=self.run_hide).grid(row=12, column=1, sticky="w", pady=8)
        ttk.Label(f, text="Sender, once: pin the receiver (into the store and name above)").grid(
            row=13, column=0, columnspan=3, sticky="w", pady=(10, 2))
        self._row(f, 14, "Receiver identity (.sigvk)", "rk_vk", browse="open")
        self._row(f, 15, "Fingerprint (from receiver)", "rk_fp")
        ttk.Button(f, text="Pin receiver", command=self.run_pin_receiver).grid(row=16, column=1, sticky="w", pady=4)

    def _tab_extract(self, f):
        self._row(f, 0, "Stego WAV", "ex_stego", browse="open")
        self._row(f, 1, "Secret key (.dk.enc)", "ex_dk", browse="open")
        self._row(f, 2, "Passphrase", "ex_pass", show="*")
        self._row(f, 3, "Simulated-QKD key file", "ex_qkd", browse="open")
        self._row(f, 4, "Save recovered file as", "ex_out", browse="save")
        self._row(f, 5, "Receiver public key (.ek)", "ex_ek", browse="open")
        self._row(f, 6, "Pin store (pins.json)", "ex_pins", browse="open")
        self._row(f, 7, "Sender name", "ex_sender")
        self._row(f, 14, "Secret stego key file", "stego_key", browse="open")
        ttk.Button(f, text="Extract file", command=self.run_extract).grid(row=8, column=1, sticky="w", pady=8)
        ttk.Label(f, text="Receiver, once: sign your public key (.ek above)").grid(
            row=9, column=0, columnspan=3, sticky="w", pady=(10, 2))
        self._row(f, 10, "Your identity name", "rx_name")
        self._row(f, 11, "Identity passphrase", "rx_pass", show="*")
        self._row(f, 12, "Repeat (new key only)", "rx_pass2", show="*")
        ttk.Button(f, text="Sign my public key", command=self.run_sign_ek).grid(row=13, column=1, sticky="w", pady=4)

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
        except R.FacadeError as exc:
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
            lv, mode = int(self.v["hy_level"].get()), self.mode()
            cap = F.capacity(self.v["hy_carrier"].get())
            mx = F.max_payload_bytes(self.v["hy_carrier"].get(), lv, mode, signed=True, stego_key=bytes(32))
            self.v["info"].set("Carrier capacity %d B; largest file for this setting: %d B" % (cap, mx))
        except R.FacadeError as exc:
            self.v["info"].set(str(exc))

    def mode(self):
        """'auto' follows the receiver key file, like the CLI."""
        m = self.v["hy_mode"].get()
        if m != "auto":
            return m
        try:
            return "hybrid-x25519" if ek_file_info(self.v["hy_ek"].get())[1] else "pqc"
        except Exception:
            return "pqc"

    def stego_key(self):
        """F-11: the secret file that this sender and receiver share."""
        if not self.v["stego_key"].get():
            raise R.FacadeError("Choose the secret stego key file (make one with: tool_cli_v2.py stego-keygen).")
        return F.load_stego_key(self.v["stego_key"].get())

    def may_write(self, path):
        """F-14c: ask before replacing a file; without a person to ask, refuse."""
        if not path or not Path(path).exists():
            return True
        if self.interactive and messagebox.askyesno("Replace file?", "%s exists. Replace it?" % path):
            return True
        self.fail("output file exists, nothing written: %s" % path)
        return False

    # ------------------------------------------------------------------ actions
    def run_sign_keygen(self):
        try:
            if self.v["sk_pass"].get() != self.v["sk_pass2"].get():
                raise R.FacadeError("The two passphrases differ.")
            info = F.sign_keygen_info(self.v["kg_out"].get(), self.v["sk_pass"].get(), self.v["sk_name"].get())
            self.v["hy_sign"].set(str(info["sk_path"]))
            self.v["pin_vk"].set(str(info["vk_path"]))
            self.say("Fingerprint (tell the receiver by voice or in person): %s" % info["fingerprint"])
            self.ok("signing key created")
        except (R.FacadeError, ValueError, OSError) as exc:
            self.fail(str(exc))
        finally:
            self.v["sk_pass"].set("")
            self.v["sk_pass2"].set("")

    def run_pin(self):
        try:
            F.pin_add(self.v["pin_store"].get(), self.v["pin_name"].get(), self.v["pin_vk"].get(), self.v["pin_fp"].get().strip())
            self.v["ex_pins"].set(self.v["pin_store"].get())
            self.v["ex_sender"].set(self.v["pin_name"].get())
            self.ok("sender pinned: %s" % self.v["pin_name"].get())
        except (R.FacadeError, ValueError, OSError) as exc:
            self.fail(str(exc))

    def run_sign_ek(self):
        """Receiver: make the identity key if there is none, then sign the .ek. The sender's fields stay as they are."""
        try:
            ek, name, pw = self.v["ex_ek"].get(), self.v["rx_name"].get(), self.v["rx_pass"].get()
            if not Path(ek).is_file():
                raise R.FacadeError("Choose your public key (.ek) first.")
            if not self.may_write(ek + ".sig"):
                return
            folder = Path(self.v["kg_out"].get())
            key = folder / (name + ".sigsk.enc")
            if not key.exists():
                if pw != self.v["rx_pass2"].get():
                    raise R.FacadeError("The two passphrases differ.")
                info = F.sign_keygen_info(str(folder), pw, name)
                key = Path(info["sk_path"])
                self.v["rk_vk"].set(str(info["vk_path"]))
                self.say("Your fingerprint (tell the sender by voice or in person): %s" % info["fingerprint"])
            out = F.sign_ek(ek, str(key), pw, overwrite=True)
            self.ok("receiver key signed: %s" % out)
        except (R.FacadeError, ValueError, OSError) as exc:
            self.fail(str(exc))
        finally:
            self.v["rx_pass"].set("")
            self.v["rx_pass2"].set("")

    def run_pin_receiver(self):
        try:
            F.pin_add(self.v["hy_rpins"].get(), self.v["hy_receiver"].get(), self.v["rk_vk"].get(),
                      self.v["rk_fp"].get().strip())
            self.ok("receiver pinned: %s" % self.v["hy_receiver"].get())
        except (R.FacadeError, ValueError, OSError) as exc:
            self.fail(str(exc))

    def run_keygen(self):
        try:
            if self.v["kg_pass"].get() != self.v["kg_pass2"].get():
                raise R.FacadeError("The two passphrases differ.")
            ek, dk = F.keygen(int(self.v["kg_level"].get()), self.v["kg_out"].get(), self.v["kg_pass"].get(),
                              backend=self.v["backend"].get(),
                              hybrid=self.kg_hybrid.get() and self.v["kg_level"].get() == "768")
            self.v["hy_ek"].set(str(ek))
            self.v["ex_dk"].set(str(dk))
            self.v["ex_ek"].set(str(ek))
            self.ok("keys written: %s and %s" % (Path(ek).name, Path(dk).name))
        except (R.FacadeError, ValueError) as exc:
            self.fail(str(exc))
        finally:
            self.v["kg_pass"].set("")
            self.v["kg_pass2"].set("")

    def run_hide(self):
        try:
            if not self.v["hy_sign"].get():
                raise R.FacadeError("Choose your signing key: every file must be signed.")
            if not (self.v["hy_rpins"].get() and self.v["hy_receiver"].get()):
                raise R.FacadeError("Verify the receiver: give the receiver pin store and name.")
            carrier = Path(self.v["hy_carrier"].get())
            out = self.v["hy_out"].get() or str(carrier.with_name(carrier.stem + "_stego.wav"))
            if not self.may_write(out):
                return
            r = F.hide(str(carrier), self.v["hy_file"].get(), self.v["hy_ek"].get(), int(self.v["hy_level"].get()),
                       self.mode(), qkd_key_file=self.v["hy_qkd"].get() or None, out=out,
                       backend=self.v["backend"].get(), sign_key=self.v["hy_sign"].get(),
                       sign_passphrase=self.v["hy_signpass"].get(), stego_key=self.stego_key(),
                       receiver_pins=self.v["hy_rpins"].get(), receiver=self.v["hy_receiver"].get())
            self.v["ex_stego"].set(str(r.stego))
            self.ok("signed stego file written: %s" % r.stego)
        except (R.FacadeError, ValueError, OSError) as exc:
            self.fail(str(exc))
        finally:
            self.v["hy_signpass"].set("")

    def run_extract(self):
        try:
            stego = Path(self.v["ex_stego"].get())
            out = self.v["ex_out"].get() or str(stego.with_name(stego.stem + "_extracted.bin"))
            if not self.may_write(out):
                return
            r = F.extract(str(stego), self.v["ex_dk"].get(), self.v["ex_pass"].get(),
                          qkd_key_file=self.v["ex_qkd"].get() or None, out=out, backend=self.v["backend"].get(),
                          ek=self.v["ex_ek"].get() or None, verify=True, pin_store=self.v["ex_pins"].get(),
                          sender=self.v["ex_sender"].get(), stego_key=self.stego_key())
            self.ok("signature valid, file recovered: %s" % r.out)
        except (R.FacadeError, ValueError, OSError) as exc:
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


class App(Core, tk.Tk):
    def __init__(self, interactive=True):
        tk.Tk.__init__(self)
        self.title("PQC (ML-KEM) hybrid audio steganography")
        self.geometry("760x780")
        self.setup(self, None, interactive)


class Embedded(Core, ttk.Frame):
    """The same tabs inside another window's notebook (used by gui_tabs.build_tabs)."""

    def __init__(self, parent, notebook=None, interactive=True):
        ttk.Frame.__init__(self, parent)
        self.setup(self if notebook is None else parent, notebook, interactive)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--screenshots" in argv:                       # python code\gui_real.py --screenshots [--out DIR]
        import gui_screenshots
        out = argv[argv.index("--out") + 1] if "--out" in argv else None
        return gui_screenshots.main(out)
    App().mainloop()


if __name__ == "__main__":
    sys.exit(main())
