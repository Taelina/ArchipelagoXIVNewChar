# FFXIV New Character Randomizer

An Archipelago world and Dalamud client for fresh FFXIV characters. [PLAN.md](PLAN.md) describes the full ARR design.

The [release guide](docs/RELEASING.md) covers the Dalamud installer ZIP, custom repository manifest, and matching APWorld.

## Play an ARR seed

1. Run `python build_apworld.py` and install `dist/ffxiv_new_char.apworld` in Archipelago 0.6.9 or later.
2. Copy [prototype.yaml](prototype.yaml) to the generator's Players folder. Set `goal` to `ultima_weapon` or `pre_heavensward` and generate a room. A seed can fail validation if it puts a key before its native prerequisites.
3. Build the plugin with `dotnet build SamplePlugin.slnx` using the .NET 10 SDK and Dalamud API 15. Load `SamplePlugin/bin/x64/Debug/SamplePlugin.dll` as a Dalamud dev plugin.
4. Log in to a new character created with the YAML's `starting_class`, open `/apxiv`, and connect. The first successful login binds the slot to that character.

| YAML goal | Randomized route | Victory check |
| --- | --- | --- |
| `ultima_weapon` | Base ARR story and class/job checks through Ultima Weapon | Defeat Ultima Weapon |
| `pre_heavensward` | Base route plus ARR patch quests, story duties, and Crystal Tower through Vishap | Defeat Vishap and complete the current **The Steps of Faith** quest |
| `prototype` | Sastasha and up to two sampled additional dungeons via `extra_dungeons` | Defeat the last selected dungeon's final boss |

The full routes randomize modeled region access, the native Duty Finder unlock checks, and boss encounters. Each duty needs its entrance region key and its own duty key. Cape Westwind and The Steps of Faith are solo quest battles. Their quest completions record the clears. Synced-only applies to the party and alliance duties in the seed. For repeated Soulcounter and Coeurl encounters, start the instance from the beginning so the tracker can distinguish their order.

