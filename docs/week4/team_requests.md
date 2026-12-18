# What is still needed from the others (send these as they are)

## Vaibhav
- Report sections still MISSING: 1 Introduction (1_introduction.md), 2.2 to 2.4, 3.5 Architecture, 4.1 to 4.3, 5.2/5.3 (key part), 5.6 BB84, 6.1 Test summary, 6.7 BB84 QBER, 6.12a Threat model and authentication.
- 2 slides for the merged deck (key layer), replace slide 5.
- T15 clean install on the final code (`docs\week5\t15_instructions_for_vaibhav.md`) and commit the log.
- Merge dev-vaibhav into main after the final review.

## Yatharth
- Week 5 audio items: `header_seed(ek)` placement, ECC, low-payload test, reruns E5/E7/E9/E11. Nothing is pushed for Week 5 yet.
- Claims register: 16 rows still have blanks.
- 2 slides for the merged deck (audio layer), replace slide 6 (outline in `slides\week4\yatharth_slides.md`).

## Uday
- Report sections still MISSING: 2.6 AES-CBC and integrity, 3.3/3.4 DFD, 4.8 Test data, 5.2/5.3 (container part), 6.8 Ablation, 6.10 Hide/extract and integrity, 6.12c Integrity, Appendix C plagiarism report.
- Claims register: 4 rows still have blanks.
- Review report (Evidence/Status columns) for container v2.
- 2 slides for the merged deck (container), replace slide 7.

## Everyone
- Read and sign `docs\week5\d1_signoff.md`.
- Use `python -m pytest tests -q` inside the venv. Plain `pytest` collides with duplicate test folders.
