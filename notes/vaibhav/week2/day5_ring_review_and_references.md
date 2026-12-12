# Week 2 Day 5: ring review of Yatharth's audio layer, and references 1 to 9 download

## 1. Review Yatharth's audio layer and tests T7 to T10
Get his branch: `git fetch origin` then `git checkout origin/yatharth/audio-layer -- .` is NOT safe. Instead read it without changing yours:
`git log --oneline origin/<his-branch> -5` and `git show origin/<his-branch>:code/<file>` (ask him for the branch name).
Write comments in `notes/vaibhav/week2/review_comments_audio_layer.md` using the table below.

Checklist (tick each, add a comment when something is unclear):
- [ ] Functions match the frozen interface: `embed_header`, `extract_header` (fixed positions, read first), `embed_body`, `extract_body` (keyed by K_perm and step), `capacity(clip)`.
- [ ] K_perm is the 16-byte value from `derive_keys` (bytes 16 to 31 of the 64-byte block), not a separate key.
- [ ] T7: permutation is valid (a true permutation), key-dependent and deterministic. Different K_perm gives a different order.
- [ ] T8: QIM embed / extract round trip returns the exact bits.
- [ ] T9: 16-bit WAV save and read back gives BER = 0 on all 6 clips; dither on and off recorded.
- [ ] T10: "payload too large" is a clear error and nothing is written.
- [ ] Capacity figure is 51,652 B for 20 s everywhere (not 51,660 B).
- [ ] No secrets in logs, prints or exception messages. Paths use pathlib; files opened in binary mode.
- [ ] Edge cases: empty payload, payload exactly at capacity, mono 16-bit only, clipping near full scale.
- [ ] Tests run on Windows with Python 3.14 (`python -m pytest tests -q`).

| File and line | Comment | Severity (high / medium / low) | Owner | Fixed (Y/N) |
|---|---|---|---|---|

## 2. Download the open-access references 1 to 9 (target 70% or more)
```
python tools\refs_download.py
```
It saves PDFs in `references_local\pdfs\` (not committed) and writes `notes\vaibhav\week2\references_1_to_9_download_status.md`. Open each PDF and confirm title, authors and year. Items marked paywalled or failed go on the library request list: reference 6 (Mosca, IEEE) is expected to be paywalled.
