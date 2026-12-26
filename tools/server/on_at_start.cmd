@echo off
rem Run as administrator: the server starts with this computer, before anybody signs in.
rem not_at_start.cmd undoes it.
net session >nul 2>&1
if errorlevel 1 (
  echo Please right-click this file and choose "Run as administrator".
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0on_at_start.ps1"
pause
