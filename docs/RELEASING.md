# Release the Dalamud plugin

Build the package on Windows with .NET 10, Python, and Dalamud API 15 development libraries installed.

```powershell
pwsh -File .\scripts\Prepare-Release.ps1
```

The script writes `ReleaseData/V0.11.0` for the current version. It verifies the DLL and Dalamud manifest against the release build and checks that the APWorld uses the matching version.

Every branch push runs the same build and packaging checks. Download the `Dalamud-release` artifact from that run in GitHub Actions to get the commit's `latest.zip` and `ffxiv_new_char.apworld`.

| Asset | Purpose |
| --- | --- |
| `latest.zip` | Dalamud plugin installer archive |
| `SamplePlugin.json` | Generated Dalamud plugin manifest |
| `ArchipelagoXIVNewCharRep.json` | Dalamud repository entry pointing to the release |
| `ffxiv_new_char.apworld` | Matching Archipelago world |
| `ReleaseNotes.md` | GitHub release description |
| `SHA256SUMS.txt` | Checksums for the other five assets |

Set the assembly and APWorld versions together and verify the bundle before tagging the release commit on the default branch. The tag uses `V` and the three-part APWorld version, for example `V0.11.0`. The GitHub Actions workflow rebuilds the tag, verifies the checksums, uploads the six assets to the GitHub release, then publishes `ArchipelagoXIVNewCharRep.json` on the default branch.

For a publicly accessible repository, use the raw default-branch URL of `ArchipelagoXIVNewCharRep.json` as the custom Dalamud repository URL. For a private repository, download the release assets using an authorized GitHub account and load the extracted DLL as a Dalamud dev plugin.
