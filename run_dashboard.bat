@echo off
REM Run from the project root with the venv active.
pip install -r requirements.txt -r requirements_dashboard.txt
streamlit run dashboard\stego_app.py
