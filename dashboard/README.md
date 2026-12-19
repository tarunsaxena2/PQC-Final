Read-only results dashboard (Stretch task V7-11). Needs streamlit and plotly (not in requirements.txt: see requirements_dashboard.txt).
    pip install -r requirements_dashboard.txt
    streamlit run dashboard\app.py
If streamlit or plotly has no wheel for your Python 3.14.x, skip the dashboard; nothing else depends on it.


## Live hide / extract dashboard

    streamlit run dashboard\stego_app.py

See START_HERE.md.


### Pages (stego_app.py)
| Page | What it shows |
|---|---|
| Overview | Every function of the project and what works on this computer (back-ends, ML-DSA-65) |
| Hide | Hide a text or file, keys, sign, quality numbers |
| Decrypt and measure | Decrypt, parameters, steganalysis and signature check, PDF report |
| Compare 3 audios | 1 original, 2 stego, 3 audio after extraction: 19 computed parameters for each pair, 4 charts, CSV and PDF |

Test: `python -m pytest tests\test_dashboard_compare.py tests\test_dashboard_pages.py -q`
