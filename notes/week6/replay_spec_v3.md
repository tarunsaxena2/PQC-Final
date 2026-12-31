# Replay protection and container v3 (F-08): spec draft for the Week 6 Day 1 sign-off. Owner: Uday

Status: DRAFT until Vaibhav, Yatharth and Tarun answer section 9. Container v2 (tag v2-hardening-final) is not changed.
v3 is a new module (container_v3.py). All integers are big endian. Time is UTC Unix seconds.

## 1. Problem
A correct old message still verifies if it is delivered again. Attacker: someone who has a copy of the stego file
(or of both byte strings) and hands it to the receiver again. Fix: every message carries a time and a unique ID inside
the signed and encrypted block; the receiver refuses old times and IDs it has already seen.

## 2. What changes from v2
| v2 | v3 |
|---|---|
| plaintext version 2, labels PQCS2 | plaintext version 3, labels PQCS3 (a v2 file is rejected by v3 and the other way round) |
| no time, no ID | timestamp (8 B) and message ID (16 B) inside the encrypted block |
| signed message: level, mode, kem_ct, slot, payload length and hash, SHA3-256(ek) | the same, plus timestamp and message ID |
| key blob mask from the receiver public key | mask seed derived from the shared stego key (R-7, F-11) |
| overhead = CT(level) + 74 + sig_len | overhead = CT(level) + 98 + sig_len (24 bytes more) |

## 3. Layout
Key blob: unchanged, CT(level) + 36 bytes (1,124 B at level 2): kem_ct (CT), slot32 (32), sealed_len (4); then XOR mask.

Sealed block, size = 62 + sig_len + payload_len:
| Offset | Size | Field |
|---|---|---|
| 0 | 12 | nonce (random) |
| 12 | 34 + sig_len + payload_len | AES-256-GCM ciphertext of the plaintext Q below |
| 12 + len(Q) | 16 | GCM tag |

Plaintext Q (offsets inside Q):
| Offset | Size | Field | Notes |
|---|---|---|---|
| 0 | 1 | version | 3 |
| 1 | 1 | mode | 0 pqc, 1 hybrid-x25519, 2 hybrid-qkdsim |
| 2 | 1 | flags | bit 0 = signed, other bits 0 |
| 3 | 1 | reserved | 0 |
| 4 | 2 | sig_len | 0 when unsigned |
| 6 | 8 | timestamp | sender clock, uint64 |
| 14 | 16 | message_id | random (os.urandom) |
| 30 | sig_len | signature | ML-DSA |
| 30 + sig_len | 4 | payload_len | |
| 34 + sig_len | payload_len | payload | the hidden file |

AAD = "PQCS3" + level (1 B) + plain key blob. The tag therefore covers the time and the ID.
Signed message M = "PQCS3-sig" + level + mode + kem_ct + slot32 + timestamp (8 B) + message_id (16 B)
+ payload_len (4 B) + SHA3-256(payload) + SHA3-256(ek). The time and the ID are signed, so nobody can refresh them.

## 4. Receiver procedure (order matters)
1. Unmask the key blob (stego key + ek); reject sealed_len outside 62 .. audio capacity.
2. Candidate keys per mode; AES-GCM tag check per candidate; one generic error if none passes.
3. Parse with bounds checks (version 3, mode equals the candidate, reserved 0, lengths add up exactly).
4. Signature check when verification is required or the message is signed.
5. Time window: reject if timestamp > now + 5 minutes; reject if now - timestamp > 7 days.
6. Seen check (read only): reject if the message ID is in the store.
7. The tool writes the output to a temporary file next to the final name.
8. guard.commit(message_id, timestamp): atomic insert. A duplicate at this point (race) deletes the temporary file.
9. Rename the temporary file to the final name. Only now is the file released.
The ID is saved only after every check has passed and the file is written, so a failed or tampered message never burns an ID.

## 5. Seen-ID store
- One SQLite file per receiver key, bound to SHA3-256(ek) (another key is refused). Table: id (16 B, primary key), ts.
- Default location: %LOCALAPPDATA%\pqc_stego\seen_FIRST16HEX.db, a local disk, never OneDrive or a network folder.
- Retention = max_age + max_future (7 days + 5 minutes). Older entries are deleted at every commit. This is safe: a message
  with such a timestamp is refused by the expiry check anyway.
- If the store cannot be opened, is damaged or belongs to another key: refuse (fail closed). Skipping the check is only possible
  with an explicit option chosen by Tarun, which must print a warning.