Full ARR seeds include the opening MSQ branch of the selected class and all eligible ARR class/job quests. Choose the MSQ Grand Company branch with `grand_company` (`maelstrom`, `twin_adder`, or `immortal_flames`). Set `fishing: false` to omit the Fisher track and its quests. A class and its upgrades share one cap, including Arcanist, Summoner, and Scholar. Quest rows and native predecessors come from the [FFXIV game-data sheets](https://github.com/xivapi/ffxiv-datamining/tree/5d45773d35a859bf2ea25c20616554cb508bc5ae/csv/en).

The tracker detects quests, native Duty Finder unlocks, main Aetheryte attunements, FATE rewards, personal item production, and boss encounters. Stay connected for attunements, FATEs, crafting, gathering, fishing, and boss clears. Quests and native dungeon access can be recovered after reconnect once their Archipelago gates open.

The connected tracker requests Archipelago's data package for item and location names and follows live room packets for check and item updates. It shows the active job, its seed cap, and which actions need a different job, region, or level. The APWorld supplies job aliases and cap rules. A standalone job can start at any cap allowed by the seed's rules. The shipped APWorld covers ARR.

To follow the whole multiworld, expand **Room tracker** in `/apxiv`, paste the hosted room's tracker link, and click **Load room tracker**. That view polls the host's tracker's public JSON endpoints about once a minute while open, including when you are disconnected from your slot. It shows team, slot, game, check totals, and goal status. A host needs to provide the tracker API for this view. [WebHost tracker API](https://github.com/ArchipelagoMW/Archipelago/blob/main/WebHostLib/api/tracker.py) · [Archipelago network protocol](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/network%20protocol.md)

[Battles and Duty Support](https://na.finalfantasyxiv.com/game_manual/dutysupport/) / [Ultima Weapon trial changes](https://na.finalfantasyxiv.com/lodestone/topics/detail/c73cd284013587066d8f9e697fab1db9f007372c/) / [Steps of Faith changes](https://na.finalfantasyxiv.com/lodestone/topics/detail/5130fef15f5ffc6a72fd818eb1843a592e39b93c)

## Starting classes

Each class opens its starting capital and first questing zone and starts with a level cap of 5. The remaining classes, including Rogue, unlock through guild enrollment. Use `starting_class` with these YAML values. [FFXIV character creation manual](https://na.finalfantasyxiv.com/game_manual/start/)

| YAML class | Open at start |
| --- | --- |
| `marauder`, `arcanist` | Limsa Lominsa and Middle La Noscea |
| `lancer`, `archer`, `conjurer` | Gridania and Central Shroud |
| `gladiator`, `pugilist`, `thaumaturge` | Ul'dah and Central Thanalan |

## ARR overworld

The full ARR goals include all 17 field zones and the 25 base-game main Aetherytes. The pre-Heavensward goal adds the Gold Saucer and Wolves' Den Pier Aetherytes and the three original housing ward entrance quests. Housing districts have Aethernet shards. The attunement checks cover main teleport crystals. The short prototype applies the same quota to its smaller set of field zones.

Set `fates_per_zone` to one number from 0 to 20. The same quota applies to every field zone in the seed. It defaults to 3, and 0 disables FATE checks everywhere. A successful personal FATE completion fills one slot in its zone, and repeats count.

```yaml
FFXIV New Character:
  starting_class: marauder
  goal: pre_heavensward
  fates_per_zone: 2
```

With two FATE checks configured in each of the 17 zones, seed **1** was generated and verified for both ARR goals on Archipelago 0.6.9.

## Optional ARR duties

`optional_duty_preset` accepts `none` (the default), `dungeons`, `trials`, `raids`, or `all`. Use the include and exclude lists to change individual selections. Exclusion takes precedence. The Ultima Weapon cutoff allows the six optional dungeons available before the story ends. The pre-Heavensward cutoff allows all 51 optional duties, including the extreme trials and all Coil turns. Use the titles in the [optional duty catalog](ffxiv_new_char/optional_duties.py).

```yaml
FFXIV New Character:
  goal: pre_heavensward
  optional_duty_preset: dungeons
  include_optional_duties:
    - Battle on the Big Bridge
    - The Final Coil of Bahamut - Turn 4
  exclude_optional_duties:
    - Amdapor Keep (Hard)
  synced_duties: true
```

Each selected duty adds a native Duty Finder unlock check, one item for access to the whole duty, and checks for its encounters. Coil turns without a conventional boss award a check on instance completion. The game still requires its usual quests and prior duty clears. The goal and its required MSQ duties are fixed by the selected route. Synced-only applies to the selected optional duty encounters as well. [ARR patch duty listings](https://na.finalfantasyxiv.com/lodestone/topics/detail/5d677f92bbe71478ffaccd9972735b3d4280abe6)

## ARR crafting and gathering

The catalog covers the eight crafting classes' ARR recipes and the materials on ARR mining and botany nodes. Listed gathering and fishing targets are specific to their source zone. Complete the item yourself on the listed class and in the listed zone while connected. The tracker uses successful synthesis, gathering, or fishing events. The usual job, region, and level gates apply. The Ultima Weapon goal uses the base ARR catalog and the pre-Heavensward goal includes ARR patch additions.

```yaml
FFXIV New Character:
  goal: pre_heavensward
  fishing: true
  crafting_checks: 24
  gathering_checks: 16
  fishing_checks: 6
  crafting_gathering_progression: false
  recipe_level_unlocks: false
  gathering_target_unlocks: false
  trap_percentage: 10
```

Each count is a seed-wide total. Archipelago samples distinct targets from the catalog at the selected goal cutoff. Use `0` to skip a category or `all` for every eligible target. Counts above the available total include all eligible targets. The short prototype retains its Table Salt check.

`fishing: false` removes Fisher, its quests, and fishing item checks. `crafting_gathering_progression` defaults to `false` and keeps advancement items out of crafting, mining, botany, and fishing item checks for all players in the multiworld. Set it to `true` to allow progression on those checks. Class quests follow the usual progression rules.

Enable `recipe_level_unlocks` for shared recipe permits in ten-level bands. Enable `gathering_target_unlocks` for one permit per selected mining or botany material, shared by its checks across zones. The permits gate Archipelago check credit alongside the usual job and zone rules. FFXIV recipes and nodes remain available for normal gameplay.

`trap_percentage` turns a share of the slots left after unlocks into cosmetic traps. Each trap posts its joke in Archipelago chat and shows a randomly selected FFXIV meme for four seconds. Click **Test meme trap** in `/apxiv` to preview one locally at any time. If an image fails to load, the plugin shows a text toast. Use **Show trap images** to switch received traps to text toasts, or set `trap_percentage: 0` to disable traps when generating a seed.

The meme pool links to the original images shared on Imgflip and the FFXIV forums. [Minfilia Requiem](https://imgflip.com/i/71owl6) · [Why It Empty](https://forum.square-enix.com/ffxiv/showthread.php?p=5646409) · [Role Queue Times](https://forum.square-enix.com/ffxiv/threads/483526) · [Healer Mindset](https://forum.square-enix.com/ffxiv/showthread.php?p=4050112) · [FFXIV Trinity Roles](https://forum.square-enix.com/ffxiv/threads/497910)

The APWorld ships with the recipe and gathering tables. To reproduce them, place the CSV sheets and corresponding patch metadata in one folder, using names such as `Recipe.csv` and `RecipePatches.json`. Then run `python tools/build_arr_production.py <data-directory>`. [Game-data sheets](https://github.com/xivapi/ffxiv-datamining/tree/5d45773d35a859bf2ea25c20616554cb508bc5ae/csv/en) · [Patch metadata](https://github.com/xivapi/ffxiv-datamining-patches/tree/d6397410fa051a8a35827c6b7f97fc59dd00d5e5/patchdata)

## Verify the world

With the APWorld installed in a source checkout of Archipelago, set `PYTHONPATH` to that checkout and run `python tests/test_progression.py` using Archipelago's supported Python environment. The tests cover a valid placement, circular progression gates, premature rewards, sampled dungeon progression, both ARR cutoffs for each starting class, quest variants, shared job caps, region and duty gates, overworld check coverage, and item production gates and placement rules.

[Archipelago World API](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/world%20api.md) / [Network protocol](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/network%20protocol.md)
