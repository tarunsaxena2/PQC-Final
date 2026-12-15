# Live demo script and backup video (Week 4 Day 4 and 5)

Machine: the Windows demo laptop, charger plugged in, venv active, a clean folder `demo\` with speech1.wav and secret.txt. Rehearse twice. Record the backup video on the same laptop (Win + G, Xbox Game Bar, or OBS Studio). 1920x1080, microphone on, no notifications.

| Step | Time | Command or action | Say |
|---|---|---|---|
| 1 | 0:00 | `python code\tool_cli_real.py backends` | liboqs is active, so these are the headline numbers |
| 2 | 0:20 | `python code\tool_cli_real.py keygen --level 768 --out keys` | the receiver makes ek and dk; dk is passphrase-encrypted |
| 3 | 1:00 | `python code\tool_cli_real.py capacity --carrier demo\speech1.wav --level 768` | capacity before embedding |
| 4 | 1:30 | `python code\tool_cli_real.py hide --carrier demo\speech1.wav --file demo\secret.txt --ek keys\<name>.ek --mode pqc --out demo\stego.wav` | only the 1,088 B ciphertext travels inside the audio |
| 5 | 2:30 | play demo\speech1.wav and demo\stego.wav | PSNR about 87 dB, BER 0 |
| 6 | 3:00 | `python code\tool_cli_real.py extract --stego demo\stego.wav --dk keys\<name>.dk --out demo\recovered.txt` then `fc demo\secret.txt demo\recovered.txt` | identical |
| 7 | 3:40 | extract with another dk, or flip one byte of stego.wav and extract | wrong key or tampering: an error and no output file |
| 8 | 4:20 | `python code\gui_real.py`, open Benchmark | key exchange is about 0.5% of the pipeline; embedding dominates |
| 9 | 5:00 | optional: `python code\tool_cli_real.py dashboard` | read-only results dashboard |

If the live demo fails: play the backup video (demo\backup_demo.mp4) and say so. Never run a benchmark live: the timing needs a quiet machine.
Video checklist: [ ] steps 1 to 8 shown [ ] shows the wrong-key failure [ ] file saved as demo\backup_demo.mp4 [ ] copy on a USB stick.
