@echo off
chcp 65001 >nul
cd /d "%~dp0"
python -m PyInstaller --noconfirm --clean --onedir --windowed --name BibleReader ^
  --icon assets\icon-bible.ico --add-data "assets;assets" ^
  main.py || exit /b 1

rem Файлы Qt, которые приложению не нужны
set "Q=dist\BibleReader\_internal\PySide6"
rem Qt-модули и плагины, которые приложению не нужны
del /q "%Q%\Qt6OpenGL.dll" "%Q%\Qt6Network.dll" "%Q%\Qt6Pdf.dll" "%Q%\Qt6Qml.dll" "%Q%\Qt6QmlMeta.dll" "%Q%\Qt6QmlModels.dll" "%Q%\Qt6QmlWorkerScript.dll" "%Q%\Qt6Quick.dll" "%Q%\Qt6VirtualKeyboard.dll" "%Q%\QtNetwork.pyd" "%Q%\opengl32sw.dll" 2>nul
del /q "%Q%\plugins\platforms\qdirect2d.dll" "%Q%\plugins\platforms\qminimal.dll" "%Q%\plugins\platforms\qoffscreen.dll" 2>nul
for %%F in (qpdf qtiff qtga qwbmp qicns) do del /q "%Q%\plugins\imageformats\%%F.dll" 2>nul
for %%D in (generic networkinformation platforminputcontexts tls) do rmdir /s /q "%Q%\plugins\%%D" 2>nul
rmdir /s /q "%Q%\translations" 2>nul

if exist data robocopy data dist\BibleReader\data /e /nfl /ndl /njh /njs >nul
echo Готово: dist\BibleReader
