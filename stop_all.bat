@echo off
echo Stopping XiaoZhi services...

powershell -Command "Get-CimInstance Win32_Process -Filter \"name='python.exe'\" | Where-Object {$_.CommandLine -like '*mcp_pipe*' -or $_.CommandLine -like '*pc_mcp_server*' -or $_.CommandLine -like '*chat_web*'} | ForEach-Object {Stop-Process -Id $_.ProcessId -Force; Write-Host 'Stopped PID' $_.ProcessId}" 2>nul

echo Done.
timeout /t 2 /nobreak >nul
exit
