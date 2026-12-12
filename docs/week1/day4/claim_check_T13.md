# Claim check for references 28 to 36 (T13)

Rule: for every report sentence that cites [28] to [36], open the source and check that it really supports the sentence. Software and URL-only entries get a version and an access date.
Numbering assumed = order in references_PQC.bib. The report sentences were not available, so the last column says what each source can and cannot support. Fill the real sentences from the report.

## Known problem: [28]
| Ref | Section | Problem | Result of check (2026-12-08) | Action |
|---|---|---|---|---|
| [28] | 2.5 | image survey cited for an audio claim | The paper states that it covers images and does not discuss audio | reword to an image claim or replace the source |
| [28] | 6.10.4 | same | same | same |

Replacement candidate (NOT yet opened by you, do not cite until you do): a review of digital audio steganography techniques in EURASIP Journal on Audio, Speech, and Music Processing, 2012, DOI 10.1186/1687-4722-2012-25. Its abstract says it reviews audio steganography methods and evaluates robustness, security and hiding capacity. Title and authors are from memory (Djebbar, Ayad, Abed Meraim, Hamam, "Comparative study of digital audio steganography techniques"): confirm them on the page.

## What each source can support
| Ref | Supports | Does not support |
|---|---|---|
| [29] Fridrich book | general steganography and steganalysis, detectability arguments | audio-specific results (book is image-focused) |
| [30] Ahmed 1974 | definition of the DCT, FFT-based algorithm | steganography, QIM, audio |
| [31] Chen, Wornell 2001 | QIM and dither modulation, rate-distortion-robustness trade-off | later robustness numbers of this project |
| [32] Cox et al. | watermarking and steganography framework, QIM in 2nd edition | exact page claims: give the page number when citing |
| [33] FIPS 197-upd1 | AES-128/192/256, 128-bit blocks | modes of operation, MAC |
| [34] SP 800-38A | CBC mode and padding context | integrity: CBC alone gives none (matches the 6.10.3 rewrite) |
| [35] Webster et al. (arXiv 2026) | RSA-2048 with under 100 000 physical qubits, under stated hardware assumptions | a fixed date for a codebreaking machine; peer-reviewed status (preprint) |
| [36] Pappalardo et al. (ePrint 2026) | RSA-2048 on about 23 000 cat qubits in 3.14 days, under stated assumptions | existence of such hardware (it assumes cat-qubit hardware) |

## Table (filled as far as possible without the report)
Status words: SOURCE OK = source opened and details match. SENTENCE PENDING = the report sentence was not available, so only the source side is checked.

| Ref | Section | Citing sentence (short) | Supports? | Action |
|---|---|---|---|---|
| [28] | 2.5 | audio claim (sentence not seen) | NO, the survey is images only | Reword to an image claim, or cite the audio review (see below) once you have opened it |
| [28] | 6.10.4 | audio claim (sentence not seen) | NO, same | same |
| [29] | not known | | SOURCE OK, SENTENCE PENDING | Keep only for general steganography and steganalysis claims |
| [30] | not known | | SOURCE OK, SENTENCE PENDING | Keep for DCT definition only |
| [31] | not known | | SOURCE OK, SENTENCE PENDING | Keep for QIM and dither modulation |
| [32] | not known | | SOURCE OK, SENTENCE PENDING | Add page or chapter number when cited |
| [33] | not known | | SOURCE OK, SENTENCE PENDING | Keep for AES only |
| [34] | not known | | SOURCE OK, SENTENCE PENDING | Keep for CBC mode only, not for integrity |
| [35] | probably 1.1 (RSA qubit estimates) | | SOURCE OK, SENTENCE PENDING | Write "under stated assumptions" and "preprint" |
| [36] | probably 1.1 | | SOURCE OK, SENTENCE PENDING | same |

## Fix for [28] that you can use today (does not need the report)
Use this rule for both sentences:
1. If the sentence is about hiding data in images or about steganography in general (goals: undetectability, robustness, capacity), keep [28].
2. If it says something about audio, change the source to the audio review below, or delete the audio part of the sentence.

Suggested replacement source (open it first, then cite): digital audio steganography review, EURASIP Journal on Audio, Speech, and Music Processing, 2012, DOI 10.1186/1687-4722-2012-25. Its abstract says it reviews audio steganography methods and compares robustness, security and hiding capacity. Add it to references_PQC.bib as entry 37 only after you have confirmed the title and authors on the page; the reference list then has 37 entries, so tell the team.

## Finish later (5 minutes when you have the report)
Search the report for [28] to [36], paste each citing sentence in the table above, and change SENTENCE PENDING to Yes or No.
