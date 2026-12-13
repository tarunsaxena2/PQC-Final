# Audio layer results (Yatharth) - Week 3 Day 5
Versions: versions.txt | Final step 6.0 | N 1024 | band 32 to 512 | dither on | Python 3.14.10
| Experiment | Files | Headline |
|---|---|---|
| E6 | e6_step_sweep.csv, e6_step_summary.csv, e6_step_sweep.png, e6_justification.md | Smallest clean BER = 0 step is 5 (dither on); 6.0 kept as working value; no step gave BER 0 under 2 LSB noise |
| E5 | e5_raw.csv, e5_summary.csv, e5_note.md | 180 trials, BER 0; PSNR 86.73 to 87.13 dB; SNR 56.77 to 72.37 dB |
| E7 | e7_raw.csv, e7_summary.csv | Fails under MP3 (BER 0.10 to 0.32), 22.05 kHz resampling (0.116), trimming (up to 0.5); survives 48 kHz resampling on 5 of 6 clips and a 100-sample end trim |
| E9 | e9_results.csv, e9_offset_hist.png | Lattice-offset statistic separates stego from cover; PQCS magic readable on 18 of 18 stego rows, 0 of 6 cover |
| Eq. checks | eq_check_mse.csv, eq_check_perr.csv, eq420_recompute.csv | MSE model ratio 1.009 to 1.096; eq420_recompute sigma = 0.0 is a measurement artifact, not used |
| Capacity | ../../week2/yatharth/capacity_table.csv | 51,660 B per 20 s clip; ML-KEM-768 header 1,099 B = 2.13 % |
Not run / not measured: learned steganalysis (E10), listening test, band and frame sweep result.
