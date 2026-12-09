@echo off
call "%~dp0_host-python.cmd"
if not defined KAI_PY exit /b 1
"%KAI_PY%" "%~dp0\..\memory\_entry.py" %*
