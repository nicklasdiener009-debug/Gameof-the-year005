@echo off
rem Run as administrator: the server starts with this computer, before anybody signs in.
rem on_at_start.cmd off: not any more.
net session >nul 2>&1
if errorlevel 1 (
  echo Please right-click this file and choose "Run as administrator".
  pause
  exit /b 1
)
if "%~1"=="off" (
  schtasks /end /tn "Factory fighter server" >nul 2>&1
  schtasks /delete /f /tn "Factory fighter server"
  netsh advfirewall firewall delete rule name="Factory fighter server"
  exit /b 0
)
rem Only for this program, and only in networks that are marked as private.
netsh advfirewall firewall delete rule name="Factory fighter server" >nul 2>&1
netsh advfirewall firewall add rule name="Factory fighter server" dir=in action=allow protocol=udp program="%~dp0ff-server.exe" profile=private
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0on_at_start.ps1"
pause
