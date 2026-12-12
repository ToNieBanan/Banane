@echo off
REM Budowanie Banane.exe i Banane-Setup.exe na Windows
pip install PySide6 pyinstaller pillow
pyinstaller --onefile --windowed --name Banane --icon banane.ico --add-data "logo-banane.png;." --add-data "icon.png;." --collect-all PySide6 banane.py
pyinstaller --onefile --windowed --name Banane-Setup --icon banane.ico banane_setup.py
echo Gotowe: dist\Banane.exe i dist\Banane-Setup.exe
pause
