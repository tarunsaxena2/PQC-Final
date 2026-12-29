Read-only results dashboard (Stretch task V7-11). Needs streamlit and plotly (not in requirements.txt: see requirements_dashboard.txt).
    pip install -r requirements_dashboard.txt
    streamlit run dashboard\app.py
If streamlit or plotly has no wheel for your Python 3.14.x, skip the dashboard; nothing else depends on it.


## Live hide / extract dashboard

    streamlit run dashboard\stego_app.py

See the README.md in the project root.


### Pages (stego_app.py): one final dashboard
| Page | What it shows |
|---|---|
| Overview | Every function of the project and what works on this computer |
| System | Python, liboqs and liboqs-python versions, every ML-KEM back-end (headline or not), live ML-KEM test, ML-DSA-65 test, packages, result files |
| Hide | Two views on one page, both with a choice of ML-KEM technique (liboqs, OpenSSL, pure Python). Full tool: ML-KEM-512/768/1024, hybrid modes, ML-DSA-65 signature with pinned sender, Reed-Solomon ECC, separate ciphertext file, capacity panel, quality numbers, attack tests with exit codes. Key trace: every key step shown, feeds Decrypt and measure |
| Decrypt and measure | Decrypt (v1), parameters, steganalysis and signature check, PDF report |
| Compare 3 audios | 19 computed parameters per pair, 4 charts, CSV and PDF |
| Results | E1 key exchange, E2 pipeline (container v1), E8 container v2, tool-layer E5/E7/E9/E11, reference layer (kept apart), sources and claims register |
| Status and docs | Release readiness table (runs scripts/readiness_v2.py) and the Week 5 documents |

Test: `python -m pytest tests\test_dashboard_compare.py tests\test_dashboard_pages.py tests\test_dashboard_final.py -q`
