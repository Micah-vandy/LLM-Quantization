@echo off
setlocal
cd /d "%~dp0" || goto failed
echo Setting up a local Python environment for the Qwen speed study...
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r experiments\speed\requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -u experiments\speed\windows_run.py
if errorlevel 1 goto failed
echo Finished. Your results ZIP is in the same folder as RUN-ME.cmd.
pause
exit /b 0
:failed
echo The benchmark stopped. Copy the error above into the chat.
pause
exit /b 1
