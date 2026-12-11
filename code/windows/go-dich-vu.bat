@echo off
rem Go dich vu (giu nguyen thu muc data va sao-luu). Chay bang quyen Administrator.
cd /d "%~dp0"
net session >nul 2>&1 || (echo Hay chay bang quyen Administrator. & pause & exit /b 1)
nssm stop MiAnLien
nssm remove MiAnLien confirm
netsh advfirewall firewall delete rule name="MiAnLien"
schtasks /delete /f /tn "MiAnLien sao luu"
pause
