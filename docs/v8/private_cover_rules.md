# V8-4 Private-cover rules (Yatharth)

1. A cover is used once. Never publish the original cover; publish only the stego file.
2. Never reuse a cover for a second message. Comparing two stego files of one cover, or cover vs stego,
   shows exactly where the data is.
3. Delete or archive the cover offline after hiding; do not upload it, mail it or keep it in the shared folder.
4. Use your own recordings. Do not use famous or downloadable clips, because an attacker can fetch the original.
5. The tool enforces rule 2: cover_registry.json keeps the SHA-256 of each used cover (hash only, no audio,
   no keys, no messages). Reuse raises CoverReuseError unless --allow-reuse is given on purpose.
6. cover_registry.json is local to one machine and is not committed to git.

## Limits
- The registry only knows covers used on this machine. Two people can still reuse one clip.
- Re-encoding the cover (different bytes) gives a different hash; the registry cannot detect that.
