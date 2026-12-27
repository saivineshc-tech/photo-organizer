@echo off
title Photo Organizer - close this window to stop it
rem Double-click to open Photo Organizer. The first time, it sets itself up.
cd /d "%~dp0"
set PYTHONUTF8=1
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
if not defined PORT set PORT=8765
curl -s -o NUL http://127.0.0.1:%PORT%/api/state && (start "" http://127.0.0.1:%PORT%/ & exit /b)
if exist ".venv\ready" goto run
set "PY="
py -3 --version >nul 2>&1 && set "PY=py -3"
if not defined PY (python --version >nul 2>&1 && set "PY=python")
if not defined PY (
  echo Python is missing. Install it from https://www.python.org/downloads/ and open this file again.
  pause
  exit /b 1
)
echo Setting up Photo Organizer. This happens once and takes a few minutes.
%PY% -m venv .venv || goto failed
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt || goto failed
echo ok> ".venv\ready"
rem Put an icon on the Desktop, unless a working one is already there.
set "PO_DIR=%~dp0"
powershell -NoProfile -Command "$s = New-Object -ComObject WScript.Shell; $f = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Photo Organizer.lnk'; if (-not (Test-Path -LiteralPath $f) -or -not (Test-Path -LiteralPath $s.CreateShortcut($f).TargetPath)) { $l = $s.CreateShortcut($f); $l.TargetPath = $env:PO_DIR + 'Photo Organizer.cmd'; $l.WorkingDirectory = $env:PO_DIR; $l.IconLocation = $env:PO_DIR + 'dashboard\icon.ico'; $l.Description = 'Sort your photos into folders'; $l.Save() }" >nul 2>&1
if errorlevel 1 echo Note: the Desktop icon could not be made. Open this file to start Photo Organizer.
:run
where claude >nul 2>&1 || echo Note: Claude Code was not found. Sorting needs it: https://claude.com/claude-code
where ffmpeg >nul 2>&1 || echo Note: ffmpeg is not installed, so videos get grey previews.
if /i "%~1"=="--setup" exit /b 0
echo Photo Organizer is running. Keep this window open while you use it.
start "" /min cmd /c "ping -n 3 127.0.0.1 >nul & start http://127.0.0.1:%PORT%/"
".venv\Scripts\python.exe" scripts\server.py
echo.
echo Photo Organizer stopped.
pause
exit /b
:failed
echo.
echo Setup did not finish. Check your internet connection and open this file again.
pause
exit /b 1
