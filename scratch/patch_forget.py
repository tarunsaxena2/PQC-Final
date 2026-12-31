from pathlib import Path
import re

p = Path("code/container_v3.py")
t = p.read_text(encoding="utf-8-sig")
if "def forget(" in t:
    raise SystemExit("container_v3.py already has forget()")
m = re.search(r"(?m)^class ReplayGuard\b", t)
if not m or re.search(r"(?m)^(def|class) ", t[m.end():]):
    raise SystemExit("ReplayGuard is not the last block of container_v3.py: add forget() by hand after commit()")
nl = "\r\n" if "\r\n" in t else "\n"
method = '''
    def forget(self, msg_id):
        """Undo commit() when the output file could not be put in place, so the message can be tried again.
        Only the tool calls this, after a failed write; it never runs on outside input."""
        self._run(lambda con: con.execute("DELETE FROM seen WHERE id = ?", (bytes(msg_id),)))
'''.replace("\n", nl)
p.write_text(t.rstrip() + nl + method, encoding="utf-8")
print("forget() added to ReplayGuard")