// Deck of 14 slides with speaker notes. Run:  node scripts\make_deck.js results\final_results.json slides\week4\PQC_Stego_deck.pptx
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const D = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const OUT = process.argv[3];
const FIG = path.join(__dirname, "..", "report", "figures");
const B = "1F5FA8", G = "2E8B57", O = "E08A1E", P = "D6457F", INK = "1D2733", GREY = "5B6573", SOFT = "F3F5F8";
const k = (s, be) => D.kex.find(r => r.scheme === s && (!be || r.backend === be));
const pp = (pre, kb) => D.pipeline.find(r => r.scheme.startsWith(pre) && r.payload_bytes === kb * 1024);
const k768 = k("ML-KEM-768", "liboqs"), k1024 = k("ML-KEM-1024", "liboqs"), k512 = k("ML-KEM-512", "liboqs"), bb = k("BB84-sim"), hy = D.kex.find(r => r.scheme.startsWith("Hybrid"));
const pure768 = k("ML-KEM-768", "pure");
const rho = n => D.pipeline.filter(r => r.scheme.startsWith(n)).map(r => r.rho * 100);
const rng = a => `${Math.min(...a).toFixed(2)} to ${Math.max(...a).toFixed(2)}`;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625 in
pres.title = "PQC (ML-KEM) hybrid audio steganography";
const FONT = "Calibri";

function base(title, notes, tag) {
  const s = pres.addSlide();
  s.background = { color: "FFFFFF" };
  s.addShape(pres.shapes.RECTANGLE, { x: 0, y: 0, w: 0.18, h: 5.625, fill: { color: B }, line: { color: B } });
  s.addText(title, { x: 0.5, y: 0.3, w: 9, h: 0.7, fontFace: FONT, fontSize: 26, bold: true, color: INK, margin: 0, isTextBox: true });
  if (tag) s.addText(tag, { x: 0.5, y: 1.0, w: 9, h: 0.3, fontFace: FONT, fontSize: 12, color: GREY, margin: 0, isTextBox: true });
  s.addNotes(notes);
  return s;
}
const bullets = (a, o = {}) => a.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < a.length - 1, paraSpaceAfter: 6, ...o } }));

// 1 title
let s = pres.addSlide(); s.background = { color: B };
s.addText("PQC (ML-KEM) hybrid audio steganography", { x: 0.7, y: 1.5, w: 8.6, h: 1.2, fontFace: FONT, fontSize: 36, bold: true, color: "FFFFFF", margin: 0, isTextBox: true });
s.addText("A software key exchange as an alternative to QKD", { x: 0.7, y: 2.8, w: 8.6, h: 0.5, fontFace: FONT, fontSize: 20, color: "DCE8F7", margin: 0, isTextBox: true });
s.addText("Vaibhav Gautam | Yatharth Raghuvanshi | Uday Pratap Singh | Tarun Saxena\nGuide: Diwakar Shrivastava | Hindustan College of Science and Technology, Mathura", { x: 0.7, y: 4.2, w: 8.6, h: 0.8, fontFace: FONT, fontSize: 13, color: "FFFFFF", margin: 0, isTextBox: true });
s.addNotes("Introduce the team and the question: can a post-quantum key exchange that runs in software replace QKD for hiding a file in audio? Say the guide's name.");

// 2 problem
s = base("Why not QKD for this tool?", "QKD needs special hardware, has distance limits and is costly; the sourced facts are in the QKD note (parts A to D). ML-KEM is a NIST standard (FIPS 203) and runs as software. Be careful: our BB84 is a classical simulation, not quantum security.", "Sourced facts are in the QKD note");
s.addText(bullets(["QKD needs dedicated quantum hardware and a physical channel", "Distance and key rate limits; trusted nodes needed for long links", "Needs classical authentication anyway", "ML-KEM (FIPS 203) is software: any laptop, any network path", "Our BB84 is a classical simulation, used only for comparison"]), { x: 0.5, y: 1.5, w: 9, h: 3.4, fontFace: FONT, fontSize: 20, color: INK, valign: "top", margin: 0, isTextBox: true });

