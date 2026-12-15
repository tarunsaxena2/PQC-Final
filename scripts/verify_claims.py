"""Check every number in the report draft against results\\final_results.xlsx and write the claims register with real cell addresses.

Usage (CMD, venv active, repo root):
    python scripts\\verify_claims.py results\\final_results.xlsx 03_week3_leftovers\\claims_register_tarun_rows_with_cells.csv
Exit code 1 if any claim fails. Needs openpyxl only.
"""
import csv, sys
import openpyxl
from openpyxl.utils import get_column_letter

# id, section, claim, sheet, filter, column, expected, tolerance
# filter: "col=value;col=value"; expected "x" (one cell) or "a..b" (min..max over the filtered rows)
SPEC = [
 ("6.3","ML-KEM-768 liboqs total key exchange 0.622 ms","KeyExchange","scheme=ML-KEM-768;backend=liboqs","total_ms","0.622",0.0005),
 ("6.3","ML-KEM-768 liboqs sd 0.053 ms (100 trials)","KeyExchange","scheme=ML-KEM-768;backend=liboqs","total_std_ms","0.053",0.0005),
 ("6.3","ML-KEM-768 liboqs trials = 100","KeyExchange","scheme=ML-KEM-768;backend=liboqs","trials","100",0),
 ("6.3","ML-KEM-768 pure-Python total 8.770 ms","KeyExchange","scheme=ML-KEM-768;backend=pure","total_ms","8.770",0.0006),
 ("6.3","ML-KEM-768 public key 1,184 B","KeyExchange","scheme=ML-KEM-768;backend=liboqs","pk_bytes","1184",0),
 ("6.3","ML-KEM-768 ciphertext 1,088 B","KeyExchange","scheme=ML-KEM-768;backend=liboqs","ct_bytes","1088",0),
 ("6.3","ML-KEM-512 liboqs total 0.424 ms","KeyExchange","scheme=ML-KEM-512;backend=liboqs","total_ms","0.424",0.0006),
 ("6.3","ML-KEM-1024 liboqs total 0.844 ms","KeyExchange","scheme=ML-KEM-1024;backend=liboqs","total_ms","0.844",0.0006),
 ("6.3","X25519+ML-KEM-768 liboqs total 0.750 ms","KeyExchange","scheme=X25519+ML-KEM-768;backend=liboqs","total_ms","0.750",0.0006),
 ("6.3","BB84-sim total 0.718 ms","KeyExchange","scheme=BB84-sim","total_ms","0.718",0.0006),
 ("6.3","Hybrid total 1.499 ms","KeyExchange","scheme=Hybrid(ML-KEM-768+BB84-sim)","total_ms","1.499",0.0006),
 ("6.5","ML-KEM-512 wire 1,568 B","KeyExchange","scheme=ML-KEM-512;backend=liboqs","wire_bytes","1568",0),
 ("6.5","ML-KEM-768 wire 2,272 B","KeyExchange","scheme=ML-KEM-768;backend=liboqs","wire_bytes","2272",0),
 ("6.5","ML-KEM-1024 wire 3,136 B","KeyExchange","scheme=ML-KEM-1024;backend=liboqs","wire_bytes","3136",0),
 ("6.5","X25519+ML-KEM-768 wire 2,336 B","KeyExchange","scheme=X25519+ML-KEM-768;backend=liboqs","wire_bytes","2336",0),
 ("6.5","Hybrid wire 2,920 B","KeyExchange","scheme=Hybrid(ML-KEM-768+BB84-sim)","wire_bytes","2920",0),
 ("6.5","BB84-sim wire 648 B","KeyExchange","scheme=BB84-sim","wire_bytes","648",0),
 ("6.5","B_QKD = 648.9 B (2,048 qubits, 2% QBER)","KeyExchange","scheme=BB84-sim","b_qkd_bytes","648.9",0.05),
 ("6.5","liboqs ML-KEM-768 process baseline 48.26 MiB","KeyExchange","scheme=ML-KEM-768;backend=liboqs","proc_baseline_mib","48.26",0.005),
 ("6.5","liboqs ML-KEM-768 process delta 0.20 MiB","KeyExchange","scheme=ML-KEM-768;backend=liboqs","proc_delta_mib","0.2",0.005),
 ("6.5","BB84-sim process delta 0.88 MiB","KeyExchange","scheme=BB84-sim","proc_delta_mib","0.88",0.005),
 ("6.5","Hybrid process delta 1.80 MiB","KeyExchange","scheme=Hybrid(ML-KEM-768+BB84-sim)","proc_delta_mib","1.8",0.005),
 ("6.4","Pipeline total 129 to 150 ms (all schemes, payloads)","Pipeline","","t_total_ms","129..150",0.5),
 ("6.4","rho PQC-768 0.0049 to 0.0056","Pipeline","scheme=PQC (ML-KEM-768)","rho","0.0049..0.0056",0.00005),
 ("6.4","rho PQC-1024 0.0065 to 0.0075","Pipeline","scheme=PQC (ML-KEM-1024)","rho","0.0065..0.0075",0.00005),
 ("6.4","rho QKD-sim 0.0057 to 0.0072","Pipeline","scheme=QKD (BB84-sim)","rho","0.0057..0.0072",0.00005),
 ("6.4","rho Hybrid 0.0105 to 0.0126","Pipeline","scheme=Hybrid (ML-KEM-768 + BB84-sim)","rho","0.0105..0.0126",0.00005),
 ("6.4","BER = 0 in all E2 cells","Pipeline","","ber","0..0",0),
 ("6.4","PSNR PQC-768 at 1 KiB 94.4 dB","Pipeline","scheme=PQC (ML-KEM-768);payload_bytes=1024","psnr_db","94.4",0.05),
 ("6.4","PSNR PQC-768 at 32 KiB 84.4 dB","Pipeline","scheme=PQC (ML-KEM-768);payload_bytes=32768","psnr_db","84.4",0.05),
 ("6.4","Key exchange in pipeline PQC-768 0.71 to 0.73 ms","Pipeline","scheme=PQC (ML-KEM-768)","t_kx_ms","0.71..0.73",0.01),
 ("6.4","Key exchange in pipeline Hybrid 1.56 to 1.69 ms","Pipeline","scheme=Hybrid (ML-KEM-768 + BB84-sim)","t_kx_ms","1.56..1.69",0.01),
 ("6.12d","Container header 1,099 B (ML-KEM-768, 1 KiB payload, CBC+HMAC)","E8_Container","cipher=CBC+HMAC;payload_B=1024","header_B","1099",0),
 ("6.12d","Container overhead 1,163 B (header + IV + padding + 32 B tag)","E8_Container","cipher=CBC+HMAC;payload_B=1024","overhead_B","1163",0),
 ("6.12d","Container overhead 2.25% of a 20 s clip's capacity","E8_Container","cipher=CBC+HMAC;payload_B=1024","overhead_pct_of_capacity","2.25",0.005),
 ("6.12d","1 KiB payload uses 4.2% of capacity (PQC-768)","Pipeline","scheme=PQC (ML-KEM-768);payload_bytes=1024","util_pct","4.23",0.05),
 ("6.12d","32 KiB payload uses 65.7% of capacity (PQC-768)","Pipeline","scheme=PQC (ML-KEM-768);payload_bytes=32768","util_pct","65.68",0.05),
 ("6.5","E2 process delta 5.1 to 7.6 MiB","Pipeline","","proc_delta_mib","5.09..7.55",0.01),
 ("6.5","E2 tracemalloc-type peak about 33 MiB","Pipeline","","pipeline_peak_mib","33.3..33.7",0.1),
 ("6.7","E4 success rate 100% at 9% QBER","QBER_Sweep","qber_pct=9","success_rate","1",0),
 ("6.7","E4 success rate 90% at 11% QBER","QBER_Sweep","qber_pct=11","success_rate","0.9",0.001),
 ("6.7","E4 success rate 0% at 13% QBER","QBER_Sweep","qber_pct=13","success_rate","0",0),
 ("3.6","Python 3.14.5 (timing machine)","Summary","label=python","value","3.14.5",None),
 ("3.6","cryptography 50.0.2 (timing machine)","Summary","label=cryptography","value","50.0.2",None),
 ("3.6","numpy 2.5.5","Summary","label=numpy","value","2.5.5",None),
 ("3.6","scipy 1.18.1","Summary","label=scipy","value","1.18.1",None),
 ("3.6","psutil 7.2.2","Summary","label=psutil","value","7.2.2",None),
 ("3.6","liboqs 0.16.0","Summary","label=liboqs_version","value","0.16.0",None),
 ("6.2","Power plan High performance","Summary","label=power_plan","value","High performance",None),
 ("6.2","CPU i5-12450H","Summary","label=cpu","value","12th Gen Intel(R) Core(TM) i5-12450H",None),
]

