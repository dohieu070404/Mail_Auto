@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
call setup.cmd || goto fail
set "PY=.venv\Scripts\python.exe"
"%PY%" -m pip install --disable-pip-version-check -r requirements-build.txt || goto fail
"%PY%" -m pip check || goto fail
"%PY%" -m unittest discover -s tests -v || goto fail
"%PY%" -m PyInstaller --clean --noconfirm --onefile --windowed --name MailDesk main.py || goto fail
if not exist "dist\MailDesk.exe" goto fail
copy /Y "dist\MailDesk.exe" "MailDesk.exe" >nul || goto fail
echo Built MailDesk.exe and dist\MailDesk.exe
popd
exit /b 0
:fail
echo Build failed. Check the messages above and close any running copy of MailDesk.exe.
popd
exit /b 1
