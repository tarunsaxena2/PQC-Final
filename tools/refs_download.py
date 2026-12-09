"""Download the open-access references 1-9 (Week 2 Day 5) and write a status table.

    python tools/refs_download.py
PDFs go to references_local/pdfs/NN_author_year.pdf (NOT committed; copyright and size).
The links below are the usual open-access copies. Rule: open each PDF and confirm the title,
authors and year match the reference before you cite it. Paywalled items go on the library list.
"""
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "references_local" / "pdfs"
STATUS = ROOT / "notes" / "vaibhav" / "week2" / "references_1_to_9_download_status.md"

REFS = [  # number, file name, title, url (None = paywalled)
    (1, "01_nist_2024.pdf", "FIPS 203 Module-Lattice-Based KEM Standard", "https://nvlpubs.nist.gov/nistpubs/FIPS/NIST.FIPS.203.pdf"),
    (2, "02_bos_2018.pdf", "CRYSTALS-Kyber (IEEE EuroS&P 2018; ePrint 2017/634)", "https://eprint.iacr.org/2017/634.pdf"),
    (3, "03_shor_1997.pdf", "Shor, polynomial-time algorithms (arXiv quant-ph/9508027)", "https://arxiv.org/pdf/quant-ph/9508027"),
    (4, "04_gidney_2021.pdf", "Gidney and Ekera, 20 million noisy qubits (arXiv 1905.09749)", "https://arxiv.org/pdf/1905.09749"),
    (5, "05_gidney_2025.pdf", "Gidney, under a million noisy qubits (arXiv 2505.15917)", "https://arxiv.org/pdf/2505.15917"),
    (6, "06_mosca_2018.pdf", "Mosca, Cybersecurity in an era with quantum computers (IEEE S&P)", None),
    (7, "07_moody_2026.pdf", "NIST IR 8547 final (2026)", "https://nvlpubs.nist.gov/nistpubs/ir/2026/NIST.IR.8547.pdf"),
    (8, "08_bennett_1984.pdf", "BB84 reprint (arXiv 2003.06557)", "https://arxiv.org/pdf/2003.06557"),
    (9, "09_scarani_2009.pdf", "Scarani et al., security of practical QKD (arXiv 0802.4155)", "https://arxiv.org/pdf/0802.4155"),
]


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (student project)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if not data.startswith(b"%PDF"):
        raise ValueError("not a PDF")
    return data


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rows, got = [], 0
    for n, fname, title, url in REFS:
        dest = OUT_DIR / fname
        if dest.exists() and dest.stat().st_size > 10000:
            status = "already downloaded"
        elif url is None:
            status = "PAYWALLED: request from the library"
        else:
            try:
                dest.write_bytes(fetch(url))
                status = "downloaded"
            except Exception as exc:
                status = f"FAILED ({exc.__class__.__name__}): download by hand, or request from the library"
        if status in ("downloaded", "already downloaded"):
            got += 1
        rows.append(f"| {n} | {title} | {fname} | {status} | |")
        print(f"[{n}] {status}")
    pct = 100 * got / len(REFS)
    text = ["# References 1 to 9: download status (Vaibhav, Week 2 Day 5)", "",
            f"Downloaded: {got} of {len(REFS)} ({pct:.0f}%). Target: 70% or more. Folder: references_local/pdfs/ (not committed).", "",
            "| # | Reference | File | Status | Title/authors/year confirmed on the PDF (Y/N) |", "|---|---|---|---|---|", *rows, "",
            "Library request list (paywalled or failed items): copy the rows above that are not downloaded.", ""]
    STATUS.parent.mkdir(parents=True, exist_ok=True)
    STATUS.write_text("\n".join(text), encoding="utf-8")
    print(f"\n{got}/{len(REFS)} ({pct:.0f}%). Status saved to {STATUS}")
    sys.exit(0)


if __name__ == "__main__":
    main()
