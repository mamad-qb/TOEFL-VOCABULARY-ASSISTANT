@echo off
echo Installing PyInstaller...
pip install pyinstaller openpyxl

echo Building Lexio.exe...
pyinstaller --noconfirm ^
  --onefile ^
  --windowed ^
  --name "Lexio" ^
  --icon "lexio.ico" ^
  --add-data "dict\dictionary.db;dict" ^
  --add-data "games\wordbank.json;games" ^
  --hidden-import "tkinter" ^
  --hidden-import "tkinter.font" ^
  gui.py

echo.
echo Done!  Send this file to your friends:
echo   dist\Lexio.exe
pause
