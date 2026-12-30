r"""Take the GUI screenshots by itself: no keyboard, no mouse.

    python code\gui_real.py --screenshots                 # writes report\figures\gui_*.png
    python code\gui_real.py --screenshots --out C:\shots
The window opens, each tab is filled with a real example, the action runs, the tab is captured, and finally a 2x2
figure of all four tabs is built. Do not touch the mouse and keep other windows away for about a minute. Output:
gui_keygen.png, gui_hide.png, gui_extract.png, gui_benchmark.png and gui_four_tabs.png (the figure for Section 5.7).
The benchmark tab runs the real quick benchmark (a dry run, never report data), which takes up to a minute.
"""
import ctypes
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from scipy.io import wavfile  # noqa: E402

PASSPHRASE = "demo-passphrase-2026"


def make_dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)        # physical pixels, so the capture box is exact (Windows)
    except Exception:
        pass


def settle(app, seconds=0.8):
    end = time.time() + seconds
    while time.time() < end:
        app.update()
        time.sleep(0.03)


def grab(app, path):
    from PIL import ImageGrab
    app.lift()
    app.attributes("-topmost", True)
    try:
        app.focus_force()
    except Exception:
        pass
    settle(app, 0.6)
    x, y, w, h = app.winfo_rootx(), app.winfo_rooty(), app.winfo_width(), app.winfo_height()
    img = ImageGrab.grab(bbox=(x, y, x + w, y + h), all_screens=True)
    img.save(path)
    return img


def capture_all(out_dir, with_benchmark=True, backend="auto"):
    import gui_real as G
    from PIL import Image, ImageDraw
    make_dpi_aware()
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="pqc_gui_shots_"))
    carrier = work / "carrier.wav"                       # v3 needs more than 40 s; the project clips are 20 s
    t = np.arange(60 * 44100) / 44100.0
    wavfile.write(str(carrier), 44100, (6000 * np.sin(2 * np.pi * 220 * t) + 2500 * np.sin(2 * np.pi * 523 * t)
                                       + np.random.default_rng(1).normal(0, 300, t.size)).astype(np.int16))
    (work / "secret.txt").write_text("Top secret demo message: hybrid ML-KEM audio steganography.\n" * 20, encoding="utf-8")
    app = G.App(interactive=False)
    app.geometry("820x700+60+40")
    app.v["backend"].set(backend)
    app.refresh_banner()
    shots = {}
    try:
        app.select_tab("Keygen")
        app.v["kg_out"].set(str(work / "keys"))
        app.v["kg_pass"].set(PASSPHRASE)
        app.v["kg_pass2"].set(PASSPHRASE)
        settle(app, 0.5)
        app.run_keygen()
        app.v["kg_pass"].set(PASSPHRASE)             # the GUI clears these after an action; refill so the masked dots show
        app.v["kg_pass2"].set(PASSPHRASE)
        shots["keygen"] = grab(app, out / "gui_keygen.png")
        app.v["kg_pass"].set("")
        app.v["kg_pass2"].set("")

        app.v["sk_pass"].set(PASSPHRASE)             # v9: sign every file, pin the sender
        app.v["sk_pass2"].set(PASSPHRASE)
        app.run_sign_keygen()
        app.v["pin_store"].set(str(work / "keys" / "pins.json"))
        app.v["pin_fp"].set(app.log.get("1.0", "end").split("in person): ")[1].split()[0])
        app.run_pin()

        rid = G.F.sign_keygen_info(str(work / "keys"), PASSPHRASE, "receiver_id")     # v9 F-04
        G.F.pin_add(str(work / "keys" / "receiver_pins.json"), "receiver", rid["vk_path"], rid["fingerprint"])
        G.F.sign_ek(app.v["hy_ek"].get(), rid["sk_path"], PASSPHRASE)
        app.v["hy_rpins"].set(str(work / "keys" / "receiver_pins.json"))
        app.v["hy_receiver"].set("receiver")

        app.select_tab("Hide")
        app.v["hy_signpass"].set(PASSPHRASE)
        from key_layer.stego_key import write_stego_key
        app.v["stego_key"].set(str(write_stego_key(work / "keys" / "pair.key")))
        app.v["hy_carrier"].set(str(carrier))
        app.v["hy_file"].set(str(work / "secret.txt"))
        app.v["hy_out"].set(str(work / "stego.wav"))
        app.show_capacity()
        app.run_hide()
        shots["hide"] = grab(app, out / "gui_hide.png")

        app.select_tab("Extract")
        app.v["ex_pass"].set(PASSPHRASE)
        app.v["ex_out"].set(str(work / "recovered.txt"))
        app.run_extract()
        app.v["ex_pass"].set(PASSPHRASE)
        shots["extract"] = grab(app, out / "gui_extract.png")
        app.v["ex_pass"].set("")

        app.select_tab("Benchmark")
        if with_benchmark:
            app.run_benchmark()
            t0 = time.time()
            while app._bench_running and time.time() - t0 < 240:
                app.update()
                time.sleep(0.05)
        shots["benchmark"] = grab(app, out / "gui_benchmark.png")
    finally:
        app.destroy()
    w = max(i.width for i in shots.values())
    h = max(i.height for i in shots.values())
    canvas = Image.new("RGB", (2 * w + 30, 2 * h + 30 + 2 * 24), "white")
    draw = ImageDraw.Draw(canvas)
    for k, (name, img) in enumerate((("Keygen tab", shots["keygen"]), ("Hide tab", shots["hide"]),
                                     ("Extract tab", shots["extract"]), ("Benchmark tab", shots["benchmark"]))):
        cx, cy = 10 + (k % 2) * (w + 10), 10 + (k // 2) * (h + 34)
        draw.text((cx, cy), name, fill="black")
        canvas.paste(img, (cx, cy + 18))
    canvas.save(out / "gui_four_tabs.png")
    return [out / n for n in ("gui_keygen.png", "gui_hide.png", "gui_extract.png", "gui_benchmark.png", "gui_four_tabs.png")]


def main(out_dir=None):
    out = out_dir or str(ROOT / "report" / "figures")
    print("Taking the GUI screenshots. Do not touch the mouse or keyboard for about a minute...")
    for p in capture_all(out):
        print("wrote", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
