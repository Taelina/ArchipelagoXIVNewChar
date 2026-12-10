[CmdletBinding()]
param(
    [string]$Python = 'python',
    [switch]$NoRestore,
    [string]$ExpectedTag
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$repoRoot = Split-Path -Parent $PSScriptRoot

Push-Location $repoRoot
try {
    [xml]$project = Get-Content -LiteralPath 'ArchipelagoXIVNewChar/ArchipelagoXIVNewChar.csproj' -Raw
    $assemblyVersion = [version]$project.Project.PropertyGroup.Version
    $version = $assemblyVersion.ToString(3)
    $tag = "V$version"
    if ($ExpectedTag -and $ExpectedTag -cne $tag) {
        throw "The project version expects tag $tag, but the workflow received $ExpectedTag."
    }

    $buildArgs = @('build', 'ArchipelagoXIVNewChar.slnx', '-c', 'Release')
    if ($NoRestore) {
        $buildArgs += '--no-restore'
    }
    & dotnet @buildArgs
    if ($LASTEXITCODE -ne 0) { throw 'Release build failed.' }
    & $Python build_apworld.py
    if ($LASTEXITCODE -ne 0) { throw 'APWorld build failed.' }

    $pluginOutput = 'ArchipelagoXIVNewChar/bin/x64/Release'
    $packagePath = "$pluginOutput/ArchipelagoXIVNewChar/latest.zip"
    $packageManifest = "$pluginOutput/ArchipelagoXIVNewChar/ArchipelagoXIVNewChar.json"
    $manifest = Get-Content -LiteralPath $packageManifest -Raw | ConvertFrom-Json
    $builtAssembly = [Reflection.AssemblyName]::GetAssemblyName(
        (Resolve-Path -LiteralPath "$pluginOutput/ArchipelagoXIVNewChar.dll").Path)
    if ($builtAssembly.Version -ne $assemblyVersion -or $manifest.AssemblyVersion -ne $assemblyVersion.ToString() -or
        $manifest.InternalName -ne $builtAssembly.Name) {
        throw 'The packaged manifest and DLL do not match the project version and internal name.'
    }
    if ($manifest.DalamudApiLevel -ne 15) {
        throw "Expected a Dalamud API 15 package. Got API $($manifest.DalamudApiLevel)."
    }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $packagePath).Path)
    try {
        foreach ($name in @('ArchipelagoXIVNewChar.dll', 'ArchipelagoXIVNewChar.json')) {
            $entry = $zip.GetEntry($name)
            if ($null -eq $entry -or $entry.Length -eq 0) { throw "Plugin ZIP is missing $name." }
            $expected = (Get-FileHash -LiteralPath "$pluginOutput/$name" -Algorithm SHA256).Hash
            $stream = $entry.Open()
            try {
                if ((Get-FileHash -InputStream $stream -Algorithm SHA256).Hash -ne $expected) {
                    throw "Packaged $name differs from the Release build."
                }
            }
            finally { $stream.Dispose() }
        }
    }
    finally { $zip.Dispose() }

    $apworld = 'dist/ffxiv_new_char.apworld'
    $zip = [IO.Compression.ZipFile]::OpenRead((Resolve-Path -LiteralPath $apworld).Path)
    try {
        $entry = $zip.GetEntry('archipelago.json')
        if ($null -eq $entry) { throw 'The APWorld is missing archipelago.json.' }
        $reader = [IO.StreamReader]::new($entry.Open())
        try { $worldManifest = $reader.ReadToEnd() | ConvertFrom-Json }
        finally { $reader.Dispose() }
        if ($worldManifest.world_version -ne $version) { throw 'The APWorld version differs from the plugin version.' }
    }
    finally { $zip.Dispose() }

    $output = Join-Path $repoRoot "ReleaseData/$tag"
    New-Item -ItemType Directory -Path $output -Force | Out-Null
    Copy-Item -LiteralPath $packagePath, $packageManifest, $apworld -Destination $output -Force
    $download = "$($manifest.RepoUrl)/releases/download/$tag/latest.zip"
    $repository = [ordered]@{
        Author = $manifest.Author
        Name = $manifest.Name
        Description = $manifest.Description
        InternalName = $manifest.InternalName
        AssemblyVersion = $manifest.AssemblyVersion
        TestingAssemblyVersion = $manifest.AssemblyVersion
        RepoUrl = $manifest.RepoUrl
        ApplicableVersion = $manifest.ApplicableVersion
        DalamudApiLevel = $manifest.DalamudApiLevel
        Punchline = $manifest.Punchline
        IsHide = $false
        IsTestingExclusive = $false
        DownloadLinkInstall = $download
        DownloadLinkTesting = $download
        DownloadLinkUpdate = $download
        LastUpdate = [string][DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
    }
    $utf8 = [Text.UTF8Encoding]::new($false)
    $repositoryJson = ConvertTo-Json -InputObject @($repository) -Depth 4
    [IO.File]::WriteAllText((Join-Path $output 'ArchipelagoXIVNewCharRep.json'), "$repositoryJson`n", $utf8)

    $notes = @"
# $($manifest.Name) $version

- Play A Realm Reborn through Dawntrail with a new character in an Archipelago multiworld.
- Use the dark navy and teal /apxiv tracker with check icons and color-coded item messages.
- Bare remote addresses use secure WebSockets by default. Hosted room links resolve the server and web tracker.
- See teammates' item sends and your receipts in local PvP Team chat. Diagnostics go to /xllog.
- Toggle crafting, gathering, and fishing independently. Spare rewards are cosmetic traps.
- Extreme, Savage, and Ultimate duties are separate YAML opt-ins and are off by default.
- Choose a combat role preset or customize the job pool with class/job inclusion and exclusion lists.
- Use any eligible unlocked combat job for MSQ, FATEs, and duty checks within its cap.
- The Checks tab shows available checks across unlocked jobs and labels the jobs that can do each check.
- Filter checks by job or category, or follow your current job.
- Recover saved Aetheryte attunements after reconnect. Production checks require the corresponding job unlock.
- The Room tab keeps the server's player names and shows your live check total alongside available web tracker totals.
- Direct connections load team check totals on join, with a refresh button in the Room tab.
- Multiplayer generation protects native job and duty unlock timing during fill and progression balancing, then mixes eligible rewards across worlds.
- The server bar shows whether the active job and area are in logic. Hover for available local checks.
- Game names in the tracker, server bar, and applicable item messages follow the client's language.
- The trap pool contains 26 FFXIV memes. The popup varies in size and position.
- ARR cap items label both the class and its job upgrades.
- Use the matching APWorld to generate a seed.
- The APWorld requires Archipelago $($worldManifest.minimum_ap_version) or later.
"@
    [IO.File]::WriteAllText((Join-Path $output 'ReleaseNotes.md'), "$notes`n", $utf8)
    $assets = @('latest.zip', 'ArchipelagoXIVNewChar.json', 'ffxiv_new_char.apworld',
                'ArchipelagoXIVNewCharRep.json', 'ReleaseNotes.md')
    $checksums = foreach ($asset in $assets) {
        $hash = (Get-FileHash -LiteralPath (Join-Path $output $asset) -Algorithm SHA256).Hash.ToLowerInvariant()
        "$hash  $asset"
    }
    [IO.File]::WriteAllText((Join-Path $output 'SHA256SUMS.txt'), ($checksums -join "`n") + "`n", $utf8)
    Write-Host "Validated release bundle at $output"
}
finally { Pop-Location }
