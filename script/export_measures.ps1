# Run every query in script/dax/ against the open Power BI Desktop model and write one JSON file.
# Used by: python script/verify.py compare
param(
    [string]$Out = (Join-Path $PSScriptRoot "..\docs\model_export.json"),
    [int]$Port = 0
)
$ErrorActionPreference = "Stop"
$invariant = [System.Globalization.CultureInfo]::InvariantCulture
[System.Threading.Thread]::CurrentThread.CurrentCulture = $invariant

$desktop = @(Get-Process PBIDesktop -ErrorAction SilentlyContinue)
if ($desktop.Count -ne 1) { throw "Expected exactly one Power BI Desktop window with the project open; found $($desktop.Count)." }
[void][System.Reflection.Assembly]::LoadFrom((Join-Path (Split-Path $desktop[0].Path) "Microsoft.PowerBI.AdomdClient.dll"))

if ($Port -eq 0) {
    # msmdsrv listens on a random port, written to msmdsrv.port.txt (Store and installer layouts)
    $files = @(Get-ChildItem -ErrorAction SilentlyContinue -Path `
        "$env:USERPROFILE\Microsoft\Power BI Desktop Store App\AnalysisServicesWorkspaces\*\Data\msmdsrv.port.txt", `
        "$env:LOCALAPPDATA\Microsoft\Power BI Desktop\AnalysisServicesWorkspaces\*\Data\msmdsrv.port.txt" |
        Sort-Object LastWriteTime -Descending)
    if ($files.Count -eq 0) { throw "No msmdsrv.port.txt found; pass -Port." }
    $Port = [int](([System.IO.File]::ReadAllText($files[0].FullName, [System.Text.Encoding]::Unicode)).Trim())
}

$connection = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
$connection.Open()
$result = [ordered]@{}
foreach ($file in Get-ChildItem (Join-Path $PSScriptRoot "dax\*.dax") | Sort-Object Name) {
    $command = $connection.CreateCommand()
    $command.CommandText = [System.IO.File]::ReadAllText($file.FullName, [System.Text.Encoding]::UTF8)
    $command.CommandTimeout = 600
    $reader = $command.ExecuteReader()
    $names = @(for ($i = 0; $i -lt $reader.FieldCount; $i++) {
        # 'table[column]' or '[alias]' -> column or alias
        $reader.GetName($i) -replace '^.*\[(.*)\]$', '$1'
    })
    $rows = New-Object System.Collections.ArrayList
    while ($reader.Read()) {
        $row = [ordered]@{}
        for ($i = 0; $i -lt $names.Count; $i++) {
            $value = $reader.GetValue($i)
            if ($value -is [System.DBNull]) { $value = $null }
            elseif ($value -is [double]) { $value = [double]::Parse($value.ToString("R", $invariant), $invariant) }
            $row[$names[$i]] = $value
        }
        [void]$rows.Add($row)
    }
    $reader.Close()
    $result[$file.BaseName] = $rows.ToArray()
    Write-Host ("{0}: {1} rows" -f $file.BaseName, $rows.Count)
}
$connection.Close()
$json = ConvertTo-Json -InputObject $result -Depth 5 -Compress
[System.IO.File]::WriteAllText($Out, ($json -replace '\},\{', "},`n{") + "`n", (New-Object System.Text.UTF8Encoding($false)))