## 6. Errors (facade: catch these BEFORE the generic ContainerError, they are subclasses)
| Situation | Exception | Message | When |
|---|---|---|---|
| wrong key, damaged data, not a container | ContainerError | cannot open container (wrong key, damaged data or not a container) | before authentication |
| signature missing or invalid | SignatureError | sender signature invalid or missing | after the tag |
| older than 7 days | ExpiredError | this message is too old | after tag and signature |
| more than 5 minutes ahead | FutureError | message time is ahead of this computer's clock | after tag and signature |
| ID already in the store | ReplayError | this message was already received | after tag and signature |
| store unusable | ReplayStoreError | replay store cannot be used | when the store is opened |
Replay, expiry and future errors can only appear after the tag (and the signature) verified, so an outsider learns nothing.

## 7. Limits to state in 6.12c
- Deleting or restoring an old copy of the store allows a replay again inside the 7-day window.
- A wrong clock on either side makes good messages fail (too old / ahead of the clock). Restore the clock or ask for a new message.
- Without a signature, time and ID are not protection: anyone who knows the receiver public key can build a fresh message.
- An attacker who delivers the genuine file first makes the receiver accept that copy and refuse the later one; the content is the same.
- A message not read within 7 days must be sent again (new ID).
- The store records which messages were accepted (IDs and times, no secrets).

## 8. Tests (Day 3)
T28 same file twice (also after a restart, with concurrency, failed checks do not burn the ID).
T29 expired, ahead of the clock, boundaries, edited time or ID (tag fails; a refreshed time breaks the signature).
T30 at least 10,000 mutated inputs: no crash, hang or partial output; every failing input goes to its owner.

## 9. Decisions to sign off
| ID | Decision | Recommendation | Who |
|---|---|---|---|
| R-1 | Name and version | container_v3.py, version byte 3; v2 stays readable with --container v2 | Tarun, all |
| R-2 | Expiry and clock skew | 7 days and 5 minutes, configurable | all |
| R-3 | Fields in unsigned messages | always present (same size in every mode); real protection only when signed | Vaibhav |
| R-4 | Store | SQLite, one file per receiver key, local disk, default path above | Tarun |
| R-5 | Commit point | check read-only, write temp file, atomic commit, rename | Tarun |
| R-6 | Store problem | fail closed | Tarun |
| R-7 | Blob mask | AGREED with Vaibhav: mask_seed = HMAC-SHA256(stego_key, "PQC-STEGO container-mask v3" + SHA256(ek)); mask = SHAKE-256("PQCS3-blob-mask" + len(mask_seed) + mask_seed + ek). The raw stego key is not used twice: the audio layer derives the positions with key_layer.stego_key.position_seed(stego_key, ek). Facade parameter name still to agree | Vaibhav (agreed), Yatharth, Tarun |
| R-8 | Error messages | distinct after authentication (table in section 6) | Tarun |

## 10. Stego key (F-11) and the mask
One stego key file (read with read_stego_key). Two different subkeys come from it, never the raw key twice:
- positions of the key blob: key_layer.stego_key.position_seed(stego_key, ek) (Yatharth's audio layer);
- mask of the key blob: derive_mask_seed(stego_key, ek) = HMAC-SHA256(stego_key, "PQC-STEGO container-mask v3" + SHA256(ek)).
Without the stego key (tests only) the mask falls back to a value derived from ek alone. The facade has no stego key parameter yet; the name is to be fixed with Yatharth and Tarun. The receiver-key check (F-04) is done inside facade_cv2.hide before encapsulation, so container_v3_glue does not take receiver pins.

## 11. As shipped in the facade (agreed with Tarun, Week 6)
- Store location: <receiver dk file>.seen.db, next to the receiver key file. This replaces the %LOCALAPPDATA% default of section 5: keeping the
  store with the key it belongs to is simpler. Condition: the key folder must be on a local disk. SQLite can be locked or damaged in a OneDrive
  or network folder, and the store then fails closed (extraction is refused). The README must say so.
- The store is bound to SHA3-256(ek), so a copied or renamed file is refused by another receiver key.
- Exit code 3 is used for a replay, as it is for a wrong sender. The two cases are told apart by the message text
  ("this message was already received" and "sender signature invalid or missing"). Scripts that need to tell them apart must read the message.
- Rename failure: the facade writes a temporary file, commits the id, then renames. If the rename fails, it calls guard.forget(message_id),
  deletes the temporary file and reports that the message was not used up. Without forget() a failed rename would use up the id.
- Dashboard: it must use the same store and the same order (temporary file, commit, rename), so a file opened in the CLI cannot be replayed
  through the dashboard or the other way round.

