"""Hide and extract a text message with the audio layer.
  py -3.14 scripts/hide_demo.py hide --clip audio/carriers/speech1.wav --msg "hello" --key mypass
  py -3.14 scripts/hide_demo.py extract --stego audio/demo_out/stego.wav --key mypass
"""
import argparse
import hashlib
import sys
from pathlib import Path
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code" / "audio_layer"))
import audio_core as a # type: ignore

ap = argparse.ArgumentParser()
ap.add_argument("mode", choices=["hide", "extract"])
ap.add_argument("--clip", default=str(ROOT / "audio" / "carriers" / "speech1.wav"))
ap.add_argument("--stego", default=str(ROOT / "audio" / "demo_out" / "stego.wav"))
ap.add_argument("--msg", default="hello from the audio layer")
ap.add_argument("--key", default="demo-key")
ap.add_argument("--step", type=float, default=a.DELTA)
args = ap.parse_args()

k_perm = hashlib.sha256(args.key.encode()).digest()[:16]   # 16-byte key from the passphrase

if args.mode == "hide":
    fs, clip = wavfile.read(args.clip)
    body = args.msg.encode("utf-8")
    header = len(body).to_bytes(4, "big")                  # simple 4-byte length header
    Path(args.stego).parent.mkdir(parents=True, exist_ok=True)
    a.embed_all(clip, header, body, k_perm, args.step, out_path=args.stego)
    print(f"hidden {len(body)} bytes in {args.stego} (capacity {a.capacity(clip)} B)")
else:
    fs, s = wavfile.read(args.stego)
    n = int.from_bytes(a.extract_header(s, 4, args.step), "big")
    if n > a.capacity(s):
        sys.exit("No valid message found (wrong step or not a stego file).")
    body = a.extract_body(s, k_perm, args.step, 4, n)
    print("message:", body.decode("utf-8", errors="replace"))

