Read-only results dashboard (Stretch task V7-11). Needs streamlit and plotly (not in requirements.txt: see requirements_dashboard.txt).
    pip install -r requirements_dashboard.txt
    streamlit run dashboard\app.py
If streamlit or plotly has no wheel for your Python 3.14.x, skip the dashboard; nothing else depends on it.


## Live hide / extract dashboard

    streamlit run dashboard\stego_app.py

See START_HERE.md.
