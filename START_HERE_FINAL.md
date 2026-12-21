# Final zip (18 Dec): everything after Uday's glue message

1. Uday's glue: `facade_cv2` uses `code/container_v2_glue.py` (seal / receiver_candidates). Needs `git merge origin/uday/v2-container` first.
   Tarun added an optional `backend=` argument to the glue so `--backend` works.
2. Audio v2 (DRAFT for Yatharth to review, V8-1 and V8-4): `code/audio_layer/audio_v2.py` header at keyed positions
   (`header_seed(ek)`), low-payload policy (50% of capacity), float and stereo rejected; E11 script `scripts/e11_magic_scan.py`;
   `docs/week5/audio_interface_v2.md`. Reed-Solomon (`--ecc`) is now in. NOT done: keyed sync marker, E5/E7/E9 reruns, E10, 6.12b. See docs/week5/remaining_by_member.md.
3. Dashboard (19 Dec): pages Overview, Hide, Decrypt and measure, Compare 3 audios (original, stego, audio after extraction). The Week 5 page (Container v2) and the robustness test are REMOVED: run `scripts\remove_old_dashboard_files.bat` once.
4. Tests: `tests/test_audio_v2.py`, `tests/test_dashboard_pages.py`, new tests in `tests/test_tool_cli_cv2.py`.
5. limitations_v2.md points 15 and 16; readiness check now looks for `header_seed` in `code/audio_layer`.

Apply: git pull, git merge origin/uday/v2-container, extract this zip over the project, then
  python -m pytest tests -q        (inside the venv)
  python scripts\e11_magic_scan.py --out results\v2\e11_magic.csv
Rebuild the exe afterwards: tools\build_exe_v2.bat
