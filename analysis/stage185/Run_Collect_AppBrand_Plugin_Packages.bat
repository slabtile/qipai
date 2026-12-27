@echo off
setlocal
cd /d "%~dp0"
echo Stage185: collect only 3 commLib and 67 firstParty wxapkg packages using root streaming.
set /p INV=Enter full path to Targeted_File_Inventory.csv: 
if "%INV%"=="" (echo Inventory path is required.& pause & exit /b 1)
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -NoExit -File "%~dp0Collect_AppBrand_Plugin_Packages.ps1" -InventoryPath "%INV%"
