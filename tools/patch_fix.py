from pathlib import Path
p = Path("tools/build_report_text.py")
t = p.read_text(encoding="utf-8")
old = "if flag_s == len(stego9) and flag_c == 0:"
new = '''if flag_c == len(cover9) and flag_s == len(stego9):
    e9_text = (f"The chi-square lattice test flagged all {flag_s} of {len(stego9)} stego files and all {flag_c} of {len(cover9)} cover files. "
               f"It therefore does not separate cover from stego on these clips. This report makes no claim of undetectability, "
               f"and it makes no claim of detectability from this test either. Stronger detectors were not evaluated.")
elif flag_s == len(stego9) and flag_c == 0:'''
if "flag_c == len(cover9) and flag_s" not in t:
    assert old in t, "anchor not found"
    p.write_text(t.replace(old, new, 1), encoding="utf-8")
print("patched build_report_text.py")

f = Path("tools/final_message.py")
s = f.read_text(encoding="utf-8")
s = s.replace('capline = cap.read_text(encoding="utf-8").splitlines()[0] if cap.exists() else "NOT RUN"',
 'raw = cap.read_bytes() if cap.exists() else b""\ncapline = (raw.decode("utf-16") if raw[:2] in (b"\\xff\\xfe", b"\\xfe\\xff") else raw.decode("utf-8", "replace")).splitlines()[0] if raw else "NOT RUN"')
import re
s = re.sub(r"4\. Agreed\..*?\n\n", lambda m: """4. E9 wording. On the reference layer the chi-square test flags covers and stego alike (stego 15/15, cover 5/5), so it does not separate them.
   On the tool layer it does: covers 0/5 flagged, stego 5/5 at every payload fraction (chi2 grows with payload). So 6.12b
   makes no stealth claim, and says plain QIM is detectable by this simple test on the tool layer (threshold |c|/step >= 5 is my choice).

""", s, count=1, flags=re.S)
f.write_text(s, encoding="utf-8")
print("patched final_message.py")
