# AGENTS.md

## Project

Build an Archipelago randomizer for a fresh FFXIV character. The Dalamud plugin binds one character to a slot and shares stable check and item IDs with the APWorld. See [PLAN.md](PLAN.md) for milestones and [README.md](README.md) for setup.

## Seed rules

- Select the starting class in YAML. Start with that class at cap 5, its capital, and its first questing zone.
- Use one unlock item per zone and one per full duty. Record each boss encounter separately. When an encounter has multiple enemies or repeats a boss name, distinguish the encounter and avoid granting several checks for one clear.
- A class unlock includes its job upgrades after their native requirements are met. Those classes and jobs share a cap. A first standalone job item grants access and a cap of its native starting level plus five. Later job items add five levels.
- Check every placement across the multiworld. Every location holding an item must be reachable and each item must be usable when received. Native prerequisites still apply. The native unlock check can award its own unlock.
- Reserve native-gated rewards during fill and progression balancing. Move them across worlds only when the recipient's prerequisites are satisfied in an earlier sphere. Keep final validation after all placement changes.
- Use the starting class's capital and first questing zone as the travel origin. Region rewards require a combat job cap sufficient for entry, an unlocked departure region where applicable, and the native story or travel milestone.
- Stop the seed at the chosen goal. Ultima Weapon ends the base ARR route. Vishap ends the post-ARR route and is credited through the current Steps of Faith solo quest. Exclude content and items after the chosen endpoint.
- King Thordan ends the base Heavensward route. Grynewaht ends the pre-Stormblood route and is credited through Fly Free, My Pretty. Heavensward standalone combat jobs unlock after their native job quests and receive an initial cap of 35.
- Shinryu ends the base Stormblood route. Elidibus ends the pre-Shadowbringers route and is credited through A Requiem for Heroes. Samurai and Red Mage unlock at cap 55. Spearfishing uses the fishing toggle and quota and requires its native unlock quest.
- Hades ends the base Shadowbringers route. Lunar Ifrit ends the pre-Endwalker route and is credited through Death Unto Dawn. Gunbreaker and Dancer unlock at cap 65, and the patch route raises Blue Mage's cap to 70. One of the four combat role finales gates The Light of Inspiration. Role and Crystalline Mean checks use the eligible native jobs and their common cap tracks.
- Zenos ends the base Endwalker route and is credited through the Endwalker quest. Giant Colibri ends the pre-Dawntrail route and is credited through The Game Is Afoot. Sage and Reaper unlock at cap 75. In Variant dungeons, the route endings are separate checks with a shared first boss. Any route ending can qualify for Criterion access.
- Blue Mage is off by default. Eligible Blue Mage quests and cap items are opt-in from the pre-Shadowbringers cutoff onward, and its checks cannot award other progression.
- Queen Eternal ends the base Dawntrail route. Thrall Subjugator ends the pre-Evercold route and is credited through A Rush of Cold Wind. Viper and Pictomancer unlock at cap 85. Beastmaster is opt-in in the pre-Evercold route, caps at 50, and its checks cannot award other progression. Dancing Mad's early ending must never grant the final check.
- Include eligible MSQ and class/job quests. When adding further expansions, cover individual class/job quests through Shadowbringers. First Aetheryte attunements, FATE quotas per zone, duty bosses, and personal crafting/gathering targets are checks. One global YAML count applies to every FATE zone in the seed. FATE repeats count. One personal craft or gather can satisfy several matching targets.
- Toggle crafting, mining and botany, and fishing independently. Disabling a category removes its item checks, job quests, cap items, and permits. A zero item-check budget leaves enabled jobs and their quests in the seed. Let YAML control synced-only duty credit, production check advancement rewards, and optional duties.
- Extreme, Savage, and Ultimate duties have independent YAML toggles that default to off. Presets and explicit includes respect these toggles. Enabling a difficulty adds eligible duties up to the story cutoff, subject to individual exclusions.
- Filter combat jobs by a YAML role preset and support class/job allowlists and exclusions. Keep the starting class playable and preserve the native Shadowbringers role gate for the selected jobs. Excluded upgrades cannot use the retained base class cap to report checks.
- Sample crafting, gathering, and fishing targets independently using seed-wide YAML counts. Support zero and all for each category. Optional recipe-band permits and material permits gate check credit with the existing job and region rules. Every spare reward slot contains a trap, and traps display once per receipt.

## Client rules

- At completion, validate the active job, level, region, and duty as applicable. Warn about locked content and cap violations. Permit the player to waive the upper level-cap check locally. The seed's synced-duty requirement still applies.
- Credit only personal crafting, gathering, and FATE completions. Production checks require the matching job's first Archipelago unlock. Repeatable activities require a connected completion. Reconcile saved quests and Aetheryte attunements after their gates open. Native Duty Finder unlock checks use the game's persistent unlock flag.
- MSQ, FATEs, and duties can use any eligible unlocked combat job with enough cap. Respect native limited-job restrictions and keep class, job, and role quests on their own job tracks.
- Treat missing evidence of level sync as ineligible on synced-only seeds. Replay confirmed transport submissions safely after reconnect. Preserve compatibility with previously shipped check and item IDs.
- Use local PvP Team chat for item sends across the player's Archipelago team and for the bound slot's receipts. Show self-sends once as “X got their Y.” Put errors, gameplay warnings, and connection diagnostics in the Dalamud log.
- List currently doable checks across unlocked areas, duties, and jobs by default. Allow job and category filters and a current-job toggle. Show which native and seed-unlocked jobs meet each check's level and cap. Load room progress on connection and use TLS by default for bare remote server addresses.
- Before claiming route changes work, run region and progression tests, verify new and existing cutoffs against generated seed data, and distinguish Archipelago integration tests from live FFXIV detector testing.
