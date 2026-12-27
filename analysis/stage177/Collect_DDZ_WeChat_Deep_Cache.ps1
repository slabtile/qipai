$ErrorActionPreference = "Stop"

trap {
    Write-Host ""
    Write-Host ("SCRIPT ERROR: " + $_.Exception.Message) -ForegroundColor Red
    Write-Host "Check ADB authorization and root access (su)." -ForegroundColor Yellow
    Read-Host "Press Enter to close this window"
    break
}

$Out = Join-Path $PSScriptRoot "Device_Cache_Deep_Collection"
$PullRoot = Join-Path $Out "files"
New-Item -ItemType Directory -Force -Path $Out,$PullRoot | Out-Null

function Invoke-RootFind([string]$Root, [string]$Expression) {
    $cmd = "find '$Root' -type f \( $Expression \) -print 2>/dev/null"
    $lines = & adb shell su -c $cmd 2>$null
    return @($lines | ForEach-Object { "$_".Trim() } | Where-Object { $_ -ne "" } | Select-Object -Unique)
}

function Invoke-RootDirs([string]$Root) {
    $cmd = "find '$Root' -maxdepth 4 -type d -print 2>/dev/null"
    $lines = & adb shell su -c $cmd 2>$null
    return @($lines | ForEach-Object { "$_".Trim() } | Where-Object { $_ -ne "" } | Select-Object -Unique)
}

function Pull-Unique([string[]]$Paths, [string]$Category) {
    $dest = Join-Path $PullRoot $Category
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    foreach ($remote in $Paths) {
        $leaf = ($remote -replace '/', '__').Trim('_')
        $target = Join-Path $dest $leaf
        if (Test-Path -LiteralPath $target) {
            Write-Host "SKIP existing: $remote"
            continue
        }
        Write-Host "Pull: $remote"
        & adb pull $remote $target
        if ($LASTEXITCODE -ne 0) { Write-Warning "Pull failed: $remote" }
    }
}

Write-Host "[1/7] Verify ADB and root..."
& adb get-state
if ($LASTEXITCODE -ne 0) { throw "ADB device is not connected/authorized." }
$rootTest = & adb shell su -c "id"
if (($rootTest -join " ") -notmatch "uid=0") { throw "Root unavailable: su did not return uid=0." }
Write-Host ($rootTest -join " ")

$roots = @(
    "/data/data/com.tencent.mm",
    "/data/user/0/com.tencent.mm",
    "/data/user_de/0/com.tencent.mm",
    "/data/media/0/Android/data/com.tencent.mm",
    "/storage/emulated/0/Android/data/com.tencent.mm",
    "/sdcard/Android/data/com.tencent.mm",
    "/sdcard/tencent/MicroMsg",
    "/storage/emulated/0/tencent/MicroMsg"
) | Select-Object -Unique

Write-Host "[2/7] Discover existing WeChat roots and directory layout..."
$existingRoots = New-Object System.Collections.Generic.List[string]
$dirInventory = New-Object System.Collections.Generic.List[object]
foreach ($root in $roots) {
    $exists = & adb shell su -c "test -d '$root' && echo YES || echo NO"
    if (($exists -join "").Trim() -eq "YES") {
        $existingRoots.Add($root)
        foreach ($dir in (Invoke-RootDirs $root)) {
            $dirInventory.Add([pscustomobject]@{ root=$root; directory=$dir })
        }
    }
}
$dirInventory | Sort-Object directory -Unique | Export-Csv (Join-Path $Out "wechat_directory_inventory.csv") -NoTypeInformation -Encoding UTF8
$existingRoots | Set-Content (Join-Path $Out "existing_roots.txt") -Encoding UTF8
if ($existingRoots.Count -eq 0) { throw "No known WeChat data roots were found." }

Write-Host "[3/7] Search Unity bundles, sidecars, configs, mini-program packages..."
$bundleExpr = "-name '*.bundle'"
$resourceExpr = "-name '*.resource'"
$hashExpr = "-name '*.hash'"
$configExpr = "-iname '*QuickChatVoiceCfg*' -o -iname '*UIGameDecorationCfg3D*' -o -iname '*Dialect*Cfg*' -o -iname '*Voice*Cfg*'"
$wxapkgExpr = "-iname '*.wxapkg'"
$archiveExpr = "-iname '*.zip' -o -iname '*.7z'"
$audioExpr = "-iname '*.ogg' -o -iname '*.mp3' -o -iname '*.wav' -o -iname '*.m4a' -o -iname '*.aac'"

$bundles=@(); $resources=@(); $hashes=@(); $configs=@(); $wxapkgs=@(); $archives=@(); $audio=@()
foreach ($root in $existingRoots) {
    $bundles += Invoke-RootFind $root $bundleExpr
    $resources += Invoke-RootFind $root $resourceExpr
    $hashes += Invoke-RootFind $root $hashExpr
    $configs += Invoke-RootFind $root $configExpr
    $wxapkgs += Invoke-RootFind $root $wxapkgExpr
    $archives += Invoke-RootFind $root $archiveExpr
    $audio += Invoke-RootFind $root $audioExpr
}
$sets = @{
    bundles=@($bundles | Select-Object -Unique)
    resources=@($resources | Select-Object -Unique)
    hashes=@($hashes | Select-Object -Unique)
    configs=@($configs | Select-Object -Unique)
    wxapkg=@($wxapkgs | Select-Object -Unique)
    archives=@($archives | Select-Object -Unique)
    audio=@($audio | Select-Object -Unique)
}
foreach ($key in $sets.Keys) {
    $sets[$key] | Set-Content (Join-Path $Out ($key + "_remote_paths.txt")) -Encoding UTF8
}

Write-Host "[4/7] Pull bundle/config/resource/hash files..."
Pull-Unique $sets.bundles "bundles"
Pull-Unique $sets.configs "configs"
Pull-Unique $sets.resources "resources"
Pull-Unique $sets.hashes "hashes"

Write-Host "[5/7] Pull mini-program packages and archives (may be large)..."
Pull-Unique $sets.wxapkg "wxapkg"
Pull-Unique $sets.archives "archives"
Pull-Unique $sets.audio "audio"

Write-Host "[6/7] Generate local SHA256 manifest..."
$manifest = New-Object System.Collections.Generic.List[object]
Get-ChildItem -LiteralPath $Out -File -Recurse | Where-Object { $_.Name -ne "Device_Cache_SHA256_Manifest.csv" } | ForEach-Object {
    $hash = Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256
    $manifest.Add([pscustomobject]@{
        file_name=$_.Name
        relative_path=$_.FullName.Substring($Out.Length).TrimStart([char[]]@(92,47))
        size_bytes=$_.Length
        sha256=$hash.Hash.ToLowerInvariant()
    })
}
$manifest | Export-Csv (Join-Path $Out "Device_Cache_SHA256_Manifest.csv") -NoTypeInformation -Encoding UTF8

Write-Host "[7/7] Summary"
Write-Host "Roots found: $($existingRoots.Count)"
Write-Host "Bundles: $($sets.bundles.Count); resources: $($sets.resources.Count); hashes: $($sets.hashes.Count)"
Write-Host "Configs: $($sets.configs.Count); wxapkg: $($sets.wxapkg.Count); archives: $($sets.archives.Count); audio: $($sets.audio.Count)"
Write-Host "Output: $Out"
Write-Host "Note: files are collected from WeChat-owned paths; game attribution must be verified by content/hash/reference analysis."
Write-Host ""
Write-Host "Deep collection completed." -ForegroundColor Green
Read-Host "Press Enter to close this window"
