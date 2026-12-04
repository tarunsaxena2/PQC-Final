Subject: Week 2 progress note, audio layer (Yatharth Raghuvanshi)

Respected Sir,

Done this week (audio layer):
- Collected 6 test clips (3 speech, 3 music), converted to 44.1 kHz mono 16-bit WAV; ffmpeg installed for the robustness experiment (E7).
- Implemented QIM embedding on mid-band DCT coefficients with dither and the keyed permutation. Tests T7, T8, T9 and T10 pass (34 of 34 tests in the repo pass on Python 3.14.10).
- WAV round trip on 6 clips with dither on and off (T9): [BER and PSNR from wav_dither.csv].
- Clipping guard added. Maximum payload per clip with header and MAC overhead tabulated (fixed header 11 B plus KEM ciphertext): [20 s ML-KEM-768 figure from capacity_table.csv].
- Reviewed the container layer: header code works; pack and unpack are still the stub in the repository, so T5, T6 and T11 could not be tested yet. Re-review planned once the real code is merged.

In progress:
- Open-access references 10 to 18: [n] of 9 downloaded; the rest requested through the library.
- Final step size, band and frame size will be chosen by experiment E6 (Week 3).

Blockers / questions:
- Capacity of a 20 s clip: the code gives 51,660 B raw; the plan uses 51,652 B. [resolved or not]
- The .bib I have contains 34 entries; the plan expects 36. [resolved or not]
- Real container implementation needed before integration tests.

Next week (Week 3):
- E6 step-size sweep, E5 imperceptibility, E7 robustness, E9 steganalysis, and drafting Sections 6.6, 6.9 and 6.12b.

Regards,
Yatharth Raghuvanshi
Audio Layer Lead
