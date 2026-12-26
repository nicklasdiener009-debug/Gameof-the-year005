@echo off
rem Run as administrator: stops the server, and it doesn't start with this computer any more.
net session >nul 2>&1
if errorlevel 1 (
  echo Please right-click this file and choose "Run as administrator".
  pause
  exit /b 1
)
schtasks /end /tn "Factory fighter server" >nul 2>&1
schtasks /delete /f /tn "Factory fighter server"
netsh advfirewall firewall delete rule name="Factory fighter server"
pause
