"""The measurements of one decryption as a PDF. Uses matplotlib, which the project already depends on.

It only prints values it is given; a value that could not be measured is printed as "not available".
The message, passphrase and keys are never written into the report.
"""
import io
from datetime import datetime

import numpy as np
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

BLUE, ORANGE, TEAL, MAGENTA, INK, GREY = "#2563eb", "#ea580c", "#0d9488", "#c026d3", "#1e1b4b", "#5b5a86"
W, H = 8.27, 11.69          # A4, inches
LEFT, RIGHT, ROW = 0.08, 0.92, 0.0195
NA = "not available"


class _Doc:
    """Places blocks from the top of the page downwards and starts a new page when one does not fit."""

    def __init__(self, pdf):
        self.pdf, self.fig, self.page = pdf, None, 0
        self._new()

    def _new(self):
        self.close()
        self.page += 1
        self.fig, self.y = Figure(figsize=(W, H)), 0.95

    def close(self):
        if self.fig is not None:
            self.fig.text(RIGHT, 0.028, "Page %d" % self.page, ha="right", fontsize=8, color=GREY)
            self.pdf.savefig(self.fig)
            self.fig = None

    def need(self, height):
        if self.y - height < 0.05:
            self._new()

    def banner(self, title, sub):
        self.fig.add_artist(Rectangle((LEFT, self.y - 0.07), RIGHT - LEFT, 0.075, color="#4f46e5"))
        self.fig.text(LEFT + 0.02, self.y - 0.022, title, color="white", fontsize=16, weight="bold")
        self.fig.text(LEFT + 0.02, self.y - 0.052, sub, color="#ede9fe", fontsize=9)
        self.y -= 0.095

    def heading(self, text):
        self.need(0.11)          # keep a heading together with the start of its block
        self.fig.add_artist(Rectangle((LEFT, self.y - 0.018), 0.008, 0.022, color="#7c3aed"))
        self.fig.text(LEFT + 0.018, self.y - 0.014, text, fontsize=12.5, weight="bold", color=INK)
        self.y -= 0.035

    def note(self, text, width=108):
        words, lines = text.split(), [""]
        for w in words:
            if len(lines[-1]) + len(w) + 1 > width:
                lines.append("")
            lines[-1] = (lines[-1] + " " + w).strip()
        for line in lines:
            self.need(0.016)
            self.fig.text(LEFT, self.y - 0.011, line, fontsize=8.2, color=GREY)
            self.y -= 0.015
        self.y -= 0.018

    def table(self, head, rows, widths, size=8.5):
        xs = [LEFT + (RIGHT - LEFT) * sum(widths[:i]) / sum(widths) for i in range(len(widths))]

        def line(cells, bold, fill):
            if fill:
                self.fig.add_artist(Rectangle((LEFT, self.y - ROW), RIGHT - LEFT, ROW, color=fill))
            for x, cell, w in zip(xs, cells, widths):
                room = int((RIGHT - LEFT) * w / sum(widths) * W * 72 / (size * 0.52))
                cell = str(cell) if len(str(cell)) <= room else str(cell)[:room - 1] + "…"
                self.fig.text(x + 0.006, self.y - ROW * 0.7, cell, fontsize=size, color=INK,
                              weight="bold" if bold else "normal")
            self.y -= ROW

        self.need(ROW * 3)
        line(head, True, "#dfe3fb")
        for i, r in enumerate(rows):
            if self.y - ROW < 0.05:
                self._new()
                line(head, True, "#dfe3fb")
            line(r, False, "#f4f5ff" if i % 2 else None)
        self.y -= 0.018

    def chart(self, height, draw, left=LEFT + 0.03):
        self.need(height + 0.05)
        ax = self.fig.add_axes([left, self.y - height, RIGHT - left, height - 0.02])
        ax.tick_params(labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        draw(ax)
        self.y -= height + 0.045


def _f(value, fmt):
    if value is None:
        return NA
    return "infinite" if np.isinf(value) else fmt % value


def build(d) -> bytes:
    out = io.BytesIO()
    with PdfPages(out, metadata={"Title": "Audio steganography measurement report"}) as pdf:
        doc = _Doc(pdf)
        _write(doc, d)
        doc.close()
    return out.getvalue()


def _write(doc, d):
    head, q, imp = d["header"], d["quality"], d["imperceptibility"]
    doc.banner("Audio Steganography: measurement report",
               "Generated %s. All values were measured by the dashboard for this file."
               % datetime.now().astimezone().strftime("%d %b %Y, %H:%M"))
    doc.heading("Run details")
    doc.table(["Item", "Value"], [
        ["ML-KEM level", head.get("level", NA)], ["Mode", head.get("mode", NA)], ["Cipher", head.get("cipher", NA)],
        ["ML-KEM back-end", d["backend"].replace("ML-KEM back-end:", "").strip()], ["Header in audio (bytes)", head.get("header_bytes", NA)],
        ["Decrypted content (bytes)", d["message_bytes"]], ["Authentication", "passed"],
        ["Stego file SHA-256", d["stego_sha"][:48] + "…"],
        ["Stego file unchanged by extraction", "yes" if d["unchanged"] else "NO"]], [1.1, 2])

    doc.heading("Measured parameters")
    g = (lambda k, fmt: _f(q[k], fmt)) if q else (lambda k, fmt: NA + " (file not hidden by this app)")
    bits = d["bits"]
    doc.table(["Parameter", "Value"], [
        ["MSE (LSB²)", g("MSE", "%.6f")], ["RMSE (LSB)", g("RMSE", "%.6f")], ["PSNR (dB)", g("PSNR_dB", "%.2f")],
        ["SNR (dB)", g("SNR_dB", "%.2f")], ["Segmental SNR (dB)", g("segmental_SNR_dB", "%.2f")],
        ["SSIM", g("SSIM", "%.8f")], ["Correlation coefficient (CC)", g("CC", "%.8f")],
        ["BER, embedded bits", "%.6f  (%d wrong of %d)" % (bits[0] / bits[1], bits[0], bits[1]) if bits
         else NA + " (file not hidden by this app)"],
        ["BER, message", _f(d["ber_message"], "%.6f")],
        ["QBER, BB84 simulation", "%.2f %%" % (100 * d["qber"]["qber_mean"])],
        ["QBER with eavesdropper (simulation)", "%.2f %%" % (100 * d["qber_eve"]["qber_mean"])]], [1.1, 2])
    doc.note("QBER comes from the project's BB84 software simulation. It describes a simulated quantum channel, "
             "not this audio file, and it is not quantum security.")

    doc.heading("Avalanche effect (one input bit flipped, %d trials each)" % d["avalanche"][0]["trials"])
    doc.table(["Test", "Changed (%)", "Std dev"],
              [[a["test"], "%.2f" % a["mean_percent"], "%.2f" % a["sd"]] for a in d["avalanche"]], [3, 1, 1])

    doc.heading("Imperceptibility")
    if imp:
        doc.table(["Check", "Measured", "Minimum", "Result"],
                  [[c["check"], "%.6g" % c["value"], c["minimum"], "pass" if c["pass"] else "fail"]
                   for c in imp["checks"]], [2, 1.4, 1, 1])
        doc.note("Verdict: %s, %d of %d objective checks passed. No listening test or perceptual model (PESQ, ODG) "
                 "was run." % (imp["verdict"], imp["passed"], imp["total"]))
    else:
        doc.note("Not available: this app did not hide this file.")

    doc.heading("Computational time of each stage (one run)")
    times = [("Hide", k, v) for k, v in d["time_hide"].items()] + [("Extract", k, v)
                                                                   for k, v in d["time_extract"].items()]
    doc.table(["Side", "Stage", "Time (ms)"], [[s, k, "%.2f" % v] for s, k, v in times], [1, 4, 1])
    if not d["time_hide"]:
        doc.note("Hide times are not available for this file.")

    if d["steg"]:
        doc.heading("Steganalysis (project's E9 statistics)")
        doc.table(["Region", "Statistic", "Chi-square", "p-value", "Cramer's V"],
                  [[r["Region"], r["Statistic"], "%.2f" % r["Chi-square"], "%.3g" % r["p-value"],
                    "%.4f" % r["Cramer's V"]] for r in d["steg"]], [2, 2, 1, 1, 1], size=8)
        doc.note("p < 0.05 means this test can tell the two files apart. It uses the original file, which a real "
                 "attacker normally lacks.")

    if d["signature"]:
        ok, tampered, ms = d["signature"]
        doc.heading("Sender signature (ML-DSA-65)")
        doc.table(["Check", "Result"], [["Signature on this file", "valid" if ok else "NOT valid"],
                                        ["Copy with one bit flipped", "ACCEPTED" if tampered else "rejected"],
                                        ["Verification time (ms)", "%.2f" % ms]], [2, 2])

    doc.heading("Robustness test")
    rows = d["robustness"]
    if not rows:
        doc.note("Not run. Run it on the Security tests tab, then download the report again.")
        return
    doc.table(["Attack", "Recovered", "BER total", "SNR (dB)"],
              [[r["Attack"], r["Message recovered"], "-" if r["BER total"] is None else "%.5f" % r["BER total"],
                "-" if r["SNR vs stego (dB)"] is None else "%.2f" % r["SNR vs stego (dB)"]] for r in rows],
              [3.4, 1, 1, 1], size=8)
