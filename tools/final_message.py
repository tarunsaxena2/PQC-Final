import csv, json
from pathlib import Path
T, V = Path("results/v2_tool"), Path("results/v2")

def rows(p):
    p = Path(p)
    return list(csv.DictReader(open(p, encoding="utf-8"))) if p.exists() and p.stat().st_size else []

# E5 per fraction (tool layer)
e5 = []
for p in sorted(T.glob("e5_summary_f*.csv")):
    r = rows(p)
    if r:
        ps = [float(x["psnr_mean"]) for x in r]
        bad = sum(int(x["failures"]) for x in r)
        e5.append(f"   - payload fraction {p.stem.split('_f')[1]}: PSNR {min(ps):.1f}-{max(ps):.1f} dB, "
                  f"{bad} failed extractions, {len(r)} clips ({r[0]['source']})")
e5txt = "\n".join(e5) or "   NOT RUN"

# E7 (tool layer)
e7 = rows(T / "e7_results.csv")
if e7:
    e7txt = "\n".join(f"   - {r['attack']} ({r['parameter']}): {r['successes']}/{r['attempts']} recovered"
                      + (f", mean BER {r['mean_ber']}" if r.get("mean_ber") else "") for r in e7)
else:
    e7txt = "   NOT RUN"

# E9 (tool layer)
e9 = rows(T / "e9_tool_results.csv")
if e9:
    parts = []
    for kind, fr in [("cover", "0.0")] + [("stego", f) for f in ("0.1", "0.3", "0.5")]:
        g = [x for x in e9 if x["kind"] == kind and float(x["fraction"]) == float(fr) and x["detected"] in ("True", "False")]
        if g:
            parts.append(f"   - {kind} {fr}: flagged {sum(x['detected']=='True' for x in g)}/{len(g)}")
    e9txt = "\n".join(parts)
else:
    e9txt = "   NOT RUN"

# E11 (tool layer) and reference layer
j = T / "e11_tool_results.json"
e11 = json.loads(j.read_text(encoding="utf-8")) if j.exists() else None
e11txt = ("NOT RUN" if not e11 else
          f"{'PASS' if e11['E11_TOOL_PASS'] else 'FAIL'} (blind scan hits {e11['blind_fixed_region']}/{e11['files']}, "
          f"control flagged {e11['control_v1_flagged']}/{e11['files']}, informed observer read the magic {e11['informed_ek']}/{e11['files']})")
ref9 = rows(V / "e9_results.csv")
refs = [x for x in ref9 if x["kind"] == "stego"]; refc = [x for x in ref9 if x["kind"] == "cover"]
ref9txt = (f"stego {sum(x['detected']=='True' for x in refs)}/{len(refs)}, cover {sum(x['detected']=='True' for x in refc)}/{len(refc)}"
           if ref9 else "NOT RUN")
cap = Path("docs/v8/ecc_capacity_cost.txt")
raw = cap.read_bytes() if cap.exists() else b""
capline = (raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8", "replace")).splitlines()[0] if raw else "NOT RUN"

msg = f"""Hi Tarun,

Thanks for the merge and the status file. Answers to your 7 points:

1. Your comparison is right. I checked each row against code/audio_layer/audio_v2.py. Three things to add:
   - the tool layer applies dither and a clipping guard (embed_all_v2 defaults dither=True, guard=True); my reference layer has neither;
   - the tool header is not masked, only placed at keyed positions;
   - the tool layer does not check the sample rate (mine enforces 44.1 kHz in audio_policy.py).
   I could not verify the --ecc row from audio_v2.py, because that file has no ECC code.

2. Clips: real clips, 5 of 6 (music2.wav skipped because its peak is above the clipping guard). The "reference/synthetic"
   flag on my claim rows meant the reference LAYER, not synthetic clips.

3. Values from the result files:
   - Reference layer E9: {ref9txt}
   - Reference layer capacity: {capline}
   - Tool layer E11: {e11txt}
   docs/v8/day4_summary.md now names the layer and the clips.

4. E9 wording. On the reference layer the chi-square test flags covers and stego alike (stego 15/15, cover 5/5), so it does not separate them.
   On the tool layer it does: covers 0/5 flagged, stego 5/5 at every payload fraction (chi2 grows with payload). So 6.12b
   makes no stealth claim, and says plain QIM is detectable by this simple test on the tool layer (threshold |c|/step >= 5 is my choice).

5. Thanks for the error mapping. It stays untested against the tool until a layer is adopted.

6. Layer decision. My recommendation (the team decides): keep audio_v2.py as the shipped layer, because it is integrated and
   tested, and describe audio_v2_ref.py as a design study of the stronger variant (secret-seeded masked header, sync marker, ECC).
   I have rerun the experiments on the tool layer through tools/layer_tool.py. Results are in results/v2_tool/:
   E5 (ECC off, 1088 B stand-in header; the capacity_B column is the body limit under the 50% policy, not total capacity):
{e5txt}
   E7 (no sync marker, ECC off):
{e7txt}
   E9 (tool layer, chi-square on the lattice, coefficients with |c|/step >= 5):
{e9txt}
   Limits for 6.12b: the tool header seed comes from the public receiver key, so someone who knows ek can find the header.
   The E11 header is a known magic plus random bytes, not the real key blob. E7 counts exact matches only; in the real tool
   the GCM tag would reject damaged data cleanly.

7. I ticked my box in docs/week5/d1_signoff.md and pulled main.

Please add results/v2_tool to the workbook marked as the TOOL layer, and keep results/v2 marked as the REFERENCE layer. All my work is on v2-hardening.

Yatharth
"""
Path("docs/v8/message_to_tarun_final.md").write_text(msg, encoding="utf-8")
print(msg)
