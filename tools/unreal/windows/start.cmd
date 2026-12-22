@echo off
rem Builds, films and measures day and night. Close this window, or put a file called stop next to this one, to end it.
cd /d "%~dp0"
title Factory fighter
set "GIT_TERMINAL_PROMPT=0"
set "PATH=%PATH%;%USERPROFILE%\.cargo\bin;%ProgramFiles%\Git\cmd"
if exist stop del stop
set /p ENGINE=<engine.txt
set /p LIMIT=<limit.txt
:again
rem This program itself is always the newest one of main.
git -C tool fetch --quiet origin main && git -C tool checkout --quiet --force --detach FETCH_HEAD
python\Scripts\python.exe tool\tools\unreal\watch.py "--work=%CD%" "--engine=%ENGINE%" "--limit-gb=%LIMIT%"
if %ERRORLEVEL% EQU 3 goto done
if %ERRORLEVEL% EQU 0 goto again
echo Something went wrong, see above. Trying again in five minutes.
ping -n 301 127.0.0.1 >nul
if not exist stop goto again
:done
echo Stopped. Double-click start.cmd to go on.
ping -n 11 127.0.0.1 >nul
