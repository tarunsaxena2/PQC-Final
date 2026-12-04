# 6.6 Imperceptibility (Yatharth) - DRAFT
Data: e5_summary.csv, e5_raw.csv, e6_step_summary.csv, eq420_recompute.csv, eq_check_mse.csv. Step ____, N 1024 (or final), band ____ to ____, dither ____.
- Setup: 3 speech + 3 music clips, 20 s, 44.1 kHz mono 16-bit; per trial a random 1,099 B header + 16 KiB body, random K_perm and dither seed.
- Result: SNR mean ____ to ____ dB; PSNR mean ____ to ____ dB; sd across trials ____. BER: ____ errors in ____ trials.
- Speech vs music: ____
- Distortion model: measured MSE ____ vs predicted D^2/3 model ____ (ratio ____).
- Noise margin (Eq. 4.20 recomputed): measured sigma ____ LSB; margin D/2 = ____; P_err = ____ (Gaussian assumption).
- Step selection (E6): smallest step with BER 0 on all clips ____.
- Limits: PSNR and SNR are objective only; no PESQ or listening test: ____. Payload fixed at 16 KiB.
