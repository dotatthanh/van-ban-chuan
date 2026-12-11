@echo off
rem Cach dung: sao-luu.bat [thu_muc_dich]   (mac dinh: .\sao-luu)
cd /d "%~dp0"
set DEST=%~1
if "%DEST%"=="" set DEST=%~dp0sao-luu
mi-an-lien.exe --backup "%DEST%"
