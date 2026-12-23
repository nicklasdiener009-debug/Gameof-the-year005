@echo off
rem Double-click in the evening: the free model writes tests until morning. Close the window to end it.
rem Stops the build station meanwhile and starts it again afterwards.
cd /d "%~dp0"
title Factory fighter, night worker
set "GIT_TERMINAL_PROMPT=0"
set "PATH=%PATH%;%USERPROFILE%\.cargo\bin;%ProgramFiles%\Git\cmd;%ProgramFiles%\GitHub CLI"
git -C ai\tool fetch --quiet origin main && git -C ai\tool checkout --quiet --force --detach FETCH_HEAD
ai\python\Scripts\python.exe ai\tool\tools\local-ai\night.py "--work=%CD%" --until 07:00
set RESULT=%ERRORLEVEL%
if %RESULT% EQU 10 if exist start.cmd start "" /min start.cmd
if %RESULT% EQU 1 pause
