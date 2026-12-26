@echo off
rem Starts the server in this folder. README.txt says the rest.
cd /d "%~dp0"
ff-server.exe keep . %*
if errorlevel 1 pause
