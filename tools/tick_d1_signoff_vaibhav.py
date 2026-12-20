"""Tick Vaibhav's box in docs/week5/d1_signoff.md and add the note row. Run ONLY after you have read docs/week5/facade_v2_spec.md.

    python tools\\tick_d1_signoff_vaibhav.py
It changes only the line "sign-off Vaibhav" and appends one table row; it is safe to run twice. Then commit and push on dev-vaibhav.
"""
import datetime
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
f = ROOT / "docs" / "week5" / "d1_signoff.md"
spec = ROOT / "docs" / "week5" / "facade_v2_spec.md"
text = f.read_text(encoding="utf-8").replace("\r\n", "\n")
sha = hashlib.sha256(spec.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:12]
line_old = "- [ ] sign-off Vaibhav"
if line_old in text:
    text = text.replace(line_old, "- [x] sign-off Vaibhav")
row = (f"| {datetime.date.today().isoformat()} | Vaibhav | key layer: sender_session_keys, receiver_candidate_keys, Signer, PinnedVerifier, "
       f"PinStore, .sigvk/.sigsk.enc format agreed; spec sha256 {sha} |")
if "| Vaibhav | key layer:" not in text:
    text = text.rstrip("\n") + "\n" + row + "\n" if "|---|---|---|" not in text.split("Exit codes")[0][-400:] else text.replace("| | | |", row + "\n| | | |", 1)
f.write_text(text, encoding="utf-8")
print("Ticked sign-off Vaibhav; spec sha256", sha)
