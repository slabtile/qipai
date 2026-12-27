@echo off
setlocal
cd /d "%~dp0"
echo [Stage178 launcher] Script: "%~dp0Collect_DDZ_WeChat_Targeted_Files.ps1"
echo [Stage178 launcher] If the next window does not show "[Stage178 v2.1] Patched collector loaded", you are running an old copy.
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -NoExit -File "%~dp0Collect_DDZ_WeChat_Targeted_Files.ps1"
