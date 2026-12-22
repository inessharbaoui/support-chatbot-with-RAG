@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat
streamlit run tools/dashboard.py --server.address localhost --server.port 8502
pause
