Hi Tarun,

Thanks for the merge and the status file. Answers to your 7 points:

1. Your comparison is right. I checked each row against code/audio_layer/audio_v2.py. Three things to add:
   - the tool layer applies dither and a clipping guard (embed_all_v2 defaults dither=True, guard=True); my reference layer has neither;
   - the tool header is not masked, only placed at keyed positions;
   - the tool layer does not check the sample rate (mine enforces 44.1 kHz in audio_policy.py).
   I could not verify the --ecc row from audio_v2.py, because that file has no ECC code.

2. Clips: real clips, 5 of 6 (music2.wav skipped because its peak is above the clipping guard). The "reference/synthetic"
   flag on my claim rows meant the reference LAYER, not synthetic clips.

3. Values from the result files:
   - Reference layer E9: stego 15/15, cover 5/5
   - Reference layer capacity: NSYM=16, sync marker = 8 B
   - Tool layer E11: PASS (blind scan hits 0/20, control flagged 20/20, informed observer read the magic 20/20)
   docs/v8/day4_summary.md now names the layer and the clips.

4. E9 wording. On the reference layer the chi-square test flags covers and stego alike (stego 15/15, cover 5/5), so it does not separate them.
   On the tool layer it does: covers 0/5 flagged, stego 5/5 at every payload fraction (chi2 grows with payload). So 6.12b
   makes no stealth claim, and says plain QIM is detectable by this simple test on the tool layer (threshold |c|/step >= 5 is my choice).

5. Thanks for the error mapping. It stays untested against the tool until a layer is adopted.

6. Layer decision. My recommendation (the team decides): keep audio_v2.py as the shipped layer, because it is integrated and
   tested, and describe audio_v2_ref.py as a design study of the stronger variant (secret-seeded masked header, sync marker, ECC).
   I have rerun the experiments on the tool layer through tools/layer_tool.py. Results are in results/v2_tool/:
   E5 (ECC off, 1088 B stand-in header; the capacity_B column is the body limit under the 50% policy, not total capacity):
   - payload fraction 0.1: PSNR 92.6-92.9 dB, 0 failed extractions, 5 clips (real clips)
   - payload fraction 0.3: PSNR 89.5-89.9 dB, 0 failed extractions, 5 clips (real clips)
   - payload fraction 0.6: PSNR 87.1-87.5 dB, 0 failed extractions, 5 clips (real clips)
   - payload fraction 0.9: PSNR 85.6-86.0 dB, 0 failed extractions, 5 clips (real clips)
   E7 (no sync marker, ECC off):
   - none (control) (-): 10/10 recovered, mean BER 0.0
   - gaussian noise (sigma=1): 0/10 recovered, mean BER 0.006344
   - gaussian noise (sigma=3): 0/10 recovered, mean BER 0.322981
   - gaussian noise (sigma=10): 0/10 recovered, mean BER 0.501094
   - start trim (1 sample): 0/10 recovered, mean BER 0.441025
   - start trim (100 samples): 0/10 recovered, mean BER 0.454506
   - start trim (511 samples): 0/10 recovered, mean BER 0.501462
   - start trim (1000 samples): 0/10 recovered, mean BER 0.5004
   - end trim (512 samples): 0/10 recovered, mean BER 0.485006
   - end trim (1 s): 0/10 recovered, mean BER 0.49785
   - resample (44.1k-22.05k-44.1k): 0/10 recovered, mean BER 0.057144
   - resample (44.1k-48k-44.1k): 0/10 recovered, mean BER 0.03485
   - amplitude scale (x0.9): 0/10 recovered, mean BER 0.262638
   - MP3 128 kbps (ffmpeg): 0/10 recovered, mean BER 0.299275
   E9 (tool layer, chi-square on the lattice, coefficients with |c|/step >= 5):
   - cover 0.0: flagged 0/5
   - stego 0.1: flagged 5/5
   - stego 0.3: flagged 5/5
   - stego 0.5: flagged 5/5
   Limits for 6.12b: the tool header seed comes from the public receiver key, so someone who knows ek can find the header.
   The E11 header is a known magic plus random bytes, not the real key blob. E7 counts exact matches only; in the real tool
   the GCM tag would reject damaged data cleanly.

7. I ticked my box in docs/week5/d1_signoff.md and pulled main.

Please add results/v2_tool to the workbook marked as the TOOL layer, and keep results/v2 marked as the REFERENCE layer. All my work is on v2-hardening.

Yatharth
