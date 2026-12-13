# 5.7 Command line and GUI

**CLI** (python code\tool_cli_real.py): keygen, hide, extract, capacity, selftest, qkd-keyfile. Options: --level 512|768|1024, --mode pqc|hybrid-x25519|hybrid-qkdsim, --gcm, --backend auto|liboqs|openssl|pure-python. The passphrase for dk is asked with a hidden prompt (at least 8 characters). A wrong key, a wrong passphrase, a flipped bit or a missing QKD key file ends with a plain error and no output file.

**GUI** (python code\gui_real.py): four Tkinter tabs. Keygen creates the receiver key pair, Hide and Extract run the facade with a mode selector and plain-language errors, Benchmark runs the experiments with a progress bar, live log, result tables and four-panel Matplotlib plots. The active ML-KEM back-end is shown in console, GUI and Excel, and a non-liboqs run is labelled "NOT the liboqs result". Screenshots (Benchmark, Keygen, Hide, Extract) are taken on Windows (code/gui_screenshots.py) and go to 5.7 or Appendix A.

T12 (GUI smoke test) and T13 (--selftest and --cli --quick exit 0) cover this layer.
