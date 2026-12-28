import csv
from pathlib import Path

T = Path("results/v2_tool")
NOTE = {
    "capacity_B_meaning": "body limit under the 50% policy minus 1088 B header (24742 B for 20 s); NOT total capacity (51660 B)",
    "header_note": "1088 B stand-in header (pseudo-random), not the real key blob",
    "ecc_note": "ECC off (no --ecc)",
}
for p in sorted(T.glob("e5_*.csv")) + sorted(T.glob("e7_results.csv")):
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    if not rows or "header_note" in rows[0]:
        continue
    keys = list(rows[0].keys())
    extra = NOTE if p.name.startswith("e5_") else {k: v for k, v in NOTE.items() if k != "capacity_B_meaning"}
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys + list(extra))
        w.writeheader()
        for r in rows:
            r.update(extra)
            w.writerow(r)
    print("annotated", p.name)

(T / "README.md").write_text("""# results/v2_tool - TOOL audio layer (code/audio_layer/audio_v2.py)

Produced through tools/layer_tool.py. Read these before using any number:
- capacity_B in the E5 files is the BODY LIMIT under the 50% policy (24,742 B for a 20 s clip), NOT total capacity (51,660 B).
- E5 and E7 use a 1,088 B stand-in header (pseudo-random bytes), not the real key blob.
- ECC is OFF (no --ecc). E7 counts exact matches only; in the real tool the GCM tag turns damage into a clean failure.
- E9 uses only coefficients with |c|/step >= 5 (threshold chosen by the author).
- E11 header = known magic + random bytes. The header seed comes from the public receiver key, so an observer who knows ek can find the header.
- music2.wav was skipped (peak above the clipping guard): 5 of 6 clips.
- Cosmetic: some scripts print "wrote results/v2/..." but the files are in results/v2_tool.
Reference-layer results (audio_v2_ref.py, design study) are in results/v2.
""", encoding="utf-8")
print("wrote README.md")
