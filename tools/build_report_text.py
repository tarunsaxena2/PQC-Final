"""Day 5: build the 6.12b draft, Table 4.2, audio-chapter text and claims rows from the Day 4 result files."""
import csv
import json
import platform
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e_common import RESULTS, ROOT, LAYER, versions, N, BAND_LO, BPF, STEP
from audio_ecc import NSYM, SYNC_BITS, coded_len
from audio_v2_ref import HDR_LEN, capacity_bytes
from audio_policy import MAX_FRACTION, policy_max_bytes

OUT = ROOT / "docs" / "v8" / "report"
OUT.mkdir(parents=True, exist_ok=True)


def read_csv(name):
    p = RESULTS / name
    if not p.exists() or p.stat().st_size == 0:
        return []
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def fnum(x, default=None):
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


e5s, e5t, e7, e9 = (read_csv(n) for n in ("e5_summary.csv", "e5_results.csv", "e7_results.csv", "e9_results.csv"))
e11p = RESULTS / "e11_results.json"
e10p = ROOT / "docs" / "v8" / "e10_status.md"
if not (e5s and e5t and e7 and e9 and e11p.exists()):
    sys.exit("Day 4 result files are missing or empty. See archive/run_all_v8_day4.ps1 for how they were made.")
e11 = json.loads(e11p.read_text(encoding="utf-8"))
e10 = e10p.read_text(encoding="utf-8").strip() if e10p.exists() else "E10 status note missing (run Day 4 Step 7)."

source = e5s[0]["source"]
layer = e5t[0]["layer"]
flags = []
if "SYNTHETIC" in source:
    flags.append("clips are SYNTHETIC")
if "reference" in layer.lower() or "not the ported" in layer.lower():
    flags.append("numbers come from the reference layer, not the ported real layer")
BANNER = ("> **DRAFT - DO NOT SUBMIT: " + "; ".join(flags) + ". Rerun Day 4 on the real layer and rebuild.**\n\n") if flags else ""

# ---------- numbers ----------
CAP20 = capacity_bytes(44100 * 20)
LIM20 = policy_max_bytes(44100 * 20)
ps = [fnum(r["psnr_mean"]) for r in e5s]
sn = [fnum(r["snr_mean"]) for r in e5s]
ber_max = max(fnum(r["ber_mean"], 1.0) for r in e5s)
fails = sum(int(r["failures"]) for r in e5s)
trials = e5s[0]["trials"]
n_clips = len(e5s)

stego9 = [r for r in e9 if r["kind"] == "stego"]
cover9 = [r for r in e9 if r["kind"] == "cover"]
flag_s = sum(r["detected"] == "True" for r in stego9)
flag_c = sum(r["detected"] == "True" for r in cover9)
lat_cover = statistics.mean(fnum(r["lattice_dist"]) for r in cover9)
lat_stego = statistics.mean(fnum(r["lattice_dist"]) for r in stego9)

ok_attacks = [f'{r["attack"]} ({r["parameter"]})' for r in e7 if fnum(r["success_rate"]) == 1.0]
bad_attacks = [f'{r["attack"]} ({r["parameter"]})' for r in e7 if fnum(r["success_rate"]) == 0.0]
mid_attacks = [f'{r["attack"]} ({r["parameter"]}): {r["successes"]}/{r["attempts"]}'
               for r in e7 if fnum(r["success_rate"]) not in (None, 0.0, 1.0)]
skipped = [f'{r["attack"]}' for r in e7 if r["attempts"] in ("0", 0)]

# ---------- E9 sentence (wording follows the data) ----------
if flag_c == len(cover9) and flag_s == len(stego9):
    e9_text = (f"The chi-square lattice test flagged all {flag_s} of {len(stego9)} stego files and all {flag_c} of {len(cover9)} cover files. "
               f"It therefore does not separate cover from stego on these clips. This report makes no claim of undetectability, "
               f"and it makes no claim of detectability from this test either. Stronger detectors were not evaluated.")
