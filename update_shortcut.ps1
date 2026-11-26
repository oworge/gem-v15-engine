param([string]$Url)

$desktop = [Environment]::GetFolderPath("Desktop")
$ws = New-Object -ComObject WScript.Shell
$updated = $false

Get-ChildItem -Path $desktop -Filter "*GEM*" -ErrorAction SilentlyContinue | ForEach-Object {
    if ($_.Extension -eq ".lnk") {
        $sc = $ws.CreateShortcut($_.FullName)
        $sc.TargetPath = $Url
        $sc.Save()
        Write-Host "Updated shortcut:" $_.FullName "->" $Url
        $updated = $true
    } elseif ($_.Extension -eq ".url") {
        Set-Content -Path $_.FullName -Value "[InternetShortcut]`r`nURL=$Url" -Encoding ASCII
        Write-Host "Updated web shortcut:" $_.FullName "->" $Url
        $updated = $true
    }
}

if (-not $updated) {
    $defaultLnk = Join-Path $desktop "GEM V15 Dashboard.lnk"
    $sc = $ws.CreateShortcut($defaultLnk)
    $sc.TargetPath = $Url
    $sc.Save()
    Write-Host "Created shortcut:" $defaultLnk "->" $Url
}