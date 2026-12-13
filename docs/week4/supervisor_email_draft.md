# Email to the supervisor with the full draft (Week 4 Day 2)

Subject: PQC ML-KEM audio steganography: full report draft (v1)

Dear Sir,

Please find the full draft of the project report attached (DOCX and PDF), with the results workbook (final_results.xlsx). Summary of the headline results from the final run (one Windows 11 laptop, Python 3.14.5, liboqs 0.16.0):
- ML-KEM-768 key exchange: 0.622 ms; whole pipeline: 129 to 150 ms; key exchange is about 0.5% of the pipeline time.
- Extraction is lossless on WAV (BER 0). MP3, resampling and trimming destroy the data (reported as measured).
- PQC sends more bytes than the BB84 classical channel (2,272 B against 648.9 B); the benefit is no quantum hardware, no distance limit and software deployment. The BB84 part is a simulation.

Sections still open in this draft: [list from report\export\MISSING.md]. We would be grateful for your comments on the crypto, steganography and container parts by [date].
Questions for you: deliverables and final deadline; whether a research paper and slides are required; whether AES-CBC + HMAC stays the default with AES-GCM as an option.

Regards,
Tarun Saxena (for the team)
