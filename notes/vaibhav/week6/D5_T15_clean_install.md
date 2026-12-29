# D5: T15 clean-install test (run in Windows Sandbox or a new user account)

Start after Tarun gives the .exe and README. Follow only the README. Note every step that the README does not cover.
If the .exe has no sign-ek command, it was built before these changes: rebuild it.

| Step | Command (adjust the exe path) | Expect | Result |
|---|---|---|---|
| 1 | `pqc_stego_v2.exe backends` | liboqs available | |
| 2 | `pqc_stego_v2.exe keygen --out rx` | hybrid key pair | |
| 3 | `sign-keygen --out rx --name bob`, `sign-keygen --out tx --name alice` | two fingerprints | |
| 4 | `sign-ek --ek rx\receiver_768_hybrid.ek --sign rx\bob.sigsk.enc` | .ek.sig written | |
| 5 | `pin-add` bob into receiver_pins.json, alice into pins.json | pinned | |
| 6 | `hide --carrier c.wav --file m.txt --ek ... --receiver-pins receiver_pins.json --receiver bob --sign tx\alice.sigsk.enc --out s.wav` | stego written | |
| 7 | `extract --stego s.wav --dk ... --ek ... --pin-store pins.json --sender alice --out o.txt` | same file | |
| 8 | step 7 with a wrong passphrase and a new --out | exit 4, no file | |

Date, machine, README gaps, verdict (PASS / FAIL):
