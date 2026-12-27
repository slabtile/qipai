$ErrorActionPreference = "Stop"

trap {
    Write-Host ""
    Write-Host ("SCRIPT ERROR: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Check that ADB is installed, the phone is authorized, and USB debugging is enabled." -ForegroundColor Yellow
    Read-Host "Press Enter to close this window"
    break
}

$WxRoot = "/storage/emulated/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles"
$CacheRoot = "$WxRoot"
$Out = Join-Path $PSScriptRoot "Device_Cache_Collection"
New-Item -ItemType Directory -Force -Path $Out | Out-Null

function Invoke-RemoteFind([string]$Root, [string]$Pattern) {
    $cmd = "find '$Root' -type f -name '$Pattern' -print"
    $lines = & adb shell $cmd 2>$null
    return @($lines | ForEach-Object { "$_".Trim() } | Where-Object { $_ -ne "" })
}

function Pull-RemoteFiles([string[]]$Paths, [string]$Subfolder) {
    $dest = Join-Path $Out $Subfolder
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    foreach ($remote in $Paths) {
        $name = [System.IO.Path]::GetFileName($remote)
        Write-Host "Pulling $name"
        & adb pull $remote $dest
    }
}

Write-Host "[1/6] Checking ADB device..."
& adb get-state
if ($LASTEXITCODE -ne 0) { throw "ADB device is not connected/authorized." }

Write-Host "[2/6] Scanning QuickChat and dialect config files..."
$quickCfg = Invoke-RemoteFind $WxRoot "QuickChatVoiceCfg.pbbin.mina"
$decorCfg = Invoke-RemoteFind $WxRoot "UIGameDecorationCfg3D.pbbin.app3d"
$decorMd5 = Invoke-RemoteFind $WxRoot "UIGameDecorationCfg3D.pbbin.app3d.md5"
$quickMd5 = Invoke-RemoteFind $WxRoot "QuickChatVoiceCfg.pbbin.mina.md5"
$configPaths = @($quickCfg + $decorCfg + $decorMd5 + $quickMd5 | Select-Object -Unique)
$configPaths | Set-Content -LiteralPath (Join-Path $Out "config_remote_paths.txt") -Encoding UTF8
Pull-RemoteFiles $configPaths "configs"

Write-Host "[3/6] Scanning all cached AssetBundles and sidecars..."
$bundlePaths = Invoke-RemoteFind "$WxRoot" "*.bundle"
$resourcePaths = Invoke-RemoteFind "$WxRoot" "*.resource"
$hashPaths = Invoke-RemoteFind "$WxRoot" "*.hash"
$bundlePaths | Set-Content -LiteralPath (Join-Path $Out "all_bundle_paths.txt") -Encoding UTF8
$resourcePaths | Set-Content -LiteralPath (Join-Path $Out "all_resource_paths.txt") -Encoding UTF8
$hashPaths | Set-Content -LiteralPath (Join-Path $Out "all_hash_paths.txt") -Encoding UTF8

Write-Host "[4/6] Searching specifically for split-chat bundles..."
$splitChatPaths = Invoke-RemoteFind "$WxRoot" "sound_split_chat_*.bundle"
$splitChatPaths | Set-Content -LiteralPath (Join-Path $Out "split_chat_paths.txt") -Encoding UTF8
Pull-RemoteFiles $splitChatPaths "split_chat"

Write-Host "[5/6] Pulling the 18 bundles already listed in 输出.txt..."
$knownNames = @(
"playingdlc_sanguo_ui_result_group_assets_all_48d6b20cfe8f0ee6091152e2fd8fff76.bundle",
"playingdlc_babapai_scene_group_assets_all_9befd7f25eb3dba74111e84a85a81be5.bundle",
"playingdlc_hunao_effect_group_assets_all_9803112022e32774f91b1bf882054e32.bundle",
"playingdlc_shidianban_ui_group_assets_all_0c61ede44b03fe77c782e7492f0cfe7c.bundle",
"operatingcommon_shader_character_8033fabirctwosidedopt_group_assets_all_c9edd33f455df1ea0e8ae45dcb33c91f.bundle",
"playingdlc_shengji_effect_group_assets_all_0c1ac1dcdfa4a90b03b06c9c1db43612.bundle",
"operatingcommon_font_magpiefontmaterial_group_assets_all_5b6bdc0806a7bed5e42d5235f1180abf.bundle",
"operatingcommon_effect_fx_bipaicardani_fx_default_elf_group_assets_all_bf50fdc7f810f27001d50fdbe4e0ca5e.bundle",
"playingdlc_bipai_ui_playing_group_assets_all_7fc9e89cebf563d6cb03c77a3d9472b9.bundle",
"commonui_guide_group_assets_all_9fa45694e14095da3ff0dee5305138d7.bundle",
"playingdlc_shuanglongbean_effect_group_assets_all_20adf776ac682edc66a867cfe4b251e5.bundle",
"operatingcommon_globalcommon_effect_texture_fire_group_assets_all_3260c957a09f9c4454e01a1951ea7106.bundle",
"commonui_chat_group_assets_all_ef370d5115ee5369da7bb61ad1574993.bundle",
"socialteam_commonuigroup_group_assets_all_f34cf516620af273e277ef7768b3c83c.bundle",
"playingdlc_common_scene_ingame3dhalfavatar_group_assets_all_e08c543ee4dab9587f729bbd30f26ae8.bundle",
"playingdlc_common_ui_resultshowallavatars_group_assets_all_dabd61a4d808d343ad9e88d34bfe21ee.bundle",
"playingdlc_gxfc_effect_playing_group_assets_all_32647fa9d84036e3ea1b54640c91f9ca.bundle",
"playingdlc_gxfc_ui_enterroom_group_assets_all_8d90c5eea3833387640dbc4cfd8e4c67.bundle"
)
$knownPaths = foreach ($name in $knownNames) { $bundlePaths | Where-Object { $_.EndsWith("/" + $name) } }
Pull-RemoteFiles @($knownPaths) "known_bundles"

Write-Host "[6/6] Building local SHA256 manifest..."
$manifest = New-Object System.Collections.Generic.List[object]
Get-ChildItem -LiteralPath $Out -File -Recurse | ForEach-Object {
    $hash = Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256
    $manifest.Add([pscustomobject]@{
        file_name = $_.Name
        relative_path = $_.FullName.Substring($Out.Length).TrimStart([char[]]@(92,47))
        size_bytes = $_.Length
        sha256 = $hash.Hash.ToLowerInvariant()
    })
}
$manifest | Export-Csv -LiteralPath (Join-Path $Out "Device_Cache_SHA256_Manifest.csv") -NoTypeInformation -Encoding UTF8

Write-Host ""
Write-Host "Config files found: $($configPaths.Count)"
Write-Host "Cached bundles found: $($bundlePaths.Count)"
Write-Host "Resource sidecars found: $($resourcePaths.Count)"
Write-Host "Hash sidecars found: $($hashPaths.Count)"
Write-Host "Split-chat bundles found: $($splitChatPaths.Count)"
Write-Host "Collection directory: $Out"
Write-Host "No network downloads were performed."


Write-Host ""
Write-Host "Collection script reached the end." -ForegroundColor Green
Read-Host "Press Enter to close this window"