// 3 workflow, 4 architecture
s = base("Workflow: hide and extract", "Walk through the figure left to right. Receiver makes ek and dk once. Sender encapsulates, HKDF gives 64 B, AES-CBC plus HMAC, embed with header at fixed positions and body at keyed positions. Receiver reads header, decapsulates, checks the MAC before decrypting. Three modes.", "Figure 3.1");
s.addImage({ path: path.join(FIG, "fig_3_1_workflow.png"), x: 1.5, y: 1.4, w: 7.08, h: 4.0 });
s = base("Architecture: four layers, frozen interfaces", "Four members, four layers. The facade hide() and extract() is the only entry point for CLI and GUI. The container header carries the mode byte; the MAC is checked before decryption.", "Figure 3.5");
s.addImage({ path: path.join(FIG, "fig_3_5_architecture.png"), x: 2.4, y: 1.3, w: 5.2, h: 3.52 });

// 5-7 team slots
const slot = (t, who, n) => { const x = base(t, `Slot for ${who}. Replace this slide with ${n} slides.`, who + ": " + n + " slides go here"); x.addShape(pres.shapes.RECTANGLE, { x: 0.8, y: 1.8, w: 8.4, h: 2.6, fill: { color: SOFT }, line: { color: B, dashType: "dash", width: 1.2 } }); x.addText("Placeholder: " + who + " adds " + n + " slides here", { x: 0.8, y: 1.8, w: 8.4, h: 2.6, align: "center", valign: "middle", fontFace: FONT, fontSize: 18, color: GREY, isTextBox: true }); };
slot("Key layer", "Vaibhav", "3 to 4");
slot("Audio layer", "Yatharth", "3 to 4");
slot("Container and integrity", "Uday", "3 to 4");

// 8 results
s = base("Benchmark results (liboqs, Windows)", `E1: ML-KEM-768 ${k768.total_ms.toFixed(3)} ms with liboqs, pure-Python ${pure768.total_ms.toFixed(3)} ms, so pure-Python is only for validation. E2: whole pipeline 129 to 150 ms, almost all in embedding and extraction. Key exchange is ${rng(rho("PQC (ML-KEM-768"))} percent of it. All numbers come from final_results.xlsx; one Windows laptop, Python 3.14.5, liboqs 0.16.0.`, "E1 key exchange (100 trials) and E2 pipeline (30 trials)");
s.addChart(pres.charts.BAR, [{ name: "total key exchange (ms)", labels: ["ML-KEM-512", "ML-KEM-768", "ML-KEM-1024", "BB84-sim", "Hybrid"], values: [k512.total_ms, k768.total_ms, k1024.total_ms, bb.total_ms, hy.total_ms] }],
  { x: 0.5, y: 1.4, w: 5.6, h: 3.8, barDir: "col", chartColors: [B], showValue: true, dataLabelFormatCode: "0.000", dataLabelFontSize: 11, catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: "E5E8EC", size: 0.5 }, showLegend: false, showTitle: true, title: "E1: key exchange time (ms, liboqs)", titleFontSize: 13, titleColor: INK });
s.addText(bullets([`Pipeline: 129 to 150 ms per run`, `Key exchange share (PQC-768): ${rng(rho("PQC (ML-KEM-768"))} %`, `BER 0 in all 20 cells`, `Pure-Python ML-KEM-768: ${pure768.total_ms.toFixed(2)} ms, validation only`]), { x: 6.3, y: 1.6, w: 3.4, h: 3.2, fontFace: FONT, fontSize: 15, color: INK, valign: "top", margin: 0, isTextBox: true });

// 9 comparison table
s = base("QKD (simulation) against ML-KEM", "Be honest: the BB84 row is a classical simulation. PQC sends more bytes. Its advantage is no quantum hardware, no distance limit and software deployment.", "Numbers: final_results.xlsx; QKD facts: the sourced QKD note");
const hd = t => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: B }, fontFace: FONT, fontSize: 13 } });
const c = t => ({ text: t, options: { fontFace: FONT, fontSize: 13, color: INK } });
s.addTable([[hd(""), hd("BB84-sim"), hd("ML-KEM-768"), hd("Hybrid")],
  [c("Key exchange (ms)"), c(bb.total_ms.toFixed(3)), c(k768.total_ms.toFixed(3)), c(hy.total_ms.toFixed(3))],
  [c("Wire bytes (B)"), c(Math.round(bb.wire_bytes).toLocaleString("en-US")), c(k768.wire_bytes.toLocaleString("en-US")), c(hy.wire_bytes.toLocaleString("en-US"))],
  [c("Memory delta (MiB)"), c(bb.proc_delta_mib.toFixed(2)), c(k768.proc_delta_mib.toFixed(2)), c(hy.proc_delta_mib.toFixed(2))],
  [c("Quantum hardware"), c("simulated"), c("none"), c("none")],
  [c("Distance limit"), c("real QKD: yes"), c("none"), c("none")]],
  { x: 0.5, y: 1.5, w: 9, colW: [2.7, 2.1, 2.1, 2.1], rowH: 0.5, border: { type: "solid", pt: 0.75, color: "D5DAE0" } });

