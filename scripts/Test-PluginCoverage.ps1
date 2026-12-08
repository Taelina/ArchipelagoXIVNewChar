[CmdletBinding()]
param(
    [string]$ResultsDirectory = (Join-Path ([IO.Path]::GetTempPath()) 'apxiv-plugin-coverage')
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$repoRoot = Split-Path -Parent $PSScriptRoot
$runDirectory = Join-Path $ResultsDirectory ([Guid]::NewGuid().ToString())
$project = Join-Path $repoRoot 'tests/Plugin/Plugin.Tests.csproj'
$settings = Join-Path $repoRoot 'tests/Plugin/Coverage.runsettings'

& dotnet test $project -c Release --collect 'Code Coverage' --settings $settings --results-directory $runDirectory
if ($LASTEXITCODE -ne 0) { throw 'Plugin tests failed.' }

$reports = @(Get-ChildItem -LiteralPath $runDirectory -Recurse -Filter '*.cobertura.xml')
if ($reports.Count -ne 1) { throw 'Expected one plugin coverage report.' }

[xml]$report = Get-Content -LiteralPath $reports[0].FullName -Raw
$coverage = $report.coverage
$packages = @($coverage.packages.package)
if ($packages.Count -ne 1 -or $packages[0].name -ne 'ArchipelagoXIVNewChar') {
    throw 'Expected coverage for the production plugin assembly.'
}

$covered = [int]$coverage.'lines-covered'
$total = [int]$coverage.'lines-valid'
if ($total -le 0) { throw 'No executable plugin lines were measured.' }
$lineRate = $covered / $total
$branchRate = [int]$coverage.'branches-covered' / [int]$coverage.'branches-valid'
Write-Host ('Plugin coverage {0:P2} lines ({1}/{2}) and {3:P2} branches' -f $lineRate, $covered, $total, $branchRate)
if ($lineRate -lt 0.80) { throw 'Production plugin line coverage must reach 80%.' }
