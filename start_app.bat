@echo off
setlocal enabledelayedexpansion

echo Starting Website Uptime Monitor...

pushd "%~dp0" >nul

where python >nul 2>nul
if errorlevel 1 (
    echo Python interpreter not found. Install Python 3 and add it to PATH.
    popd
    exit /b 1
)

if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo Failed to create virtual environment.
        popd
        exit /b 1
    )
)

if exist "venv\Scripts\activate.bat" (
    call "venv\Scripts\activate.bat"
) else (
    echo Could not locate the virtual environment activation script.
    popd
    exit /b 1
)

echo Installing dependencies...
python -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo Failed to install dependencies.
    popd
    exit /b 1
)

if not defined FLASK_APP (
    set "FLASK_APP=app:app"
)
if not defined FLASK_RUN_HOST (
    set "FLASK_RUN_HOST=127.0.0.1"
)
if not defined FLASK_RUN_PORT (
    set "FLASK_RUN_PORT=5000"
)

set "APP_URL=http://%FLASK_RUN_HOST%:%FLASK_RUN_PORT%"

echo Launching server at %APP_URL% ...
start "Website Uptime Monitor" cmd /c "python -m flask run"
if errorlevel 1 (
    echo Failed to launch the Flask server.
    popd
    exit /b 1
)

call :wait_for_server "%FLASK_RUN_HOST%" "%FLASK_RUN_PORT%"
start "" "%APP_URL%"

echo.
echo The application is running in a separate window.
echo Close that window or press Ctrl+C there to stop the server.
echo.

popd
pause
exit /b 0

:wait_for_server
set "host=%~1"
set "port=%~2"
for /l %%I in (1,1,20) do (
    >nul 2>nul powershell -Command "try { $client = New-Object Net.Sockets.TcpClient('%host%', %port%); $client.Close(); exit 0 } catch { exit 1 }"
    if not errorlevel 1 (
        goto :eof
    )
    timeout /t 1 /nobreak >nul
)
echo Warning: Could not verify that the server started. If your browser does not open the app automatically, navigate to %APP_URL%.
goto :eof
