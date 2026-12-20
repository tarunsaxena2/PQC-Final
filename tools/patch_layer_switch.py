import re
from pathlib import Path
p = Path("tools/e_common.py")
t = p.read_text(encoding="utf-8")
if "LAYER_SEL" not in t:
    pat = re.compile(r'from audio_v2_ref import \(.*?\)\nLAYER = "[^"]*"', re.S)
    assert pat.search(t), "import block not found"
    new = '''import os
if os.environ.get("LAYER_SEL") == "tool":
    from layer_tool import (AudioFormatError, CapacityError, HeaderError, N, BAND_LO, BPF,
                            STEP, capacity_bytes, embed, extract)
    LAYER = "TOOL audio layer (code/audio_layer/audio_v2.py) via tools/layer_tool.py; stand-in header bytes, ECC off"
else:
    from audio_v2_ref import (AudioFormatError, CapacityError, HeaderError, N, BAND_LO, BPF,
                              STEP, capacity_bytes, embed, extract)
    LAYER = "reference audio layer (audio_v2_ref.py), NOT the ported real layer"'''
    t = pat.sub(lambda m: new, t, count=1)
    t = t.replace('RESULTS = ROOT / "results" / "v2"',
                  'RESULTS = ROOT / "results" / ("v2_tool" if os.environ.get("LAYER_SEL") == "tool" else "v2")')
    p.write_text(t, encoding="utf-8")
print("patched")