elif flag_s == len(stego9) and flag_c == 0:
    e9_text = (f"The chi-square test on the quantisation-lattice histogram flagged {flag_s} of {len(stego9)} stego files "
               f"(10, 30 and 63% of capacity) and {flag_c} of {len(cover9)} cover files. Plain QIM is therefore "
               f"**detectable by this simple test**, and this report does not claim undetectability. Mean distance to the "
               f"lattice was {lat_cover:.3f} for covers and {lat_stego:.3f} for stego files.")
elif flag_s == 0:
    e9_text = (f"The chi-square test flagged {flag_s} of {len(stego9)} stego files and {flag_c} of {len(cover9)} cover files. "
               f"This means this one test did not separate them. It does not show that the scheme is secure against "
               f"stronger detectors.")
else:
    e9_text = (f"The chi-square test flagged {flag_s} of {len(stego9)} stego files and {flag_c} of {len(cover9)} cover files, "
               f"so detection is partial. Mean distance to the lattice was {lat_cover:.3f} (cover) and {lat_stego:.3f} (stego). "
               f"Cover false positives ({flag_c}) limit how far this test can be trusted.")

pc = e11["positive_control"]
if e11["E11_PASS"]:
    e11_text = (f"A keyless scan of {e11['files']} stego files found no fixed magic ({len(e11['patterns_searched'])} patterns, all 8 "
                f"bit alignments) and no byte position that was identical in all files over the first {e11['scanned_bytes']} "
                f"bytes. The same scanner flagged {pc['files_flagged']} of {e11['files']} control streams that did contain a fixed "
                f"magic, so the scan is able to detect one.")
else:
    e11_text = ("**E11 FAILED. A fixed pattern was found in the keyless scan (files with hits: "
                f"{e11['files_with_magic_hit']}, constant byte positions: {e11['constant_byte_positions_in_first_bytes']}). "
                "Do not write that the header is hidden until this is fixed.**")

# ---------- 6.12b ----------
txt = f"""# 6.12b Steganographic detectability (v2 draft, Yatharth)

{BANNER}Layer under test: {layer}. Clips: {source}.

## Scope
This section covers what an observer who has only the stego WAV file can learn. In the v7 submission the container
began with a plaintext magic value at fixed positions, so any observer who knew the format could confirm that a
file carries hidden data. v2 removes that.

## What changed in v2
- **No plaintext magic (V8-1).** The 8-byte audio header (version, mode, flags, payload length) is XOR-masked with a
  key-derived stream and embedded at slot positions taken from a permutation seeded by K_hdr, so it has no fixed
  position and no fixed bits.
- **Key-derived sync marker (V8-6).** A {SYNC_BITS}-bit marker derived from K_hdr lets the extractor re-align. Because it is
  derived from the key, it is not another fixed pattern.
- **Unused slots are filled with random bits**, so the occupied and unoccupied parts of the data region look alike.
- **KEM ciphertext travels outside the audio** (separate file, as in the v2 facade design). The audio then carries no
  recognisable key-exchange blob. The existence of that separate file is itself observable and is a limitation.

## Results
**E11 (fixed-pattern scan).** {e11_text}

**E9 (statistical steganalysis).** {e9_text}

**E10 (CNN steganalysis).** {e10}

**E5 (imperceptibility).** Over {n_clips} clips and {trials} trials per clip, mean PSNR was between {min(ps):.1f} and {max(ps):.1f} dB
and mean SNR between {min(sn):.1f} and {max(sn):.1f} dB. Maximum mean BER was {ber_max:.2e} with {fails} failed extractions.
These figures describe signal distortion, not resistance to statistical detection.

## Remaining limitations (state these in the report)
- A scan that finds no fixed pattern does not prove that no detector exists. E9 shows what one simple detector does.
- Unused slots hold random bits, so distortion and detectability do not fall when the payload is smaller. The low-payload
  limit (V8-4) gives headroom against bit errors and clipping. It is not a stealth measure.
- Reusing a cover lets an observer compare two files and locate the data. The tool keeps a hash registry of used covers
  on one machine. It cannot see covers used elsewhere or re-encoded copies (docs/v8/private_cover_rules.md).
- Sender authentication is handled in the key layer (6.12a), not in the audio layer.
- Results come from the stated Windows machine only.
"""
(OUT / "6_12b_draft.md").write_text(txt, encoding="utf-8")

