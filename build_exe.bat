@echo off
setlocal
cd /d "%~dp0"

REM Aufraeumen alte Builds
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build

REM PyInstaller Builds
for %%F in (
    MURZXBackPic.py
    MURZXSpeed.py
    MURZXHarddisk.py
    MURZXWeather.py
    MURZXConfigurator.py
) do (
    echo Baue %%F ...
    python -m PyInstaller --onefile --hidden-import=requests --hidden-import=tkinter --hidden-import=ctypes "%%F"
)

REM Erforderliche Dateien kopieren
if exist MURZXconfig.json (
    copy MURZXconfig.json dist\
    echo MURZXconfig.json kopiert
) else (
    echo FEHLER: MURZXconfig.json nicht gefunden!
)

REM Bilder kopieren
for %%I in (*.png *.jpg *.jpeg *.bmp *.gif) do (
    copy "%%I" dist\
)

echo.
echo Build abgeschlossen. Die EXE-Dateien befinden sich im "dist"-Ordner.
echo Stelle sicher, dass MURZXconfig.json und die Bilder im dist-Ordner liegen.
pause
endlocal
