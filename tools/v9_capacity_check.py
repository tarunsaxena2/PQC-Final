import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "code"))
from audio_layer import audio_core as A
from audio_layer import audio_v3 as V

print(f"{'clip':>5} {'capacity B':>11} {'10% limit B':>12} {'header+body coded':>18}  file room (header 1088 + overhead assumed 4500 B)")
for sec in (20, 60):
    cap = (sec * 44100 // A.FRAME) * A.BAND // 8
    lim = int(cap * V.MAX_EMBED_FRACTION)
    room_coded = lim - V.coded_len(1088)
    raw = room_coded * 223 // 255
    print(f"{sec:>3} s {cap:>11} {lim:>12} {room_coded:>18}  body raw max about {raw} B")
print("The tool's body = signature + container + GCM + replay fields. Compare 'body raw max' with that real size.")
