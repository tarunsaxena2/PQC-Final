"""BB84-sim regression log (Week 2 Day 3). Fixed seeds, so the log is repeatable.

    python tools/run_bb84_regression.py
Writes notes/vaibhav/week2/bb84_regression_log.txt. These are simulator checks, not report
numbers: the report's E4 numbers come from the Week 3 timing run.
"""
import platform
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from key_layer.bb84_sim import bb84_session  # noqa: E402

TRIALS, N = 200, 2048
lines = [f"BB84-sim regression log (simulation, not quantum security)",
         f"Python {platform.python_version()}, numpy {np.__version__}, {N} qubits per session, {TRIALS} sessions per row, seeds 0..{TRIALS - 1}", "",
         "| channel QBER | eavesdropper | success % | abort % | mean QBER estimate | mean sifted | mean leaked bits | mean classical bytes | Alice = Bob key % |",
         "|---|---|---|---|---|---|---|---|---|"]
for eve in (False, True):
    for q in (0.0, 0.02, 0.05, 0.08, 0.10, 0.12):
        rs = [bb84_session(N, q, np.random.default_rng(s), eve=eve) for s in range(TRIALS)]
        ok = [r for r in rs if r["ok"]]
        agree = sum(1 for r in ok if r["key"] == r["key_bob"])
        lines.append(f"| {q:.2f} | {'yes (intercept-resend)' if eve else 'no'} | {100*len(ok)/TRIALS:.1f} | "
                     f"{100*sum(r['aborted'] for r in rs)/TRIALS:.1f} | {np.mean([r['qber_est'] for r in rs]):.3f} | "
                     f"{np.mean([r['sifted'] for r in rs]):.0f} | {np.mean([r['leaked'] for r in rs]):.0f} | "
                     f"{np.mean([r['classical_bytes'] for r in rs]):.0f} | {(f'{100*agree/len(ok):.1f}' if ok else 'n/a')} |")
lines += ["", "Reading: without an eavesdropper the QBER estimate matches the channel error and keys agree;",
          "with intercept-resend the estimate is about 0.25, far above the 0.11 abort limit, so no key is produced."]
out = ROOT / "notes" / "vaibhav" / "week2" / "bb84_regression_log.txt"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
print(f"\nsaved {out}")
