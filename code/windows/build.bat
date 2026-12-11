@echo off
rem Dong goi thanh dist\mi-an-lien\ (chay tren Windows co cai Python 3.12, can Internet luc dong goi).
cd /d "%~dp0\.."
py -3.12 -m venv .venv-build || goto :error
.venv-build\Scripts\python -m pip install -r requirements-dev.txt || goto :error
.venv-build\Scripts\pyinstaller --noconfirm --onedir --name mi-an-lien ^
  --add-data "app\templates;app\templates" --add-data "app\static;app\static" ^
  --collect-data docx --collect-data docxtpl --collect-submodules uvicorn run.py || goto :error
copy /y windows\cai-dat-dich-vu.bat dist\mi-an-lien\ >nul
copy /y windows\go-dich-vu.bat dist\mi-an-lien\ >nul
copy /y windows\sao-luu.bat dist\mi-an-lien\ >nul
echo.
echo Xong. Chep ca thu muc dist\mi-an-lien sang may chu (vi du C:\MiAnLien).
echo Nho chep them nssm.exe vao cung thu muc.
exit /b 0
:error
echo Dong goi THAT BAI.
exit /b 1