# ---------- Table 4.2 ----------
try:
    import psutil
    ram = f"{psutil.virtual_memory().total / 2**30:.1f} GiB"
except Exception:
    ram = "psutil not installed"
v = versions()
e5_trials_total = len(e5t)
e7_attempts = sum(int(r["attempts"]) for r in e7)
t42 = [
    ("Machine", f"{platform.platform()} | {platform.processor() or 'CPU not reported'} | RAM {ram}"),
    ("Python", v["python"]),
    ("numpy / scipy", f'{v["numpy"]} / {v["scipy"]}'),
    ("reedsolo", v["reedsolo"]),
    ("cryptography", v["cryptography"]),
    ("liboqs-python", v["liboqs-python"]),
    ("Audio layer", layer),
    ("Clips", f"{n_clips} ({source}): " + ", ".join(r["clip"] for r in e5s)),
    ("QIM step", f"{STEP:g}"),
    ("Frame size N", f"{N} samples"),
    ("Band (DCT bins)", f"{BAND_LO} to {BAND_LO + BPF - 1} ({BPF} bits per frame)"),
    ("Dither", "none in the reference layer - FILL FROM THE REAL LAYER"),
    ("Reed-Solomon", f"nsym={NSYM} (corrects {NSYM // 2} bad bytes per 255-byte block)"),
    ("Sync marker / header", f"{SYNC_BITS} bits / {HDR_LEN} bytes (masked, keyed positions)"),
    ("Payload limit (V8-4)", f"{int(MAX_FRACTION * 100)}% of capacity"),
    ("E5 trials", f"{trials} per clip, {e5_trials_total} total"),
    ("E7 attempts", f"{e7_attempts} across {len(e7)} attack settings"),
    ("E9 files", f"{len(e9)} (cover + stego at 10 / 30 / 63%)"),
    ("E11 files", f"{e11['files']}"),
]
(OUT / "table_4_2.md").write_text(BANNER + "# Table 4.2 (v2)\n\n" + md_table(["Item", "Value"], t42) + "\n", encoding="utf-8")
with open(OUT / "table_4_2.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["item", "value"])
    w.writerows(t42)

# ---------- audio chapters ----------
e7_table = md_table(["Attack", "Parameter", "Recovered", "Errors"],
                    [(r["attack"], r["parameter"], f'{r["successes"]}/{r["attempts"]}' if r["attempts"] not in ("0", 0) else "skipped",
                      r["errors"]) for r in e7])
ecc_rows = [(p, coded_len(p), coded_len(p) - p, f"{100 * (coded_len(p) - p) / p:.1f}%") for p in (1024, 4096, 16384)]
chap = f"""# Audio chapters: text to update for v2 (4.5 to 4.7, 5.4, 5.5, 6.9) - Yatharth

{BANNER}Replace the v7 statements listed in "Remove" and add the "New text". Numbers come from results\\v2 and docs\\v8.

## Remove or rewrite
- Any sentence saying the header has a magic value or sits at fixed positions.
- The capacity figure 51,652 B for a 20 s clip. Reference-layer figure now: {CAP20} B. **Recompute it from your real layer.**
- Any sentence saying small bit damage or a trimmed start scrambles the permutation (V8-6 handles these).

## New text: V8-1 keyed, masked header
The receiver first obtains the shared secret (KEM ciphertext is sent separately), derives K_hdr, K_perm and K_mask with
separate HKDF labels, and reads the 8-byte header from the first {HDR_LEN * 8} slots of a permutation seeded by K_hdr. The header
is XOR-masked with a key-derived stream, so it contains no fixed bits. The body uses a second permutation, seeded by K_perm,
over the remaining slots. Header layout: version (1 B), mode (1 B), flags (1 B), reserved (1 B), payload length (4 B).

## New text: V8-6 sync marker and Reed-Solomon
Frame 0 is a guard frame. Frame 1 carries a {SYNC_BITS}-bit marker derived from K_hdr. The extractor tries every sample offset from
0 to N ({N}) and takes the best Hamming match (at most 8 wrong bits). The body is Reed-Solomon coded with nsym={NSYM}, correcting up
to {NSYM // 2} wrong bytes per 255-byte block. ECC sits outside the container. Capacity cost:

{md_table(["Container B", "Coded B", "Extra B", "Overhead"], ecc_rows)}

Limits: substituted bit errors and start trims below N samples are recovered. End trims and inserted samples fail cleanly
(SyncError or EccError).

## New text: V8-4 low-payload policy and input validation
Payloads above {int(MAX_FRACTION * 100)}% of capacity are rejected before embedding (20 s clip: capacity {CAP20} B, limit {LIM20} B). Only mono,
16-bit integer PCM at 44.1 kHz is accepted. Float, stereo, 8/24-bit, other sample rates, damaged files and clips above the clipping guard are
rejected with a clear error, and the output file is written atomically so a failure leaves no partial file. Covers are single-use
(hash registry, docs/v8/private_cover_rules.md).

## 6.9 Robustness (E7), v2 rerun
{e7_table}

Recovered unchanged: {', '.join(ok_attacks) or 'none'}.
Not recovered: {', '.join(bad_attacks) or 'none'}.
Partial: {', '.join(mid_attacks) or 'none'}.
Skipped: {', '.join(skipped) or 'none'}.
Report the failures plainly. QIM is fragile to heavy processing.
"""
(OUT / "audio_chapters_v2.md").write_text(chap, encoding="utf-8")

# ---------- claims register rows ----------
rows = [
    ("E5-PSNR", "6.6 / 6.12b / Table 4.2", f"Mean PSNR {min(ps):.1f} to {max(ps):.1f} dB over {n_clips} clips", "e5_summary.csv, column psnr_mean"),
    ("E5-BER", "6.6", f"Max mean BER {ber_max:.2e}, {fails} failed extractions", "e5_summary.csv, columns ber_mean, failures"),
    ("E7-OK", "6.9", "Recovered: " + (", ".join(ok_attacks) or "none"), "e7_results.csv, success_rate = 1"),
    ("E7-FAIL", "6.9", "Not recovered: " + (", ".join(bad_attacks) or "none"), "e7_results.csv, success_rate = 0"),
    ("E9-STEGO", "6.12b", f"Stego flagged {flag_s}/{len(stego9)}", "e9_results.csv, kind = stego, column detected"),
    ("E9-COVER", "6.12b", f"Cover falsely flagged {flag_c}/{len(cover9)}", "e9_results.csv, kind = cover, column detected"),
    ("E11", "6.12b", "PASS" if e11["E11_PASS"] else "FAIL", "e11_results.json, E11_PASS"),
    ("CAP20", "4.7 / 6.12d", f"Reference capacity {CAP20} B for 20 s", "docs/v8/ecc_capacity_cost.txt"),
    ("POLICY", "6.12b", f"Payload limit {int(MAX_FRACTION * 100)}% = {LIM20} B for 20 s", "docs/v8/policy_table.txt"),
    ("ECC-OVH", "4.7", f"RS nsym={NSYM}: " + "; ".join(f"{r[0]} B +{r[2]} B" for r in ecc_rows), "audio_ecc.coded_len"),
]
with open(OUT / "claims_rows_yatharth.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["ID", "section", "claim", "workbook cell / source", "owner", "status", "old-run flag"])
    for r in rows:
        w.writerow([*r, "Yatharth", "open", "NO (v2 rerun)" if not flags else "YES - reference/synthetic"])

print("layer :", layer)
print("clips :", source)
print("flags :", flags or "none")
print(f"E5 PSNR {min(ps):.1f}-{max(ps):.1f} dB | BER max {ber_max:.2e} | failures {fails}")
print(f"E9 stego flagged {flag_s}/{len(stego9)} | cover false {flag_c}/{len(cover9)}")
print("E11 :", "PASS" if e11["E11_PASS"] else "FAIL")
print("E7 recovered:", ok_attacks)
print("E7 failed   :", bad_attacks)
print("wrote files in docs\\v8\\report\\")
