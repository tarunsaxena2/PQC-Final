@echo off
REM Performance helper. Run from cmd:   tools\perf_mode.bat high | normal | saver | status | quiet-on | quiet-off
REM   high      = High performance power plan (use before E1, E2, E4)
REM   normal    = Balanced (the Windows default)      saver = Power saver
REM   quiet-on  = stop Windows Update service and turn off Defender real-time protection (needs an ADMINISTRATOR window)
REM   quiet-off = undo quiet-on. ALWAYS run it after a timing window.
if /i "%1"=="high" goto high
if /i "%1"=="normal" goto normal
if /i "%1"=="saver" goto saver
if /i "%1"=="status" goto status
if /i "%1"=="quiet-on" goto quieton
if /i "%1"=="quiet-off" goto quietoff
echo Use: tools\perf_mode.bat high ^| normal ^| saver ^| status ^| quiet-on ^| quiet-off
goto end
:high
powercfg /setactive SCHEME_MIN >nul 2>&1
if errorlevel 1 (
  echo High performance plan not found, creating it...
  powercfg -duplicatescheme 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c
  powercfg /setactive SCHEME_MIN
)
goto status
:normal
powercfg /setactive SCHEME_BALANCED
goto status
:saver
powercfg /setactive SCHEME_MAX
goto status
:status
powercfg /getactivescheme
goto end
:quieton
net session >nul 2>&1
if errorlevel 1 (
  echo quiet-on needs an Administrator window: right-click Command Prompt, Run as administrator.
  goto end
)
net stop wuauserv
powershell -NoProfile -Command "Set-MpPreference -DisableRealtimeMonitoring $true"
echo If Defender stays on, Tamper Protection is blocking this: turn real-time protection off by hand
echo in Windows Security ^> Virus ^& threat protection ^> Manage settings. Remember to run quiet-off afterwards.
goto end
:quietoff
net session >nul 2>&1
if errorlevel 1 (
  echo quiet-off needs an Administrator window.
  goto end
)
powershell -NoProfile -Command "Set-MpPreference -DisableRealtimeMonitoring $false"
net start wuauserv
echo Defender real-time protection and Windows Update are back on.
:end
