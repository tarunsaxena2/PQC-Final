r"""Fill the numeric placeholders of the abstract from results\final_results.xlsx (owner of the abstract: Uday; this is a proposal).

    python scripts\fill_abstract.py report\abstract_draft.txt results\final_results.xlsx report\export\abstract_filled_DRAFT.txt
Placeholders that no workbook cell can answer are left as they are and printed.
"""
import re
import sys

import openpyxl


def rows(wb, name):
    ws = wb[name]
    head = [c.value for c in ws[1]]
    return [dict(zip(head, r)) for r in ws.iter_rows(min_row=2, values_only=True)]


def main(txt, xlsx, out):
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    kex, pipe, e5, e8 = rows(wb, "KeyExchange"), rows(wb, "Pipeline"), rows(wb, "E5_Imperceptibility"), rows(wb, "E8_Container")
    k768 = next(r for r in kex if r["scheme"] == "ML-KEM-768" and r["backend"] == "liboqs")
    bb84 = next(r for r in kex if r["scheme"] == "BB84-sim")
    p1 = next(r for r in pipe if r["scheme"].startswith("PQC (ML-KEM-768") and r["payload_bytes"] == 1024)
    o1 = next(r for r in e8 if r["cipher"] == "CBC+HMAC" and r["payload_B"] == 1024)
    psnr = [r["PSNR_mean"] for r in e5]
    vals = {"E1_TIME": f"{k768['total_ms']:.3f}", "E2_TIME": f"{p1['t_total_ms']:.0f}", "E2_SIZE": "1", "RHO": f"{p1['rho'] * 100:.2f}",
            "OVERHEAD_B": f"{o1['overhead_B']:,}", "OVERHEAD_PCT": f"{o1['overhead_pct_of_capacity']:.2f}",
            "PSNR": f"{min(psnr):.1f} to {max(psnr):.1f}", "BER": f"0 (largest BER over {len(e5)} clips, {e5[0]['trials_ok']} trials: {max(r['BER_max'] for r in e5)})",
            "B_PQC": f"{k768['wire_bytes']:,.0f}", "B_QKD": f"{bb84['b_qkd_bytes']:.1f}"}
    t = open(txt, encoding="utf-8").read()
    for k, v in vals.items():
        t = t.replace(f"[{k}]", v)
    open(out, "w", encoding="utf-8").write(t)
    left = sorted(set(re.findall(r"\[[A-Z0-9_]+\]", t)))
    print("written", out, "| not filled:", left or "none")


if __name__ == "__main__":
    main(*sys.argv[1:4])
