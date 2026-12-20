@echo off
setlocal
"%~dp0python\python.exe" -I -B -m project_maya.pilot_entry --synthetic-pilot --data-dir "%LOCALAPPDATA%\MayaResetPilot\synthetic-v1" %*
set "MAYA_PILOT_EXIT=%ERRORLEVEL%"
echo.
echo Pilot exit code: %MAYA_PILOT_EXIT%
exit /b %MAYA_PILOT_EXIT%
