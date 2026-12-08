# FFXIV New Character Randomizer

## ARR design

- A run uses one new FFXIV character. YAML selects its starting class. The starting cap is 5, and the starting capital and its first questing zone are open.
- ARR goals are Ultima Weapon and the final pre-Heavensward boss. The chosen fight is a check and the victory event. End the catalog at that endpoint and exclude content and jobs introduced later.
- Items unlock zones, full duties, and class/job tracks. The first job item grants access and its initial cap, and subsequent items add five levels. A standalone job starting at level X begins with cap X+5. Classes and all their job upgrades share a cap and an unlock. FFXIV's job prerequisites still apply.
- Checks include all eligible MSQ and class/job quests, first Aetheryte attunements, FATEs up to a configurable quota per zone, individual duty bosses, and crafting and gathering targets. Cover individual class/job quests through Shadowbringers when those expansions are added. FATE repeats count. The character must personally craft or gather each target. One action can fulfill several checks for the same target.
- YAML provides synced-only duty credit, optional duty presets and detailed selection, independent fishing and gathering controls, and a switch allowing crafting/gathering to carry goal progression.
- Eligible checks may hold any item. Generation must verify every item location is reachable across the multiworld and that every unlock is usable upon receipt. Include native story, zone, class, job and duty prerequisites. Never treat another reward from the same sphere as already received.
- The plugin warns about locked zones, duties, jobs and excess levels. Validate those gates as applicable at completion. A local level toggle can waive the upper cap. Recover completed quests once their gates open, including quests completed offline. Repeatable activities require a connected completion.

## Milestones

1. Build a small ARR world with one starting route, quests, Aetherytes, FATEs, a shared class/job cap, a multi-boss duty and a crafting objective. Test unreachable placements and item usability at receipt.
2. Connect Dalamud to Archipelago, bind the character, receive items, submit checks, and embed a tracker. Verify state recovery and duplicate handling, then wire in gameplay detection and warnings.
3. Populate the full ARR catalog, verify exact goal cutoffs and option combinations, and complete a mixed-game multiworld playthrough.
