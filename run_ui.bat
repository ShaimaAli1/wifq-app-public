@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ═════════════════════════════════════════════════
echo   منصة وفق - Wifq
echo ═════════════════════════════════════════════════
echo.
echo Starting Streamlit...
echo To stop: Ctrl+C
echo.
streamlit run src\ui\app.py
pause
