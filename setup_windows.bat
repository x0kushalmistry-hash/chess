@echo off
python -m venv .venv || (echo Python 3.12+ not found & exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
echo.
echo Setup complete. Optional: put stockfish.exe into the "engines" folder.
echo Start the game with run_windows.bat
