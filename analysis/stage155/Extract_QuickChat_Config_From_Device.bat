@echo off
setlocal EnableExtensions
set "OUT=%~dp0QuickChat_Config_Extract"
set "ROOT=/storage/emulated/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles/f285624141385ff6b6ffeb55271412c9"
if not exist "%OUT%" mkdir "%OUT%"

echo [1/5] Checking ADB connection...
adb get-state
if errorlevel 1 (
  echo ERROR: No authorized ADB device. Enable USB debugging and authorize this PC.
  exit /b 1
)

echo [2/5] Checking cached config files...
adb shell "ls -l '%ROOT%/cfg_mina/cfgs/QuickChatVoiceCfg.pbbin.mina' '%ROOT%/cfg3d/UIGameDecorationCfg3D.pbbin.app3d' '%ROOT%/cfg3d/UIGameDecorationCfg3D.pbbin.app3d.md5'"

echo [3/5] Pulling QuickChatVoiceCfg...
adb pull "%ROOT%/cfg_mina/cfgs/QuickChatVoiceCfg.pbbin.mina" "%OUT%\"
if errorlevel 1 echo WARNING: QuickChatVoiceCfg pull failed; verify the cache directory.

echo [4/5] Pulling UIGameDecorationCfg3D and checksum...
adb pull "%ROOT%/cfg3d/UIGameDecorationCfg3D.pbbin.app3d" "%OUT%\"
adb pull "%ROOT%/cfg3d/UIGameDecorationCfg3D.pbbin.app3d.md5" "%OUT%\"
adb pull "%ROOT%/cfg_mina/cfgs/QuickChatVoiceCfg.pbbin.mina.md5" "%OUT%\"

echo [5/5] Local file hashes...
for %%F in ("%OUT%\QuickChatVoiceCfg.pbbin.mina" "%OUT%\UIGameDecorationCfg3D.pbbin.app3d" "%OUT%\UIGameDecorationCfg3D.pbbin.app3d.md5") do (
  if exist "%%~F" (
    echo.
    echo ==== %%~nxF ====
    certutil -hashfile "%%~F" MD5
    certutil -hashfile "%%~F" SHA256
  )
)
echo.
echo Extraction finished. Upload the files in:
echo %OUT%
pause
