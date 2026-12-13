r"""Appendix B (workbook map) from results\final_results.json, so it always matches the frozen workbook.

    python scripts\make_appendix_b.py results\final_results.json report\appendices\appendix_B_workbook_map_FINAL.md
"""
import json
import sys

import openpyxl  # noqa: F401  (only to fail early if the venv is wrong)

NOTES = {"KeyExchange": "E1 key exchange", "Pipeline": "E2 end-to-end pipeline", "Pipeline_Raw_Trials": "E2, one row per trial",
         "QBER_Sweep": "E4 BB84 QBER sweep", "E5_Imperceptibility": "E5 imperceptibility", "E6_StepSweep": "E6 QIM step sweep",
         "E7_Robustness": "E7 robustness", "E8_Container": "E8 hide / extract round trip", "E9_Steganalysis": "E9 steganalysis",
         "Summary": "machine, versions, source hashes"}


def main(js, out):
    d = json.load(open(js, encoding="utf-8"))
    lines = ["# Appendix B: workbook map (results\\final_results.xlsx)", "",
             f"Built {d['built']} from the files below; the first 16 hex digits of each SHA-256 are on the Summary sheet.", "",
             "| Sheet | Rows | Content | Source file | SHA-256 (16) |", "|---|---|---|---|---|"]
    lines.append(f"| Summary | - | {NOTES['Summary']} | - | - |")
    for s in d["sources"]:
        lines.append(f"| {s['sheet']} | {s['rows']} | {NOTES.get(s['sheet'], '')} | {s['file']} | {s['sha256_16']} |")
        if s["sheet"] == "Pipeline":
            lines.append(f"| Pipeline_Raw_Trials | {len(d['pipeline_raw'])} | {NOTES['Pipeline_Raw_Trials']} | same file | same |")
    lines += ["", "E3 (ablation) has no sheet in this workbook unless the owner adds one. No secrets are stored in any sheet."]
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("written", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
