# Capacity of the shipped audio layer (audio_v2.py), for Table 4.2

Computed with `facade_cv2.max_payload_bytes` on a 20 s, 44.1 kHz, mono 16-bit clip (capacity depends only on the length). These are sizes, not measurements of speed.

- Total embedding capacity of a 20 s clip: **51,660 B** (raw: 861 frames x 480 bits / 8). The Summary sheet and `sizes_v2.py` use 51,652 B (= raw minus 8); the team decision is still open (docs/week1_week2/docs/capacity_decision.md). The percentages in the tables (2.25 %, 8.66 %) are the same at two decimals with either figure.
- Shipped policy: `MAX_EMBED_FRACTION = 0.5` (provisional, V8-4), so at most **25,830 B** (header + body together). The 30 % policy and 12.9 KB capacity belong to Yatharth's REFERENCE layer, not to the tool.
- Maximum payload in bytes (container v2, 20 s clip):

| Level | unsigned, no ECC | unsigned, `--ecc` | ML-DSA-65 signed, no ECC | ML-DSA-65 signed, `--ecc` |
|---|---|---|---|---|
| ML-KEM-512 | 24,988 | 21,724 | 21,679 | 18,415 |
| ML-KEM-768 | 24,668 | 21,372 | 21,359 | 18,063 |
| ML-KEM-1024 | 24,188 | 20,924 | 20,879 | 17,615 |

- ECC: own GF(256) Reed-Solomon RS(255,223), 32 parity bytes per 223 data bytes (14.3 % overhead, corrects up to 16 byte errors per block). Header and body are both stored encoded. The reference layer uses 16 parity bytes (`reedsolo`).
- Overhead without ECC for ML-KEM-768: 1,162 B unsigned, 4,471 B with ML-DSA-65.
