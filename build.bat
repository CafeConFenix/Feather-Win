@echo off
cd /d "%~dp0"
echo === FeatherWin build ===
py -m pip install --upgrade pyinstaller pillow || goto :err
py assets\make_icon.py || goto :err
py -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin --name FeatherWin --icon assets\icon.ico --add-data "assets;assets" run.py || goto :err
set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if not exist "%ISCC%" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" ("%ISCC%" installer\featherwin.iss || goto :err) else echo Inno Setup 6 not found: only dist\FeatherWin.exe was built (that file is already portable).
echo === DONE: see the dist folder ===
pause & exit /b 0
:err
echo BUILD FAILED
pause & exit /b 1
