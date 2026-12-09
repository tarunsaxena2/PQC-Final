flowchart LR
  A[File bytes] --> B[AES-128-CBC + HMAC]
  B --> C[Body bits]
  C --> D[Keyed permutation K_perm]
  D --> E[QIM on mid-band DCT]
  H[Header: magic, version, level, mode, KEM ct, length] --> F[Fixed positions]
  F --> E
  E --> G[Dither]
  G --> W[16-bit WAV]