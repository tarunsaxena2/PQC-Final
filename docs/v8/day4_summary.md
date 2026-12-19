# Day 4 audio-layer evidence (Yatharth)

Layer under test: <reference audio_v2_ref.py | ported real layer>   (edit this line!)
Clips: <real clips | SYNTHETIC>   (synthetic numbers must not go into the report)

| ID  | Result (fill from results\v2\*.csv) | File |
|-----|--------------------------------------|------|
| E5  | PSNR mean / SNR mean / BER / failures | e5_summary.csv |
| E7  | what survives, what fails            | e7_results.csv |
| E9  | stego flagged x/y, cover false positives x/y | e9_results.csv |
| E10 | run or skipped (see e10_status.md)    | docs\v8\e10_status.md |
| E11 | PASS/FAIL, constant positions, control OK | e11_results.json |

Known limits to state in 6.12b / limitations note:
- Unused slots hold random bits, so distortion and detectability do not fall with a lower payload.
- QIM lattice is detectable by chi-square unless dither or another countermeasure removes it.
- QIM is fragile to noise above ~sigma 3, resampling, scaling and MP3.
- ECC fixes bit errors and start trim < N samples only.
