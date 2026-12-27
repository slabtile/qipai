param(
    [string]$ReportPath = (Join-Path $PSScriptRoot "..\..\audio_download_report.json"),
    [string]$OutputDirectory = (Join-Path $PSScriptRoot "..\..\staging\dialect_packs")
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $ReportPath)) {
    throw "audio_download_report.json not found: $ReportPath"
}

$report = Get-Content -LiteralPath $ReportPath -Raw -Encoding UTF8 | ConvertFrom-Json
$tasks = @($report.results | Where-Object { $_.kind -eq "dialect_package" })
if ($tasks.Count -eq 0) {
    throw "No dialect_package tasks found in report."
}

New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$manifest = New-Object System.Collections.Generic.List[object]
$index = 0

foreach ($task in $tasks) {
    $index++
    $source = [string]$task.path
    $filename = [System.IO.Path]::GetFileName($source)
    $status = "missing"
    $sha256 = ""
    $md5 = ""
    $copiedTo = ""
    $actualBytes = 0

    if (Test-Path -LiteralPath $source -PathType Leaf) {
        $file = Get-Item -LiteralPath $source
        $actualBytes = $file.Length
        $sha256 = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToLowerInvariant()
        $md5 = (Get-FileHash -LiteralPath $source -Algorithm MD5).Hash.ToLowerInvariant()
        $targetName = $sha256.Substring(0, 12) + "_" + $filename
        $target = Join-Path $OutputDirectory $targetName

        if (-not (Test-Path -LiteralPath $target)) {
            Copy-Item -LiteralPath $source -Destination $target
        }
        $copiedTo = $target
        $status = "copied_or_already_present"
    }

    $manifest.Add([pscustomobject]@{
        task_index = $index
        filename = $filename
        source_path = $source
        copy_status = $status
        source_bytes = $actualBytes
        report_bytes = $task.bytes
        extracted_audio_count = $task.extracted_audio_count
        md5 = $md5
        sha256 = $sha256
        copied_to = $copiedTo
    })
}

$csvPath = Join-Path $OutputDirectory "DDZ_DialectPackage_SHA256_Manifest.csv"
$manifest | Export-Csv -LiteralPath $csvPath -NoTypeInformation -Encoding UTF8

$summary = [pscustomobject]@{
    task_count = $tasks.Count
    copied_or_present = @($manifest | Where-Object { $_.copy_status -eq "copied_or_already_present" }).Count
    missing = @($manifest | Where-Object { $_.copy_status -eq "missing" }).Count
    total_bytes_copied_source = ($manifest | Measure-Object -Property source_bytes -Sum).Sum
    manifest_path = $csvPath
}
$summary | Format-List
Write-Host "No network downloads were performed. Only existing local cache files were copied."