// 10 honest bytes
s = base("The honest bytes comparison", `PQC puts ${(k768.wire_bytes / bb.b_qkd_bytes).toFixed(1)} times more bytes on the wire than the BB84 classical channel: ${k768.wire_bytes} B (public key 1,184 B + ciphertext 1,088 B) against ${bb.b_qkd_bytes.toFixed(1)} B (2,048 qubits, 2 percent QBER). Only the 1,088 B ciphertext is embedded; the public key is shared in advance. This is the cost; the gain is hardware-free deployment.`, "PQC sends more bytes; its benefit is deployment, not size");
s.addChart(pres.charts.BAR, [{ name: "wire bytes", labels: ["BB84-sim", "ML-KEM-512", "ML-KEM-768", "Hybrid", "ML-KEM-1024"], values: [bb.b_qkd_bytes, k512.wire_bytes, k768.wire_bytes, hy.wire_bytes, k1024.wire_bytes] }],
  { x: 0.5, y: 1.5, w: 6.2, h: 3.7, barDir: "bar", chartColors: [P], showValue: true, dataLabelFormatCode: "#,##0", dataLabelFontSize: 11, catAxisLabelFontSize: 11, valAxisHidden: true, valGridLine: { style: "none" }, showLegend: false });
s.addText(bullets([`ML-KEM-768: ${k768.wire_bytes.toLocaleString("en-US")} B`, `BB84-sim: ${bb.b_qkd_bytes.toFixed(1)} B`, `Ratio: ${(k768.wire_bytes / bb.b_qkd_bytes).toFixed(1)} times`, "The win: no quantum hardware, no distance limit"]), { x: 6.9, y: 1.7, w: 2.8, h: 3, fontFace: FONT, fontSize: 15, color: INK, valign: "top", margin: 0, isTextBox: true });

// 11 tool
s = base("The tool: keygen, hide, extract", "Live demo order: keygen, hide, extract, then the wrong-key failure. Show the Benchmark tab last. Say that the key exchange is a small share of latency because embedding dominates.", "CLI and GUI on Windows; three modes");
s.addImage({ path: path.join(FIG, "gui_four_tabs.png"), x: 2.8, y: 1.4, w: 4.4, h: 3.9 });

// 12 conclusion, 13 limitations, 14 thanks
s = base("Conclusion", "Four sentences: it works, it is fast enough, it is lossless on WAV, and it is honest about bytes.", "From final_results.xlsx");
s.addText(bullets([`ML-KEM-768 key exchange ${k768.total_ms.toFixed(3)} ms (liboqs)`, `Key exchange is ${rng(rho("PQC (ML-KEM-768"))} % of the pipeline time`, "Extraction is lossless (BER 0) on WAV", "PQC sends about 3.5 times the BB84 classical bytes", "No quantum hardware, no distance limit, software deployment"]), { x: 0.5, y: 1.5, w: 9, h: 3.4, fontFace: FONT, fontSize: 20, color: INK, valign: "top", margin: 0, isTextBox: true });
s = base("Limitations", "Say these before the examiners do.", "Reported as measured");
s.addText(bullets(["One Windows laptop; no Linux or embedded test", "MP3, resampling and trimming destroy the hidden data", "Fixed plaintext magic in the header: detectable by design", "Key exchange alone does not authenticate the receiver", "Pure-Python ML-KEM is not constant-time; key wiping is best effort", "BB84 is a simulation, not quantum security"]), { x: 0.5, y: 1.5, w: 9, h: 3.6, fontFace: FONT, fontSize: 19, color: INK, valign: "top", margin: 0, isTextBox: true });
s = pres.addSlide(); s.background = { color: B };
s.addText("Questions?", { x: 0.7, y: 2.1, w: 8.6, h: 1, fontFace: FONT, fontSize: 40, bold: true, color: "FFFFFF", margin: 0, isTextBox: true });
s.addNotes("Hand over to the examiners. Be ready for: why PQC sends more bytes; why key exchange is a small share; what B_QKD means; what liboqs adds.");

pres.writeFile({ fileName: OUT }).then(() => console.log("written", OUT));
