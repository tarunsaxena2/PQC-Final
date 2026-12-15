r"""D4 - claims register v2: flag claims that rest on pre-v2 runs and add the new Week 5 claim rows.

    python scripts\claims_v2.py            -> report\claims\claims_register_v2.csv
Reads every report\claims\*rows*.csv (rows that have a workbook-cell column), looks up the sheet in
results\v2\final_results_v2.json (Run_Info) and sets the flag:
  'pre-v2 run'            the number comes from a run made before the v2 hardening: keep run date, re-run or say so
  'v2 run - recheck value' the sheet was re-run in the booked window: the OLD expected value may have changed
The new rows (authentication, no magic, ECC, low payload) start as OPEN: Vaibhav / Uday / Yatharth fill in the number.
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLAIMS = ROOT / "report" / "claims"
NEW_ROWS = [
    ("N-01", "authentication", "Sender signature (ML-DSA-65) is checked before decrypting; a wrong sender key gives exit code 3 and no output"),
    ("N-02", "no magic", "The container carries no fixed plaintext magic (Uday's container v2; v1 still has PQCS)"),
    ("N-03", "ECC", "Error-correcting code recovers the payload after the E7 robustness attacks (Yatharth's audio layer)"),
    ("N-04", "low payload", "Low-payload behaviour: capacity, overhead and BER for small payloads (E8 / E2 at 1 KiB)"),
]


def sheet_of(cell):
    return cell.split("!")[0].strip() if "!" in cell else ""


def flag_rows(rows, run_info):
    by = {i["sheet"]: i for i in run_info}
    out = []
    for r in rows:
        sheet = sheet_of(r["workbook cell"])
        info = by.get(sheet)
        if info is None:
            flag, date, src = "sheet not in v2 workbook", "", ""
        elif info["v2_run"]:
            flag, date, src = "v2 run - recheck value", info["run_date"], info["source"]
        else:
            flag, date, src = "pre-v2 run", info["run_date"], info["source"]
        out.append({"ID": r.get("ID", ""), "claim": r.get("claim", ""), "workbook cell": r["workbook cell"],
                    "old value": r.get("actual value", ""), "source": src, "run date": date, "flag": flag})
    return out


def main():
    info_path = ROOT / "results" / "v2" / "final_results_v2.json"
    if not info_path.is_file():
        sys.exit("Run tools\\make_workbook_v2.py first.")
    run_info = json.loads(info_path.read_text(encoding="utf-8"))["run_info"]
    rows = []
    for p in sorted(CLAIMS.glob("*rows*.csv")):
        if "with_cells" not in p.name and (CLAIMS / p.name.replace("_rows.csv", "_rows_with_cells.csv")).exists():
            continue                                    # the same rows twice: keep the version with cell addresses
        with open(p, newline="", encoding="utf-8-sig") as fh:
            rows += [r for r in csv.DictReader(fh) if r.get("workbook cell")]
    flagged = flag_rows(rows, run_info)
    flagged += [{"ID": i, "claim": c, "workbook cell": "", "old value": "", "source": "", "run date": "",
                 "flag": "OPEN - new v2 claim (%s)" % s} for i, s, c in NEW_ROWS]
    out = CLAIMS / "claims_register_v2.csv"
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(flagged[0].keys()))
        w.writeheader()
        w.writerows(flagged)
    n = sum(1 for r in flagged if r["flag"] == "pre-v2 run")
    print("wrote %s: %d rows, %d rest on a pre-v2 run" % (out.relative_to(ROOT), len(flagged), n))


if __name__ == "__main__":
    main()
