@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
py -3.12-64 -c "import tkinter, sqlite3" >nul 2>&1
if errorlevel 1 goto fallback
py -3.12-64 -m venv .venv || goto fail
goto check
:fallback
python -c "import sys, tkinter, sqlite3; sys.exit(0 if sys.version_info[:2]==(3,12) and sys.maxsize>2**32 else 1)" || goto fail
python -m venv .venv || goto fail
:check
"%PY%" -c "import sys, tkinter, sqlite3; sys.exit(0 if sys.version_info[:2]==(3,12) and sys.maxsize>2**32 else 1)" || goto fail
"%PY%" -m pip install --disable-pip-version-check -r requirements.txt || goto fail
"%PY%" -m pip check || goto fail
popd
exit /b 0
:fail
echo Setup failed. Check Python 3.12 x64, Tcl/Tk, network and write permissions.
echo If .venv is incompatible, rename it and run setup.cmd again.
popd
exit /b 1
