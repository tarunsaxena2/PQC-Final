# Merged QKD note (target: one page, cited)

Merge A to D on Week 1 Day 4. Placement in the report (Week 3 Day 4): sourced paragraphs in 2.1 and 1.2, and replace the "qualitative argument" bullet in the Discussion (6.11).

## Rules
- Only sourced facts. Every figure has a source and an access date.
- Only cite what you opened. Check title, authors, year, DOI on the source page.
- Never call a simulation quantum security. This project's BB84 is a classical simulation.
- Say plainly that PQC sends more bytes than the BB84 classical channel (ML-KEM-768: 2,272 B, public key plus ciphertext). The advantage is no quantum hardware, no distance limit, software deployment.

## Structure
| Part | Topic | Owner | Status | Words |
|---|---|---|---|---|
| Intro | what QKD is, two lines | Tarun | todo | 40 |
| A | hardware needs and cost | Vaibhav | wait for Vaibhav | |
| B | distance and key rate | Yatharth | wait for Yatharth | |
| C | quantum cloud access (IBM Quantum) | Uday | wait for Uday | |
| D | time to deploy and practical problems | Tarun | draft in qkd_note_part_D.md | about 200 |
| Close | what this means for the project | Tarun | todo | 50 |

## Closing paragraph (draft wording to adapt after A to C are in)
This project uses ML-KEM because it needs no quantum hardware and works on any network path. Its BB84 code is a classical simulation, used only as a comparison, and is not a claim of quantum security. ML-KEM puts more bytes on the wire than the BB84 classical channel; the argument for it is deployment, not size.

## Merge checklist
- [ ] A, B, C received, same citation style as D
- [ ] No fact repeated between parts (distance and trusted nodes are in B)
- [ ] Each part has its access dates
- [ ] Total length one page
- [ ] Reference entries added with version or access date for URL-only items
