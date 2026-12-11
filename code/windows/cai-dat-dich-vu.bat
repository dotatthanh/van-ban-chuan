@echo off
rem Chuot phai -> Run as administrator. Can nssm.exe nam cung thu muc.
setlocal
cd /d "%~dp0"
set PORT=8000
set NAME=MiAnLien
set BACKUP_DIR=%~dp0sao-luu

net session >nul 2>&1 || (echo Hay chay bang quyen Administrator. & pause & exit /b 1)
if not exist nssm.exe (echo Thieu nssm.exe trong thu muc nay. & pause & exit /b 1)
if not exist mi-an-lien.exe (echo Thieu mi-an-lien.exe trong thu muc nay. & pause & exit /b 1)
if not exist data mkdir data
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

nssm install %NAME% "%~dp0mi-an-lien.exe" --port %PORT% || (echo Khong cai duoc dich vu. & pause & exit /b 1)
nssm set %NAME% AppDirectory "%~dp0."
nssm set %NAME% DisplayName "Van ban chuan - soan van ban theo mau"
nssm set %NAME% Start SERVICE_AUTO_START
nssm set %NAME% AppStdout "%~dp0data\server.log"
nssm set %NAME% AppStderr "%~dp0data\server.log"
nssm set %NAME% AppRotateFiles 1
nssm set %NAME% AppRotateOnline 1
nssm set %NAME% AppRotateBytes 5000000
rem Chay bang tai khoan LocalService (quyen thap), chi duoc ghi vao thu muc data.
icacls data /grant "*S-1-5-19:(OI)(CI)M" >nul
icacls "%BACKUP_DIR%" /grant "*S-1-5-19:(OI)(CI)M" >nul
nssm set %NAME% ObjectName "NT AUTHORITY\LocalService"

netsh advfirewall firewall add rule name="%NAME%" dir=in action=allow protocol=TCP localport=%PORT% profile=domain,private
schtasks /create /f /tn "%NAME% sao luu" /sc daily /st 11:30 /ru "NT AUTHORITY\LocalService" /tr "\"%~dp0sao-luu.bat\" \"%BACKUP_DIR%\""
nssm start %NAME%

echo.
echo Da cai dat. Mo http://localhost:%PORT%/admin, dang nhap admin / admin roi doi mat khau ngay.
echo Cac may khac mo http://DIA-CHI-IP-MAY-CHU:%PORT%
pause
