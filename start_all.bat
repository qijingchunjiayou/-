@echo off
title XiaoZhi AI - Starting...

set "SCRIPT_DIR=%~dp0"

echo.
echo  ==============================================
echo    XiaoZhi AI PC MCP Agent
echo  ==============================================
echo.

echo [1/4] Checking Python...
python --version >nul 2>&1
if errorlevel 1 (
    echo   [ERROR] Python not found
    pause
    exit /b 1
)

echo [2/4] Checking dependencies...
python -c "import mcp.server.fastmcp; import websockets; import dotenv" >nul 2>&1
if errorlevel 1 (
    echo   Installing...
    python -m pip install -r "%SCRIPT_DIR%pc-agent\requirements.txt" -q
)

echo [3/4] Setting up browser CDP (for webpage reading)...
REM Check if port 9222 already open (browser already set up)
python -c "import urllib.request; urllib.request.urlopen('http://localhost:9222/json', timeout=2)" >nul 2>&1
if errorlevel 1 (
    echo   Browser debug port not open, restarting Edge...
    taskkill /F /IM msedge.exe >nul 2>&1
    taskkill /F /IM chrome.exe >nul 2>&1
    timeout /t 1 /nobreak >nul
    REM Find and launch Edge/Chrome with CDP
    if exist "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" (
        start "" "%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe" --remote-debugging-port=9222
    ) else if exist "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" (
        start "" "%ProgramFiles%\Microsoft\Edge\Application\msedge.exe" --remote-debugging-port=9222
    ) else if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" (
        start "" "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
    )
    echo   Waiting for browser CDP port...
    REM Wait up to 10 seconds for port to open
    for /l %%i in (1,1,20) do (
        python -c "import urllib.request; urllib.request.urlopen('http://localhost:9222/json', timeout=1)" >nul 2>&1 && goto :cdp_ok
        timeout /t 1 /nobreak >nul
    )
    :cdp_ok
    echo   Browser CDP ready.
) else (
    echo   Browser CDP already running.
)

echo [4/4] Launching services...
echo.
echo   MCP Agent + Chat Web starting...
echo   Chat page: http://localhost:9000
echo   Double-click stop_all.bat to stop.
echo.
echo   This window will close in 3 seconds...
echo  ==============================================

REM Launch chat web server (minimized)
start "XiaoZhi Chat Web" /min /d "%SCRIPT_DIR%pc-agent" cmd /c "python chat_web.py --port 9000 && pause"

REM Launch MCP agent (minimized)
start "XiaoZhi MCP Agent" /min /d "%SCRIPT_DIR%pc-agent" cmd /c "python mcp_pipe.py pc_mcp_server.py && pause"

timeout /t 3 /nobreak >nul
exit
