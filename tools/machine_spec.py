"""Machine spec sheet and pre-flight check (Week 3 Day 1).

    python tools/machine_spec.py --machine vaibhav-laptop
Writes results/vaibhav/machine_spec_<machine>.json and notes/vaibhav/week3/machine_spec_sheet.md.
This is separate from Tarun's collect_machine_spec.py; run both and compare.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from key_layer import benchlib as B  # noqa: E402

MANUAL = ["Plug in the charger (no battery power).",
          "Set the Windows power plan to High performance (Control Panel > Power Options).",
          "Close browsers, chat apps, editors and anything else running.",
          "Pause Windows Update (Settings > Windows Update > Pause for 1 week).",
          "Pause Defender scans: Windows Security > Virus & threat protection > Manage settings > Real-time protection off for the window; turn it back on afterwards.",
          "Do not touch the laptop while a run is going; do not run E1, E2 and E4 at the same time."]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--machine", default=None)
    args = ap.parse_args()
    meta = B.collect_meta("n/a")
    warns = B.preflight()
    machine = B.machine_label(args.machine)
    B.write_json(ROOT / "results" / "vaibhav" / f"machine_spec_{machine}.json", {"meta": meta, "preflight_warnings": warns})
    rows = [f"| {k} | {meta[k]} |" for k in B.META_KEYS if k in meta]
    text = ["# Machine spec sheet (Vaibhav, timing machine candidate)", "", "| Item | Value |", "|---|---|", *rows, "",
            "## Pre-flight check", *( [f"- WARNING: {w}" for w in warns] or ["- clean"] ), "",
            "## Manual steps before a timing window", *[f"- [ ] {m}" for m in MANUAL], ""]
    out = ROOT / "notes" / "vaibhav" / "week3" / "machine_spec_sheet.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text), encoding="utf-8")
    print("\n".join(text))
    print(f"\nSaved {out}")


if __name__ == "__main__":
    main()
