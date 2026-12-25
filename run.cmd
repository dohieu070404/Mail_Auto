@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" goto setup
"%PY%" -c "import sys, sqlite3, tkinter, openpyxl, defusedxml, et_xmlfile, playwright.sync_api; from importlib.metadata import version; sys.exit(0 if sys.version_info[:2]==(3,12) and sys.maxsize>2**32 and openpyxl.__version__=='3.1.5' and defusedxml.__version__=='0.7.1' and et_xmlfile.__version__=='2.0.0' and version('playwright')=='1.58.0' else 1)" >nul 2>&1
if not errorlevel 1 goto start
:setup
call setup.cmd || goto fail
:start
"%PY%" main.py || goto fail
popd
exit /b 0
:fail
echo Could not start MailDesk.
popd
pause
exit /b 1
