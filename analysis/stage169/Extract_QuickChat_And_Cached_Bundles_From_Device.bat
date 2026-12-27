@echo off
setlocal EnableExtensions
set "ROOT=/storage/emulated/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles/f285624141385ff6b6ffeb55271412c9"
set "CACHE=%ROOT%/__GAME_FILE_CACHE/StreamingAssets/aa/MiniGame"
set "OUT=%~dp0Device_Cache_Extract"
if not exist "%OUT%" mkdir "%OUT%"
adb get-state
if errorlevel 1 (
  echo ERROR: Connect and authorize the Android device first.
  exit /b 1
)
echo Checking target split-chat bundles in the cache...
adb shell "find '%CACHE%' -type f -name 'sound_split_chat_*.bundle' -print"
echo Pulling QuickChat and dialect configuration files...
adb pull "%ROOT%/cfg_mina/cfgs/QuickChatVoiceCfg.pbbin.mina" "%OUT%\"
adb pull "%ROOT%/cfg3d/UIGameDecorationCfg3D.pbbin.app3d" "%OUT%\"
adb pull "%ROOT%/cfg3d/UIGameDecorationCfg3D.pbbin.app3d.md5" "%OUT%\"
echo Pulling 18 cached bundles listed in the device inventory...
adb pull "%CACHE%/playingdlc_sanguo_ui_result_group_assets_all_48d6b20cfe8f0ee6091152e2fd8fff76.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_babapai_scene_group_assets_all_9befd7f25eb3dba74111e84a85a81be5.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_hunao_effect_group_assets_all_9803112022e32774f91b1bf882054e32.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_shidianban_ui_group_assets_all_0c61ede44b03fe77c782e7492f0cfe7c.bundle" "%OUT%\"
adb pull "%CACHE%/operatingcommon_shader_character_8033fabirctwosidedopt_group_assets_all_c9edd33f455df1ea0e8ae45dcb33c91f.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_shengji_effect_group_assets_all_0c1ac1dcdfa4a90b03b06c9c1db43612.bundle" "%OUT%\"
adb pull "%CACHE%/operatingcommon_font_magpiefontmaterial_group_assets_all_5b6bdc0806a7bed5e42d5235f1180abf.bundle" "%OUT%\"
adb pull "%CACHE%/operatingcommon_effect_fx_bipaicardani_fx_default_elf_group_assets_all_bf50fdc7f810f27001d50fdbe4e0ca5e.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_bipai_ui_playing_group_assets_all_7fc9e89cebf563d6cb03c77a3d9472b9.bundle" "%OUT%\"
adb pull "%CACHE%/commonui_guide_group_assets_all_9fa45694e14095da3ff0dee5305138d7.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_shuanglongbean_effect_group_assets_all_20adf776ac682edc66a867cfe4b251e5.bundle" "%OUT%\"
adb pull "%CACHE%/operatingcommon_globalcommon_effect_texture_fire_group_assets_all_3260c957a09f9c4454e01a1951ea7106.bundle" "%OUT%\"
adb pull "%CACHE%/commonui_chat_group_assets_all_ef370d5115ee5369da7bb61ad1574993.bundle" "%OUT%\"
adb pull "%CACHE%/socialteam_commonuigroup_group_assets_all_f34cf516620af273e277ef7768b3c83c.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_common_scene_ingame3dhalfavatar_group_assets_all_e08c543ee4dab9587f729bbd30f26ae8.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_common_ui_resultshowallavatars_group_assets_all_dabd61a4d808d343ad9e88d34bfe21ee.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_gxfc_effect_playing_group_assets_all_32647fa9d84036e3ea1b54640c91f9ca.bundle" "%OUT%\"
adb pull "%CACHE%/playingdlc_gxfc_ui_enterroom_group_assets_all_8d90c5eea3833387640dbc4cfd8e4c67.bundle" "%OUT%\"
echo.
echo Pulling the four split-chat targets if present...
adb pull "%CACHE%/sound_split_chat_man_1_group_assets_all_53a2207be19bcf53c2cdd5467277e9d7.bundle" "%OUT%\"
adb pull "%CACHE%/sound_split_chat_man_2_group_assets_all_09f6497cfe6e6bd01353713a6868867e.bundle" "%OUT%\"
adb pull "%CACHE%/sound_split_chat_woman_1_group_assets_all_9b0e17a82485ac164935cebcc96c5e2b.bundle" "%OUT%\"
adb pull "%CACHE%/sound_split_chat_woman_2_group_assets_all_835e79ec1da4304f2a913de33e5048ef.bundle" "%OUT%\"
echo.
echo Output folder: %OUT%
echo No network downloads were performed.
pause
