"""
gui_tabs.py - adds the real Keygen, Hide and Extract tabs (container v2, gui_real.py) to a notebook.

pqc_stego_benchmark.py calls build_tabs(root, notebook=nb). Run on its own:   python code\\gui_tabs.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def build_tabs(parent, notebook=None):
    import gui_real

    panel = gui_real.Embedded(parent, notebook)
    return notebook if notebook is not None else panel


def main():
    import gui_real

    gui_real.App().mainloop()


if __name__ == "__main__":
    main()
