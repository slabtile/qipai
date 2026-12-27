@echo off
setlocal
cd /d "%~dp0"
echo Stage179 targeted AppBrand retry - only wxapkg and idx files listed in the prior inventory.
set /p INV=Enter full path to Targeted_File_Inventory.csv: 
if "%INV%"=="" (
  echo Inventory path is required.
  pause
  exit /b 1
)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -NoExit -File "%~dp0Retry_Missing_AppBrand_Pulls.ps1" -InventoryPath "%INV%"