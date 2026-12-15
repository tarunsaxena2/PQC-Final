# Figure style guide (Week 3 Day 1, Tarun)

One look for every figure in the report. Charts come from final_results.xlsx (never typed by hand).

| Item | Rule |
|---|---|
| Size | 6.5 x 3.6 in for single charts, 6.5 x 5 in for 2x2 panels, saved at 300 dpi PNG |
| Font | Times New Roman 10 pt in report body; DejaVu Sans if Times is missing; axis labels 10 pt, ticks 9 pt, legend 9 pt |
| Axis labels | Quantity + unit: "Key exchange time (ms)", "Wire bytes (B)", "Payload (KiB)" |
| Colours (also readable in black and white) | QKD-sim: grey #555555, solid, marker o. PQC-768: blue #1f5fa8, solid, marker s. PQC-1024: orange #d9731a, dashed, marker ^. Hybrid: green #2e8b57, dash-dot, marker D |
| Back-end labels | liboqs = headline (solid). pure-Python and OpenSSL = lighter, labelled "validation only" / "not headline" |
| Error bars | mean +- sd (population sd, same as the code); say so in the caption |
| Grid | light grey, horizontal only |
| Captions | "Figure 6.x: what is plotted (scheme, trials N, machine, back-end)". Caption below, table title above |
| Source line | Under every chart: "Source: final_results.xlsx, sheet Pipeline" |
| Numbers | ms with 2 or 3 decimals, bytes as integers with thousands separator in text (2,272 B), percentages with 1 decimal |
| Forbidden | 3D charts, default Excel colours, a simulation drawn or worded as "quantum security" |
| Rebuild | Week 4 Day 1: redraw every figure from the frozen workbook, never reuse an older PNG |