def norm(v):
    try: return float(v)
    except Exception: return str(v)

def main(xlsx, out):
    wb = openpyxl.load_workbook(xlsx, data_only=True)
    rows_out, bad = [], 0
    for n, (sec, claim, sheet, flt, col, exp, tol) in enumerate(SPEC, 1):
        ws = wb[sheet]
        if sheet == "Summary":                       # label in column A, value in column B
            hits = [(r[0].row, r[1].value) for r in ws.iter_rows(min_row=2) if r[0].value == flt.split("=")[1]]
            ok = bool(hits) and str(hits[0][1]) == exp
            cells = f"Summary!B{hits[0][0]}" if hits else "NOT FOUND"
            actual = hits[0][1] if hits else ""
        else:
            head = [c.value for c in ws[1]]
            ci = head.index(col) + 1
            conds = [(head.index(a.split("=")[0]) + 1, a.split("=", 1)[1]) for a in flt.split(";") if a]
            picked = []
            for r in ws.iter_rows(min_row=2):
                if all(str(r[c - 1].value) == v or (norm(r[c - 1].value) == norm(v)) for c, v in conds):
                    picked.append((r[ci - 1].coordinate, r[ci - 1].value))
            if not picked:
                ok, cells, actual = False, "NOT FOUND", ""
            elif ".." in exp:
                lo, hi = (float(x) for x in exp.split(".."))
                vals = [v for _, v in picked]
                ok = abs(min(vals) - lo) <= tol and abs(max(vals) - hi) <= tol
                cells = f"{sheet}!{picked[0][0]}:{picked[-1][0]} (min {min(vals):.5g}, max {max(vals):.5g})"
                actual = f"{min(vals):.5g}..{max(vals):.5g}"
            else:
                v = picked[0][1]
                ok = abs(float(v) - float(exp)) <= tol
                cells, actual = f"{sheet}!{picked[0][0]}", v
        bad += 0 if ok else 1
        rows_out.append([f"T-{n:02d}", sec, claim, cells, actual, "PASS" if ok else "FAIL", "Tarun", "to tick Week 4 Day 2", "no"])
    # derived claims (arithmetic, not cells)
    d = [("6.11","PQC sends about 3.5x the BB84 classical bytes: 2272 / 648.9", 2272/648.9, 3.5, 0.05)]
    for k, (sec, claim, val, exp, tol) in enumerate(d, len(SPEC) + 1):
        ok = abs(val - exp) <= tol; bad += 0 if ok else 1
        rows_out.append([f"T-{k:02d}", sec, claim, "derived (arithmetic)", round(val, 3), "PASS" if ok else "FAIL", "Tarun", "to tick Week 4 Day 2", "no"])
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "section", "claim", "workbook cell", "actual value", "check", "owner", "status", "old-run flag"])
        w.writerows(rows_out)
    print(f"{len(rows_out)} claims, {bad} failed -> {out}")
    for r in rows_out:
        if r[5] == "FAIL": print("FAIL:", r[0], r[2], "|", r[3], "| actual", r[4])
    return 1 if bad else 0

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2]))
