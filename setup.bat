@echo off
cd /d "%~dp0"
python -m venv .venv || goto :error
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt || goto :error
if not exist .env copy .env.example .env >nul
python -m src.check_llm
python -m src.ingest || goto :error
echo.
echo Setup finished. If you use a cloud key, make sure it is pasted in the .env file. Then run run.bat
pause
exit /b 0
:error
echo Setup failed. Copy the error above and send it for help.
pause
exit /b 1
