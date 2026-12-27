$ErrorActionPreference = "Stop"
Write-Host "[Stage178 v2.1] Patched collector loaded: $PSCommandPath" -ForegroundColor Cyan

trap {
    Write-Host ""
    Write-Host ("SCRIPT ERROR: " + $_.Exception.Message) -ForegroundColor Red
    Read-Host "Press Enter to close this window"
    break
}

$Out = Join-Path $PSScriptRoot "Device_Cache_Targeted_Collection"
$PullRoot = Join-Path $Out "files"
New-Item -ItemType Directory -Force -Path $Out,$PullRoot | Out-Null

function Get-RootFiles([string]$Root) {
    # Keep the remote command to a single find invocation. The previous
    # "if ...; then ...; fi" compound command was split by adb/su argument
    # handling on some Android builds, producing: syntax error: unexpected 'then'.
    # Android paths used here contain no spaces or shell metacharacters.
    # Pass a simple command string; do not use shell compound statements.
    $cmd = "find $Root -type f -print 2>/dev/null"
    Write-Host "  Scan root: $Root"
    $lines = & adb shell su -c $cmd 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "Could not enumerate: $Root (adb/su exit $LASTEXITCODE)"
        return @()
    }
    return @($lines | ForEach-Object { "$_".Trim() } | Where-Object { $_ -ne "" } | Select-Object -Unique)
}

function Pull-File([string]$Remote, [string]$Category) {
    $dest = Join-Path $PullRoot $Category
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    $relative = ($Remote -replace '/', '__').Trim('_')
    $target = Join-Path $dest $relative
    if (Test-Path -LiteralPath $target) { return }
    Write-Host "Pull: $Remote"
    & adb pull $Remote $target | Out-Null
    if ($LASTEXITCODE -ne 0) { Write-Warning "Pull failed: $Remote" }
}

Write-Host "[1/5] Verify device and root..."
& adb get-state
if ($LASTEXITCODE -ne 0) { throw "ADB device unavailable." }
$root = & adb shell su -c "id"
if (($root -join " ") -notmatch "uid=0") { throw "Root access unavailable." }

# The large general directory is the already-archived source of ddz.zip.
# Do not enumerate, pull, hash, or duplicate it. Only inspect the other
# package subdirectories plus the small package index/cache locations.
$targets = @(
    @{name="appbrand_commLib"; path="/data/data/com.tencent.mm/MicroMsg/appbrand/pkg/commLib"; pull=$true},
    @{name="appbrand_firstParty"; path="/data/data/com.tencent.mm/MicroMsg/appbrand/pkg/firstParty"; pull=$true},
    @{name="appbrand_pagesidx"; path="/data/data/com.tencent.mm/MicroMsg/appbrand/pagesidx"; pull=$true},
    @{name="appbrand_web_renderingcache"; path="/data/data/com.tencent.mm/MicroMsg/appbrand/web_renderingcache"; pull=$false},
    @{name="cronet_appbrand"; path="/data/data/com.tencent.mm/MicroMsg/CronetCache/appbrand"; pull=$false},
    @{name="weapp_core"; path="/data/data/com.tencent.mm/MicroMsg/weapp_core"; pull=$false},
    @{name="appbrand_webview0"; path="/data/data/com.tencent.mm/app_webview_com_tencent_mm_appbrand0"; pull=$false},
    @{name="appbrand_webview1"; path="/data/data/com.tencent.mm/app_webview_com_tencent_mm_appbrand1"; pull=$false},
    @{name="appbrand_webview2"; path="/data/data/com.tencent.mm/app_webview_com_tencent_mm_appbrand2"; pull=$false},
    @{name="appbrand_webview3"; path="/data/data/com.tencent.mm/app_webview_com_tencent_mm_appbrand3"; pull=$false},
    @{name="appbrand_webview4"; path="/data/data/com.tencent.mm/app_webview_com_tencent_mm_appbrand4"; pull=$false},
    @{name="legacy_wxanewfiles"; path="/storage/emulated/0/Android/data/com.tencent.mm/MicroMsg/wxanewfiles"; pull=$false}
)

Write-Host "[2/5] Enumerate files in targeted app-package/cache roots..."
$inventory = New-Object System.Collections.Generic.List[object]
$pullQueue = New-Object System.Collections.Generic.List[object]
foreach ($item in $targets) {
    $paths = Get-RootFiles $item.path
    Write-Host "$($item.name): $($paths.Count) files"
    foreach ($remote in $paths) {
        $leaf = [System.IO.Path]::GetFileName($remote)
        $inventory.Add([pscustomobject]@{
            category=$item.name
            remote_path=$remote
            file_name=$leaf
            extension=[System.IO.Path]::GetExtension($leaf).ToLowerInvariant()
            likely_game_asset=([regex]::IsMatch($remote,"(?i)(ddz|doudizhu|landlord|qipai|voice|audio|sound|chat|quickchat|dialect|split_chat|\.wxapkg|\.bundle|\.resource|\.hash|\.pbbin|\.json|\.js)"))
        })
        if ($item.pull -or [regex]::IsMatch($remote,"(?i)(ddz|doudizhu|landlord|qipai|voice|audio|sound|chat|quickchat|dialect|split_chat|\.wxapkg|\.bundle|\.resource|\.hash|\.pbbin)")) {
            $pullQueue.Add([pscustomobject]@{remote=$remote; category=$item.name})
        }
    }
}
$inventory | Export-Csv (Join-Path $Out "Targeted_File_Inventory.csv") -NoTypeInformation -Encoding UTF8

Write-Host "[3/5] Pull package indexes and high-confidence game/audio candidates..."
foreach ($entry in $pullQueue) { Pull-File $entry.remote $entry.category }

Write-Host "[4/5] Generate SHA256 manifest..."
$manifest = New-Object System.Collections.Generic.List[object]
Get-ChildItem -LiteralPath $Out -File -Recurse | Where-Object { $_.Name -ne "Targeted_SHA256_Manifest.csv" } | ForEach-Object {
    $h = Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256
    $manifest.Add([pscustomobject]@{
        file_name=$_.Name
        relative_path=$_.FullName.Substring($Out.Length).TrimStart([char[]]@(92,47))
        size_bytes=$_.Length
        sha256=$h.Hash.ToLowerInvariant()
    })
}
$manifest | Export-Csv (Join-Path $Out "Targeted_SHA256_Manifest.csv") -NoTypeInformation -Encoding UTF8

Write-Host "[5/5] Complete"
Write-Host "Inventory files: $($inventory.Count)"
Write-Host "Queued/pulled candidates: $($pullQueue.Count)"
Write-Host "Output: $Out"
Write-Host "Excluded by design: appbrand/pkg/general (already archived as ddz.zip in the project library)."
Write-Host "This targeted pass intentionally excludes message databases, voice-message stores, contacts, and personal media."
Read-Host "Press Enter to close this window"
