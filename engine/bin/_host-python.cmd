@echo off
rem Resolve the system default interpreter (shared by engine\bin\*.cmd).
rem Red line: never run on the host agent's private runtime
rem (...\<AgentHome>\<Agent>\<ver>\runtime\python311), which is versioned, dies on host upgrade
rem and outranks the system python on PATH inside an agent session.
rem Order: KAI_PYTHON -> OS install location -> first non-private PATH candidate.
rem No setlocal on purpose: the caller must keep %KAI_PY%.
set "KAI_PY="
if not defined KAI_PYTHON goto :osinstall
if not exist "%KAI_PYTHON%" goto :osinstall
echo "%KAI_PYTHON%" | findstr /i /c:"Marvis" /c:"runtime\python" >nul && goto :osinstall
set "KAI_PY=%KAI_PYTHON%"
goto :eof

:osinstall
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "KAI_PY=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined KAI_PY goto :eof
if exist "C:\Python312\python.exe" set "KAI_PY=C:\Python312\python.exe"
if defined KAI_PY goto :eof
for /f "delims=" %%P in ('where python 2^>nul') do call :trycand "%%P"
if defined KAI_PY goto :eof
echo [kai] no system python found; set KAI_PYTHON to a system interpreter 1>&2
exit /b 1
goto :eof

:trycand
if defined KAI_PY goto :eof
echo "%~1" | findstr /i /c:"Marvis" /c:"runtime\python" >nul && goto :eof
set "KAI_PY=%~1"
goto :eof
