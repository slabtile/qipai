param(
    [Parameter(Mandatory=$true)][string]$InventoryPath,
    [string]$OutputDir = (Join-Path $PSScriptRoot "Stage185_AppBrand_Plugin_Packages")
)
$ErrorActionPreference = "Stop"
Write-Host "[Stage185 AppBrand root-stream collector] $PSCommandPath" -ForegroundColor Cyan
trap {
    Write-Host "SCRIPT ERROR: $($_.Exception.Message)" -ForegroundColor Red
    Read-Host "Press Enter to close this window"
    break
}
if (-not (Test-Path -LiteralPath $InventoryPath -PathType Leaf)) { throw "Inventory CSV not found: $InventoryPath" }
$targets = @(Import-Csv -LiteralPath $InventoryPath | Where-Object {
    $_.category -in @("appbrand_commLib","appbrand_firstParty") -and $_.extension -eq ".wxapkg"
})
if ($targets.Count -ne 70) { Write-Warning "Expected 70 package targets from this inventory; found $($targets.Count). Continuing with exact matched rows." }
New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
& adb get-state
if ($LASTEXITCODE -ne 0) { throw "ADB device unavailable." }
$root = & adb shell su -c "id" 2>$null
if (($root -join " ") -notmatch "uid=0") { throw "Root access unavailable." }
function Get-RemoteSize([string]$Remote) {
    $q = $Remote.Replace("'", "'\''")
    $v = & adb shell su -c "stat -c %s '$q'" 2>$null
    if ($LASTEXITCODE -ne 0) { return $null }
    $s = (($v | Select-Object -Last 1) -as [string]).Trim(); $n = 0L
    if ([long]::TryParse($s, [ref]$n) -and $n -gt 0) { return $n }
    return $null
}
function Copy-RootFile([string]$Remote, [string]$Target) {
    $q = $Remote.Replace("'", "'\''")
    $psi = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName = "adb"; $psi.Arguments = "exec-out su -c `"cat '$q'`""
    $psi.UseShellExecute = $false; $psi.RedirectStandardOutput = $true; $psi.RedirectStandardError = $false
    $proc = New-Object System.Diagnostics.Process; $proc.StartInfo = $psi
    if (-not $proc.Start()) { throw "Could not start adb exec-out." }
    $fs = [System.IO.File]::Create($Target)
    try { $proc.StandardOutput.BaseStream.CopyTo($fs) } finally { $fs.Dispose() }
    $proc.WaitForExit(); return $proc.ExitCode
}
$results = New-Object System.Collections.Generic.List[object]; $i=0
foreach ($item in $targets) {
    $i++; $remote=$item.remote_path; $category=$item.category; $name=[System.IO.Path]::GetFileName($remote)
    $dest=Join-Path $OutputDir $category; New-Item -ItemType Directory -Force -Path $dest | Out-Null
    $target=Join-Path $dest $name; $remoteSize=Get-RemoteSize $remote
    $status="failed"; $exitCode=""; $localSize=0L; $hash=""; $note=""
    try {
        if ($null -eq $remoteSize) { throw "Remote stat failed or file is empty." }
        if ((Test-Path -LiteralPath $target) -and (Get-Item -LiteralPath $target).Length -eq $remoteSize) {
            $status="already_valid"
        } else {
            $exitCode=Copy-RootFile $remote $target
            if ($exitCode -ne 0) { throw "adb exec-out exit code $exitCode" }
            if (-not (Test-Path -LiteralPath $target)) { throw "Output file not created." }
            $localSize=(Get-Item -LiteralPath $target).Length
            if ($localSize -le 0) { throw "Local output is empty." }
            if ($localSize -ne $remoteSize) { throw "Size mismatch remote=$remoteSize local=$localSize" }
            $status="success"
        }
        if ($localSize -eq 0) { $localSize=(Get-Item -LiteralPath $target).Length }
        $hash=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    } catch {
        $note=$_.Exception.Message
        if (Test-Path -LiteralPath $target) { $localSize=(Get-Item -LiteralPath $target).Length }
    }
    $results.Add([pscustomobject]@{category=$category;remote_path=$remote;file_name=$name;remote_size_bytes=$remoteSize;local_size_bytes=$localSize;exit_code=$exitCode;sha256=$hash;status=$status;note=$note;local_path=$target})
    if (($i % 5) -eq 0 -or $i -eq $targets.Count) { Write-Host "[$i/$($targets.Count)] $status $category/$name" }
}
$report=Join-Path $OutputDir "Stage185_AppBrand_Package_Pull_Result.csv"
$results | Export-Csv -LiteralPath $report -NoTypeInformation -Encoding UTF8
$ok=@($results | Where-Object {$_.status -in @("success","already_valid")}).Count
Write-Host "Finished: verified=$ok failed=$($results.Count-$ok) total=$($results.Count)"
Write-Host "Scope: only appbrand/pkg/commLib and appbrand/pkg/firstParty .wxapkg files."
Write-Host "Excluded: appbrand/pkg/general, pagesidx, legacy wxanewfiles, databases, messages, contacts, and personal media."
Read-Host "Press Enter to close this window"
