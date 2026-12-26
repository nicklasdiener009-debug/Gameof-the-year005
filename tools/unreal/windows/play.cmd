@echo off
rem Stops the building and starts the game. Double-click start.cmd afterwards to go on building.
cd /d "%~dp0"
title Factory fighter - play
set "PATH=%PATH%;%USERPROFILE%\.cargo\bin;%ProgramFiles%\Git\cmd"
python\Scripts\python.exe tool\tools\unreal\play.py "--work=%CD%"
if %ERRORLEVEL% NEQ 0 pause
