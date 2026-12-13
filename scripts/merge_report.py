r"""Merge every drafted section into one report (Markdown), in chapter order, and list what is still missing.

    python scripts\merge_report.py --src report\sections report\appendices notes docs\week3\day3 report --out report\export\report_full_draft.md
Then (needs pandoc):  pandoc report\export\report_full_draft.md -o report\export\report.docx --toc --toc-depth=2
A section that has no file gets a visible [MISSING] line and an entry in MISSING.md (with its owner); nothing is invented.
"""
import argparse
import re
from pathlib import Path

# (heading, owner, candidate file names; the first one found is used; "*" after a name means the file covers several headings)
MAP = [
 ("Abstract", "Uday", ["abstract_draft.txt"]),
 ("1 Introduction", "Vaibhav", ["1_introduction.md", "ch1_introduction.md"]),
 ("2.1 Background", "Yatharth", ["2_1_background.md"]),
 ("2.2 to 2.4", "Vaibhav", ["2_2_to_2_4.md"]),
 ("2.5 Audio steganography", "Yatharth", ["2_5_audio_steganography.md"]),
 ("2.6 AES-CBC and integrity", "Uday", ["2_6_aes_cbc.md"]),
 ("2.7 Research gap", "Yatharth", ["2_7_research_gap.md"]),
 ("3.1 Workflow", "Tarun", ["3_1_workflow.md"]),
 ("3.2 Development approach", "Tarun", ["3_2_development_model.md"]),
 ("3.3 and 3.4 Data flow diagrams", "Uday", ["3_3_3_4_dfd.md"]),
 ("3.5 Architecture", "Vaibhav", ["3_5_architecture.md"]),
 ("3.6 Software environment", "Tarun", ["3_6_environment.md"]),
 ("3.7 Evaluation design", "Tarun", ["3_7_evaluation_design.md"]),
 ("4.1 to 4.3 KEM, BB84, HKDF", "Vaibhav", ["4_1_to_4_3.md"]),
 ("4.4 AES-CBC and HMAC", "Uday", ["4_4_aes_hmac.md", "ch4_4_draft.md"]),
 ("4.5 to 4.7 Audio design", "Yatharth", ["4_5_to_4_7_audio_design.md"]),
 ("4.8 Test data", "Uday", ["4_8_test_data.md"]),
 ("5.1 Implementation overview", "Tarun", ["5_1_implementation_overview.md"]),
 ("5.2 and 5.3 Key and container code", "Vaibhav, Uday", ["5_2_5_3.md"]),
 ("5.4 and 5.5 Audio implementation", "Yatharth", ["5_4_5_5_audio_implementation.md"]),
 ("5.6 BB84 simulator", "Vaibhav", ["5_6_bb84.md"]),
 ("5.7 Command line and GUI", "Tarun", ["5_7_tool_cli_gui.md"]),
 ("5.8 Benchmark harness", "Tarun", ["5_8_benchmark_harness.md"]),
 ("6.1 Test summary", "Vaibhav", ["6_1_test_summary.md"]),
 ("6.2 to 6.5 Benchmark results", "Tarun", ["6_2_to_6_5_benchmark_results.md"]),
 ("6.6 Imperceptibility", "Yatharth", ["6_6_imperceptibility.md"]),
 ("6.7 BB84 QBER", "Vaibhav", ["6_7_bb84_qber.md"]),
 ("6.8 Ablation", "Uday", ["6_8_ablation.md"]),
 ("6.9 Robustness", "Yatharth", ["6_9_robustness.md"]),
 ("6.10 Hide / extract and integrity", "Uday", ["6_10_hide_extract.md"]),
 ("6.11 Discussion", "Tarun", ["6_11_discussion.md"]),
 ("6.12a Threat model and authentication", "Vaibhav", ["6_12a_threat_model.md"]),
 ("6.12b Detectability", "Yatharth", ["6_12b_detectability.md"]),
 ("6.12c Integrity and implementation security", "Uday", ["6_12c_integrity.md"]),
 ("6.12d Deployment limits", "Tarun", ["6_12d_deployment_limits.md"]),
 ("7 Conclusion and future work", "Tarun", ["7_conclusion_future_work.md"]),
 ("Appendix A Commands", "Tarun", ["appendix_A_commands_powershell_FINAL.md", "appendix_A_commands_powershell.md"]),
 ("Appendix B Workbook map", "Tarun", ["appendix_B_workbook_map_FINAL.md", "appendix_B_workbook_map.md"]),
 ("Appendix C Plagiarism report", "Uday", ["appendix_C_plagiarism.md"]),
]


FIGS = {"3.1 Workflow": ("fig_3_1_workflow.png", "Figure 3.1: Workflow of hide and extract"),
        "3.5 Architecture": ("fig_3_5_architecture.png", "Figure 3.5: Architecture (layers, header with mode byte, MAC)"),
        "5.7 Command line and GUI": ("gui_four_tabs.png", "Figure 5.7: GUI tabs (Benchmark, Keygen, Hide, Extract), Windows")}


def find(srcs, names):
    for n in names:
        for d in srcs:
            p = Path(d) / n
            if p.exists():
                return p
    return None


def body(p):
    t = p.read_text(encoding="utf-8").replace("\r\n", "\n")
    t = re.sub(r"\A# [^\n]*\n+", "", t)                 # the heading comes from MAP
    return re.sub(r"^(#{1,5}) ", lambda m: "#" * min(6, len(m.group(1)) + 2) + " ", t, flags=re.M)   # demote inner headings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out, missing = ["# PQC (ML-KEM) Hybrid Audio Steganography: report (merged draft)", ""], []
    for head, owner, names in MAP:
        p = find(a.src, names)
        out += [f"## {head}", ""]
        if p:
            out += [body(p).strip(), ""]
        else:
            out += [f"**[MISSING: {head}, owner {owner}]**", ""]
            missing.append((head, owner, names[0]))
        if head in FIGS:
            out += [f"![{FIGS[head][1]}](../figures/{FIGS[head][0]})", ""]
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text("\n".join(out), encoding="utf-8")
    m = ["# Missing sections", "", "| Section | Owner | Expected file |", "|---|---|---|"] + [f"| {h} | {o} | {f} |" for h, o, f in missing]
    (Path(a.out).parent / "MISSING.md").write_text("\n".join(m) + "\n", encoding="utf-8")
    print(f"{len(MAP) - len(missing)} of {len(MAP)} sections found, {len(missing)} missing -> {a.out}")


if __name__ == "__main__":
    main()
