import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from audio_ecc import coded_len, SYNC_BITS, NSYM
CAP = 51652
print(f"NSYM={NSYM}, sync marker = {SYNC_BITS//8} B")
for p in (1024, 4096, 16384, 32768):
    c = coded_len(p)
    print(f"payload {p:>6} B -> coded {c:>6} B  (+{c-p} B, {100*(c-p)/p:.1f}% overhead, {100*c/CAP:.1f}% of 20 s capacity)")

