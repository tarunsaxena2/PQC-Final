from pathlib import Path
p = Path("tools/e7_robustness.py")
t = p.read_text(encoding="utf-8")
if "mean_ber" in t:
    print("already patched")
else:
    reps = [
        ("    errors = Counter()\n", "    errors = Counter()\n    bers = []\n"),
        ('                else:\n                    errors["wrong_data"] += 1\n',
         '                else:\n                    errors["wrong_data"] += 1\n                bers.append(ber(payload, got))\n'),
        ('"errors": dict(errors), "source": source,',
         '"errors": dict(errors), "mean_ber": round(float(np.mean(bers)), 6) if bers else 0.0, "source": source,'),
        ('''print(f"{attack:<18}{param:<22} {ok}/{tries} recovered  {dict(errors) if errors else ''}")''',
         '''print(f"{attack:<18}{param:<22} {ok}/{tries} recovered  BER {(float(np.mean(bers)) if bers else 0.0):.2e}  {dict(errors) if errors else ''}")'''),
    ]
    for old, new in reps:
        assert old in t, "anchor not found: " + old[:50]
        t = t.replace(old, new, 1)
    p.write_text(t, encoding="utf-8")
    print("patched")
