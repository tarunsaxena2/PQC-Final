from pathlib import Path

p = Path("notes/week6/replay_spec_v3.md")
if not p.exists():
    raise SystemExit("spec not found: create it first")
t = p.read_text(encoding="utf-8-sig")
if "## 11. As shipped" in t:
    raise SystemExit("already added")
t = t.rstrip() + """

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
"""
p.write_text(t + "\n", encoding="utf-8")
print("section 11 added")