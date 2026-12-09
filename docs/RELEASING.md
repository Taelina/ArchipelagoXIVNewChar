# Release the Dalamud plugin

Build the package on Windows with .NET 10, Python, and Dalamud API 15 development libraries installed.

```powershell
pwsh -File .\scripts\Prepare-Release.ps1
```

The script writes `ReleaseData/V0.19.14` for the current version. It verifies the DLL and Dalamud manifest against the release build and checks that the APWorld uses the matching version.

Every branch push runs the same build and packaging checks. Download the `Dalamud-release` artifact from that run in GitHub Actions to get the commit's `latest.zip` and `ffxiv_new_char.apworld`.

| Asset | Purpose |
| --- | --- |
| `latest.zip` | Dalamud plugin installer archive |
| `ArchipelagoXIVNewChar.json` | Generated Dalamud plugin manifest |
| `ArchipelagoXIVNewCharRep.json` | Dalamud repository entry pointing to the release |
| `ffxiv_new_char.apworld` | Matching Archipelago world |
| `ReleaseNotes.md` | GitHub release description |
| `SHA256SUMS.txt` | Checksums for the other five assets |

Set the assembly and APWorld versions together and verify the bundle before tagging the release commit on the default branch. The tag uses `V` and the three-part APWorld version, for example `V0.11.0`. The GitHub Actions workflow rebuilds the tag, verifies the checksums, uploads the six assets to the GitHub release, then publishes `ArchipelagoXIVNewCharRep.json` on the default branch.

For a publicly accessible repository, use the raw default-branch URL of `ArchipelagoXIVNewCharRep.json` as the custom Dalamud repository URL. For a private repository, download the release assets using an authorized GitHub account and load the extracted DLL as a Dalamud dev plugin.

Version 0.15.0 uses the Dalamud internal name `ArchipelagoXIVNewChar`. Disable the previous `SamplePlugin` installation before enabling the new one. On first launch the new plugin imports the existing configuration, including character bindings, if its own config file has not been created.

## Verification

Run `.\scripts\Test-PluginCoverage.ps1` on Windows with the Dalamud development libraries installed. The tests exercise the production assembly using local WebSocket and HTTP servers, simulated Dalamud services, and headless ImGui. The script requires at least 80% line coverage and writes a Cobertura report. CI uploads the report as the `plugin-coverage` artifact. Live gameplay detection still requires an in-game check.

To verify the APWorld, install `tests/requirements.txt`, run `python build_apworld.py`, and pass a dedicated checkout of Archipelago's 0.6.8 release to `python tests/verify_apworld.py <checkout>`. The runner checks that Archipelago loads the world at the minimum version declared in the package, runs the progression suite, and generates a room for every goal. CI runs both suites on pushes and pull requests before tag publication.
