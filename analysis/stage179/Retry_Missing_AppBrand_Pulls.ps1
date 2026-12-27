param(
    [Parameter(Mandatory=$true)][string]$InventoryPath,
    [string]$OutputDir = (Join-Path $PSScriptRoot "Stage179_AppBrand_Retry")
)
$ErrorActionPreference = "Stop"
Write-Host "[Stage179 AppBrand retry] Script: $PSCommandPath" -ForegroundColor Cyan
trap {
    Write-Host "SCRIPT ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Read-Host "Press Enter to close this window"
    break
}

if (-not (Test-Path -LiteralPath $InventoryPath -PathType Leaf)) { throw "Inventory CSV not found: $InventoryPath" }
$rows = Import-Csv -LiteralPath $InventoryPath
$allowed = @("appbrand_commLib", "appbrand_firstParty", "appbrand_pagesidx")
$targets = @($rows | Where-Object {
    ($allowed -contains $_.category) -and ($_.extension -in @(".wxapkg", ".idx"))
})
if ($targets.Count -eq 0) { throw "No .wxapkg/.idx targets found in the selected inventory." }
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null

Write-Host "[1/4] Verify ADB and root..."
& adb get-state
if ($LASTEXITCODE -ne 0) { throw "ADB device unavailable." }
$root = & adb shell su -c "id" 2>$null
if (($root -join " ") -notmatch "uid=0") { throw "Root access unavailable." }

function Get-RemoteSize([string]$Remote) {
    $v = & adb shell su -c "stat -c %s '$Remote'" 2>$null
    if ($LASTEXITCODE -ne 0) { return $null }
    $s = (($v | Select-Object -Last 1) -as [string]).Trim()
    $n = 0L
    if ([long]::TryParse($s, [ref]$n) -and $n -ge 0) { return $n }
    return $null
}

function Copy-RootFile([string]$Remote, [string]$Target) {
    # adb pull does not inherit the root used for enumeration. Stream bytes from
    # a root `cat` over adb exec-out so app-private /data/data files are readable.
    $quoted = $Remote.Replace("'", "'\''")
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = "adb"
    $psi.Arguments = "exec-out su -c `"cat '$quoted'`""
    $psi.UseShellExecute = $false
    $psi.RedirectStandardOutput = $true
    $psi.RedirectStandardError = $false
    $proc = New-Object System.Diagnostics.Process
    $proc.StartInfo = $psi
    if (-not $proc.Start()) { throw "Could not start adb exec-out." }
    $stream = [System.IO.File]::Create($Target)
    try { $proc.StandardOutput.BaseStream.CopyTo($stream) }
    finally { $stream.Dispose() }
    $proc.WaitForExit()
    return $proc.ExitCode
}

Write-Host "[2/4] Retry only the missing package/index paths: $($targets.Count)"
$results = New-Object System.Collections.Generic.List[object]
$index = 0
foreach ($item in $targets) {
    $index++
    $remote = $item.remote_path
    $dest = Join-Path $OutputDir $item.category
    New-Item -ItemType Directory -Force -Path $dest | Out-Null
    $flat = ($remote -replace '[\\/]', '__').Trim('_')
    $target = Join-Path $dest $flat
    $remoteSize = Get-RemoteSize $remote
    $status = "failed"; $exitCode = ""; $localSize = 0L; $note = ""
    try {
        if ($null -ne $remoteSize -and $remoteSize -eq 0) { throw "Remote file is empty." }
        if ((Test-Path -LiteralPath $target) -and (Get-Item -LiteralPath $target).Length -gt 0 -and
            ($null -eq $remoteSize -or (Get-Item -LiteralPath $target).Length -eq $remoteSize)) {
            $status = "already_valid"
        } else {
            $exitCode = Copy-RootFile $remote $target
            if ($exitCode -ne 0) { throw "adb exec-out exit code $exitCode" }
            if (-not (Test-Path -LiteralPath $target)) { throw "Local output file was not created." }
            $localSize = (Get-Item -LiteralPath $target).Length
            if ($localSize -le 0) { throw "Local output is empty." }
            if ($null -ne $remoteSize -and $localSize -ne $remoteSize) {
                throw "Size mismatch: remote=$remoteSize local=$localSize"
            }
            $status = "success"
        }
        if ($localSize -eq 0 -and (Test-Path -LiteralPath $target)) { $localSize = (Get-Item -LiteralPath $target).Length }
        if ($null -eq $remoteSize) { $note = "remote_size_unavailable; local_nonzero_and_exit_checked" }
    } catch {
        $note = $_.Exception.Message
        if (Test-Path -LiteralPath $target) { $localSize = (Get-Item -LiteralPath $target).Length }
    }
    $results.Add([pscustomobject]@{
        category=$item.category; remote_path=$remote; file_name=$item.file_name
        remote_size_bytes=$remoteSize; local_size_bytes=$localSize; exit_code=$exitCode
        status=$status; note=$note; local_path=$target
    })
    if (($index % 10) -eq 0 -or $index -eq $targets.Count) {
        Write-Host "  [$index/$($targets.Count)] $status - $($item.file_name)"
    }
}

Write-Host "[3/4] Write per-file verification report..."
$report = Join-Path $OutputDir "Stage179_AppBrand_Pull_Result.csv"
$results | Export-Csv -LiteralPath $report -NoTypeInformation -Encoding UTF8
$success = @($results | Where-Object { $_.status -in @("success", "already_valid") }).Count
$failed = $results.Count - $success
Write-Host "[4/4] Complete: verified=$success failed=$failed total=$($results.Count)"
Write-Host "Report: $report"
Write-Host "Only commLib, firstParty and pagesidx inventory entries were processed."
Write-Host "Excluded: appbrand/pkg/general, legacy_wxanewfiles, chat databases, contacts and personal media."
Read-Host "Press Enter to close this window"