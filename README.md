# ArchipelagoXIVNewChar

An Archipelago randomizer for a fresh Final Fantasy XIV character, with goals from A Realm Reborn through Dawntrail. The Dalamud plugin tracks your unlocks and sends completed checks to your multiworld.

## Install the Dalamud plugin

1. Launch FFXIV through XIVLauncher with Dalamud enabled. In game, type `/xlsettings`.
2. Open **Experimental**, find **Custom Plugin Repositories**, and paste this URL into an empty row.

   ```text
   https://raw.githubusercontent.com/Taelina/ArchipelagoXIVNewChar/master/ArchipelagoXIVNewCharRep.json
   ```

3. Click **+**, enable the new entry, and click **Save and Close**.
4. Open `/xlplugins`, search for **ArchipelagoXIVNewChar** under **Available Plugins**, and click **Install**. If the plugin does not appear, close and reopen the installer and check that the repository entry is enabled.
5. Type `/apxiv` to open the tracker. If you have the old **FFXIV New Character Randomizer** (`SamplePlugin`) installed, disable it before enabling this version. The plugin imports legacy settings on first launch when its own configuration does not exist.

[XIVLauncher setup](https://goatcorp.github.io/) · [Dalamud plugin installer help](https://goatcorp.github.io/faq/dalamud_troubleshooting.html#q-how-do-i-installenable-plugins) · [GitHub releases](https://github.com/Taelina/ArchipelagoXIVNewChar/releases)

## Generate and host a seed

The person generating the multiworld needs to install the APWorld. Players joining an existing room can skip to **Connect in game**.

1. Use Archipelago 0.6.8 or later. Download `ffxiv_new_char.apworld` from the same release as the plugin, then select **Install APWorld** in the Archipelago Launcher and choose the downloaded file. Replace the APWorld from v0.16.0 if you already installed it.
2. Copy `prototype.yaml` into Archipelago's `Players` folder. Choose a unique player `name`, set `starting_class`, and pick a `goal` from the table below. The game name in the YAML is `FFXIV New Character`.
3. Use **Generate** in the Archipelago Launcher. Host the resulting seed ZIP through Archipelago or start a local server. Give the player their slot name, server address with port, and room password if one is set.

In multiworlds, job and duty unlocks can come from other players after their native prerequisites are reachable in an earlier progression sphere. The generator keeps a safe local placement when an exchange would send an unlock too early.

[Download the matching release](https://github.com/Taelina/ArchipelagoXIVNewChar/releases/latest) · [YAML template](prototype.yaml) · [Archipelago setup guide](https://archipelago.gg/tutorial/Archipelago/setup_en)

## Connect in game

1. Create a fresh FFXIV character with the starting class in your slot's YAML and log in.
2. Open `/apxiv`, enter the server address or the hosted room page URL, your exact slot name, and the password if required. Click **Connect**. Bare remote addresses use secure WebSockets automatically, and loopback addresses use `ws://`. For a self-hosted remote server using plain WebSockets, enter its explicit `ws://` address. The first successful connection binds the slot to that character.
3. Use **Checks** to find available MSQ and job quests alongside other checks across unlocked areas and duties. Job quests show their required job and level, including quests you can switch jobs to do. Other checks use your current job and level. **Unlocks** lists what you have received. Keep the plugin connected for repeatable checks. **Validate level cap** in **Settings** lets you waive the upper cap locally. The seed's synced-duty rule still applies.

If connection fails, use the room's **Connect** host and port and the exact slot name. The status in `/apxiv` shows the current connection stage or refusal. Open `/xllog` for connection history, errors, and gameplay warnings. Enable **PvP Team** in your chat tab's log filters to see your Archipelago team's item sends and your slot's receipts. These messages appear in your own chat log.

For source builds and release packaging, see the [release guide](docs/RELEASING.md). The [project plan](PLAN.md) covers the original ARR design.

## Goals

| YAML goal | Randomized route | Victory check |
| --- | --- | --- |
| `ultima_weapon` | Base ARR story and class/job checks through Ultima Weapon | Defeat Ultima Weapon |
| `pre_heavensward` | Base route plus ARR patch quests, story duties, and Crystal Tower through Vishap | Defeat Vishap and complete the current **The Steps of Faith** quest |
| `heavensward` | ARR transition quests and the 3.0 story through Azys Lla | Defeat King Thordan in **The Singularity Reactor** |
| `pre_stormblood` | Heavensward patch story through the final solo battle | Defeat Grynewaht and complete **Fly Free, My Pretty** |
| `stormblood` | Stormblood 4.0 story through Ala Mhigo and The Royal Menagerie | Defeat Shinryu in **The Royal Menagerie** |
| `pre_shadowbringers` | Stormblood patch story through its final solo battle | Defeat Elidibus and complete **A Requiem for Heroes** |
| `shadowbringers` | Shadowbringers 5.0 story through Amaurot and The Dying Gasp | Defeat Hades in **The Dying Gasp** |
| `pre_endwalker` | Shadowbringers patch story through its final solo battle | Defeat Lunar Ifrit and complete **Death Unto Dawn** |
| `endwalker` | Endwalker 6.0 story through the final duel | Defeat Zenos and complete **Endwalker** |
| `pre_dawntrail` | Endwalker patch story through the last 6.55 MSQ battle | Defeat Giant Colibri and complete **The Game Is Afoot** |
| `dawntrail` | Dawntrail 7.0 story through the final trial | Defeat Queen Eternal in **The Interphos** |
| `pre_evercold` | Dawntrail patch story through the last 7.56 MSQ battle | Defeat Thrall Subjugator and complete **A Rush of Cold Wind** |
| `prototype` | Sastasha and up to two sampled additional dungeons via `extra_dungeons` | Defeat the last selected dungeon's final boss |

The full routes randomize modeled region access, the native Duty Finder unlock checks, and boss encounters. Each duty needs its entrance region key and its own duty key. Cape Westwind and The Steps of Faith are solo quest battles. Their quest completions record the clears. Synced-only applies to the party and alliance duties in the seed. For repeated Soulcounter and Coeurl encounters, start the instance from the beginning so the tracker can distinguish their order.

Full ARR seeds include the opening MSQ branch of the selected class and all eligible ARR class/job quests. Choose the MSQ Grand Company branch with `grand_company` (`maelstrom`, `twin_adder`, or `immortal_flames`). Set `fishing: false` to omit the Fisher track and its quests. A class and its upgrades share one cap, including Arcanist, Summoner, and Scholar. Quest rows and native predecessors come from the [FFXIV game-data sheets](https://github.com/xivapi/ffxiv-datamining/tree/5d45773d35a859bf2ea25c20616554cb508bc5ae/csv/en).

The tracker detects quests, native Duty Finder unlocks, main Aetheryte attunements, FATE rewards, personal item production, and boss encounters. Stay connected for FATEs, crafting, gathering, fishing, and boss clears. Quests, native dungeon access, and previously attuned Aetherytes can be recovered after reconnect once their Archipelago gates open.

The connected tracker requests Archipelago's data package for item and location names and follows live room packets for check and item updates. The Checks tab defaults to all available checks across unlocked jobs and areas. Use the job and category filters to narrow the list, or select **Current job** to follow the job you have equipped. The Jobs column shows which jobs meet each check's level and seed cap.

The **Archipelago XIV** server-bar entry shows whether your current job and area are in logic. Hover over the diamond to see available checks in your current area or duty and which unlocked jobs can do them. Use `/apxiv` for the full list.

The tracker uses your FFXIV client language for game names it can look up, including regions, quests, Aetherytes, duties, and crafting and gathering targets. Checks without a matching game name use the seed label. Check search accepts localized and original names.

Open **Room** in `/apxiv` to see the server's roster, goal statuses, and check totals. A direct server connection requests your team's totals on join. **Refresh totals** updates that snapshot, and your own total updates as the server confirms checks. Archipelago echoes each totals request as `!status` in its chat. Connecting with a hosted room page also loads totals for other teams when the host provides them. [Archipelago server commands](https://github.com/ArchipelagoMW/Archipelago/blob/0.6.8/MultiServer.py#L1128-L1143) · [WebHost room API](https://github.com/ArchipelagoMW/Archipelago/blob/0.6.8/WebHostLib/api/room.py)

[Battles and Duty Support](https://na.finalfantasyxiv.com/game_manual/dutysupport/) / [Ultima Weapon trial changes](https://na.finalfantasyxiv.com/lodestone/topics/detail/c73cd284013587066d8f9e697fab1db9f007372c/) / [Steps of Faith changes](https://na.finalfantasyxiv.com/lodestone/topics/detail/5130fef15f5ffc6a72fd818eb1843a592e39b93c)

## Starting classes

Each class opens its starting capital and first questing zone and starts with a level cap of 5. The remaining classes, including Rogue, unlock through guild enrollment. Use `starting_class` with these YAML values. [FFXIV character creation manual](https://na.finalfantasyxiv.com/game_manual/start/)

| YAML class | Open at start |
| --- | --- |
| `marauder`, `arcanist` | Limsa Lominsa and Middle La Noscea |
| `lancer`, `archer`, `conjurer` | Gridania and Central Shroud |
| `gladiator`, `pugilist`, `thaumaturge` | Ul'dah and Central Thanalan |

ARR classes and their upgrades share one cap. The Archipelago items and in-game tracker show the full family, such as `ACN / SMN / SCH +5 Levels` and `ROG / NIN +5 Levels`. If your YAML names individual cap items in starting inventory or plando, use the new names.

### Job selection

Use `job_preset` to choose `all` (the default), `tank_only`, `healer_only`, `melee_dps_only`, `magic_dps_only`, or `physical_ranged_dps_only`. A role preset filters regular combat jobs. Crafting, gathering, and fishing keep their own toggles. Limited jobs require `job_preset: all` and their own opt-ins.

Use `include_jobs` as an explicit allowlist across combat and production, or leave it empty to allow every job covered by your settings. Use `exclude_jobs` to remove individual jobs. Both lists accept class and job abbreviations, such as `ACN`, `SCH`, and `MIN`, and exclusions take precedence. Listing a base class includes its eligible upgrades. Excluding a base class removes its whole family. Each retained upgrade still uses its shared base-class cap and must meet its native unlock requirements.

```yaml
FFXIV New Character:
  starting_class: arcanist
  job_preset: healer_only
  include_jobs: [SCH, MIN]
```

This seed starts as Arcanist, keeps Scholar and Miner, and leaves Summoner out. The starting class must have an eligible upgrade in your selection. Incompatible combinations produce a generation error.

MSQ, FATE, and duty checks can use any enabled combat job with the required unlocks and cap. Class, job, and role quests keep their own job requirements. Limited jobs can earn FATE and eligible duty credit under the game's job restrictions. The local level-validation override waives the upper cap check. Your active job still needs the cap required by the check, and seeds with synced duties still require a synced clear. Generate a new seed to enable shared combat checks in your room. [Blue Mage job guide](https://na.finalfantasyxiv.com/jobguide/bluemage/) · [Beastmaster job guide](https://na.finalfantasyxiv.com/jobguide/beastmaster)

## ARR overworld

The full ARR goals include all 17 field zones and the 25 base-game main Aetherytes. The pre-Heavensward goal adds the Gold Saucer and Wolves' Den Pier Aetherytes and the three original housing ward entrance quests. Housing districts have Aethernet shards. The attunement checks cover main teleport crystals. The short prototype applies the same quota to its smaller set of field zones.

Region rewards require an unlocked combat job with enough randomized level cap for entry, a route from the selected starting city through unlocked regions, and any native story or travel prerequisite. For example, Northern Thanalan requires a cap of 40, and Tuliyollal requires a cap of 90 and the Dawntrail departure from Old Sharlayan. The generator verifies reward timing again after multiworld progression balancing.

Set `fates_per_zone` to one number from 0 to 20. The same quota applies to every field zone in the seed. It defaults to 3, and 0 disables FATE checks everywhere. A successful personal FATE completion fills one slot in its zone, and repeats count.

```yaml
FFXIV New Character:
  starting_class: marauder
  goal: pre_heavensward
  fates_per_zone: 2
```

CI generates both ARR goals on Archipelago 0.6.8 with two FATE checks per field zone.

## Heavensward

Both Heavensward goals add level 60 progression, the intervening story and class/job quests, six FATE zones, ten main Aetherytes, and recipes, materials, and fish available by the selected cutoff. Dark Knight, Machinist, and Astrologian each receive their first cap of 35 after their native job unlock in Ishgard. Later items add five levels.

The `heavensward` cutoff includes the story Duties through King Thordan and allows The Dusk Vigil as an optional duty. The `pre_stormblood` cutoff includes the patch MSQ duties, Alexander normal and Savage, the Shadow of Mhach alliance raids, the Warring Triad, and the optional dungeons and trials. Baelsar's Wall is a required dungeon on this route. The final goal is credited through the quest that contains the solo Grynewaht fight. [The Singularity Reactor](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/12c172943bc/) · [Patch 3.56 notes](https://eu.finalfantasyxiv.com/lodestone/topics/detail/f671000fab3420234b2513fd628d897503fcbb06) · [Fly Free, My Pretty](https://ffxiv.gamerescape.com/wiki/Fly_Free,_My_Pretty)

## Stormblood

Both routes add level 70 progression, Stormblood MSQ and job quests, six FATE zones, and the recipes, mining and botany materials, rod-fishing targets, and spearfishing targets available by the selected cutoff. The base route adds 14 main Aetherytes. The patch route adds the Doman Enclave and Dhoro Iloh attunements. Spearfishing uses the `fishing` toggle and `fishing_checks` budget and requires the native spearfishing unlock quest.

The base cutoff includes eight required story duties and the optional Shisui of the Violet Tides. The late cutoff includes the patch MSQ duties and can include all 61 Stormblood duties, including Omega normal and Savage, Return to Ivalice, the Four Lords, and the two Ultimates. The final solo battle is credited through its quest completion. [The Royal Menagerie](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/13be0500007/) · [A Requiem for Heroes](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/4e3ff3ab391/)

Samurai and Red Mage receive an initial cap of 55 after their native unlock quests. Eureka and Heaven-on-High use separate game systems outside this catalog.

## Shadowbringers

Both routes add level 80 progression, six FATE zones, 17 main Aetherytes, and new recipes, gathering materials, rod-fishing targets, and spearfishing targets. Gunbreaker and Dancer receive their first cap of 65 after their native unlock quests.

The MSQ requires one completed combat role quest line before **The Light of Inspiration**. The seed includes all four role lines, the level 80 job quests, and Crystalline Mean deliveries. Their checks accept any native eligible job with the corresponding cap. Fishing facets follow the `fishing` toggle. [The Light of Inspiration](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/34a689b3630/)

The base cutoff adds nine required duties and four eligible optional duties. The patch cutoff adds the later MSQ duties and can include all 56 modeled Shadowbringers duties, including Eden normal and Savage, YoRHa: Dark Apocalypse, the Sorrow of Werlyt trials, and The Epic of Alexander. Lunar Ifrit is credited through the final quest turn-in. Bozja, Delubrum Reginae, and the Diadem use separate game systems outside this catalog. [The Dying Gasp](https://na.finalfantasyxiv.com/lodestone/playguide/db/duty/6b31d339381/) · [Death Unto Dawn](https://na.finalfantasyxiv.com/shadowbringers/patch_5_5)

## Endwalker

Both routes add level 90 progression, six FATE zones, 18 main Aetherytes, and new production targets. Sage and Reaper receive an initial cap of 75 after their native unlock quests. The role and Studium quest lines use their eligible native jobs, and the fishing faculty follows the `fishing` toggle.

The base route includes The Final Day and credits the duel with Zenos through the **Endwalker** quest turn-in. The patch route includes the trials through Zeromus and ends with the Giant Colibri solo fight. Optional duties include Pandæmonium normal and Savage, Myths of the Realm, the two Ultimates, Asura, and Variant and Criterion dungeons. Variant bosses are tracked by encounter, and any route ending qualifies for Criterion access when both duties are in the seed. Eureka Orthos and Island Sanctuary use separate game systems outside this catalog. [Endwalker quest](https://ffxiv.consolegameswiki.com/wiki/Endwalker_(Quest)) · [The Game Is Afoot](https://na.finalfantasyxiv.com/lodestone/playguide/db/quest/e972768b2d9/)

## Dawntrail

Both routes add level 100 progression, six FATE zones, the main teleport crystals, and personal production checks. Viper and Pictomancer unlock at cap 85. Role quests and Wachumeqimeqi deliveries use their eligible jobs, and fishing deliveries follow the `fishing` toggle.

The late route includes the patch MSQ duties, Arcadion normal and Savage, the Echoes of Vana'diel alliance raids, Variant and Criterion, and the optional trials. **A Rush of Cold Wind** records the final solo battle on quest completion. The patch route stops at that fight, so the subsequent story quests are beyond its cutoff. [Patch 7.56 notes](https://na.finalfantasyxiv.com/lodestone/topics/detail/a8a526ad64db45c8ca8d1c7fdcce8a5eedaa18bc/) · [Dawntrail duty catalog](ffxiv_new_char/dt_duties.json)

`beastmaster: true` adds the eligible level 1–50 Beastmaster quests and caps in `pre_evercold`. It defaults to `false`. Its checks cannot hold other progression. The Crucible of the Unbroken, the Occult Crescent, Cosmic Exploration, and Pilgrim's Traverse use separate game systems outside this catalog.

Dawntrail's recipe and gathering exports use the item introduction patch when a source row lacks patch metadata. This can affect whether a target appears in the 7.0 or patch route.

## Blue Mage

`blue_mage` defaults to `false`. Set it to `true` to add its native unlock, eligible job quests, and cap items from the pre-Shadowbringers cutoff onward. Blue Mage starts at cap 6 and can reach 50, 70, or 80 depending on the cutoff. Its checks can award its own cap items or filler, and the main story and other progression are available without playing it. Individual Masked Carnivale stages are outside the duty catalog. [Blue Mage patch notes](https://na.finalfantasyxiv.com/lodestone/topics/detail/97afed7c0efbbe8260755f948d0cf2b912d71121)

## Optional duties

`optional_duty_preset` accepts `none` (the default), `dungeons`, `trials`, `raids`, or `all`. Use the include and exclude lists to change individual selections. Exclusion takes precedence. The Ultima Weapon cutoff allows the six optional dungeons available before the story ends. The pre-Heavensward cutoff makes the rest of the optional ARR catalog eligible. See the [ARR catalog](ffxiv_new_char/optional_duties.py), [Heavensward catalog](ffxiv_new_char/heavensward.py), [Stormblood catalog](ffxiv_new_char/stormblood.py), [Shadowbringers catalog](ffxiv_new_char/shadowbringers.py), [Endwalker catalog](ffxiv_new_char/endwalker.py), and [Dawntrail catalog](ffxiv_new_char/dawntrail.py).

`extreme_duties`, `savage_duties`, and `ultimate_duties` each default to `false`. A disabled category stays out of the seed even with the `all` preset or an explicit include. Set an option to `true` to add its eligible duties, even with the `none` preset. Extreme includes The Minstrel’s Ballad trials. Savage includes Savage raids and Criterion Savage. Ultimates still require any Savage clears the game uses to unlock them. Use the exclusion list to skip individual duties from an enabled category. Generate a new seed to apply these settings.

```yaml
FFXIV New Character:
  goal: pre_heavensward
  optional_duty_preset: dungeons
  extreme_duties: false
  savage_duties: false
  ultimate_duties: false
  include_optional_duties:
    - Battle on the Big Bridge
    - The Final Coil of Bahamut - Turn 4
  exclude_optional_duties:
    - Amdapor Keep (Hard)
  synced_duties: true
```

Each selected duty adds a native Duty Finder unlock check, one item for access to the whole duty, and checks for its encounters. Coil turns without a conventional boss award a check on instance completion. The game still requires its usual quests and prior duty clears. The goal and its required MSQ duties are fixed by the selected route. Synced-only applies to the selected optional duty encounters as well. [ARR patch duty listings](https://na.finalfantasyxiv.com/lodestone/topics/detail/5d677f92bbe71478ffaccd9972735b3d4280abe6)

## Crafting and gathering

The catalog covers the eight crafting classes' recipes and the materials on mining and botany nodes through the selected cutoff. Listed gathering and fishing targets are specific to their source zone. Receive the corresponding job's first Archipelago unlock, then complete the item yourself on that class and in the listed zone while connected. The tracker uses successful synthesis, gathering, or fishing events. Region, permit, and level gates still apply.

```yaml
FFXIV New Character:
  goal: pre_heavensward
  crafting: true
  gathering: true
  fishing: true
  crafting_checks: 24
  gathering_checks: 16
  fishing_checks: 6
  crafting_gathering_progression: false
  recipe_level_unlocks: false
  gathering_target_unlocks: false
```

Each count is a seed-wide total. Archipelago samples distinct targets from the catalog at the selected goal cutoff. Use `0` to skip the item checks in a category or `all` for every eligible target. Counts above the available total include all eligible targets. Table Salt is the short prototype's only crafting target.

The three switches are independent. Set `crafting: false` to remove crafting classes, their quests, and recipe checks. Set `gathering: false` to remove Miner and Botanist, their quests, and material checks. Set `fishing: false` to remove Fisher, its quests, and fishing and spearfishing checks. `crafting_gathering_progression` controls reward placement on enabled item checks. It defaults to `false`, which keeps advancement items out of those checks for all players in the multiworld. Class quests follow the usual progression rules.

Enable `recipe_level_unlocks` for shared recipe permits in ten-level bands. Enable `gathering_target_unlocks` for one permit per selected mining or botany material, shared by its checks across zones. The permits gate Archipelago check credit alongside the usual job and zone rules. FFXIV recipes and nodes remain available for normal gameplay.

Every reward slot left after unlocks receives a cosmetic trap. Older YAMLs can still contain `trap_percentage`, which generation now ignores. Each trap picks one of 26 FFXIV memes and displays it for four seconds at a random position and size within the game window. The joke is recorded in `/xllog`. Open **Settings** in `/apxiv` and click **Test meme trap** to preview one locally. Use **Show trap images** to switch received traps to text toasts. A failed image download also shows a text toast.

The images are drawn from Imgflip and FFXIV community forum posts. [Imgflip FFXIV](https://imgflip.com/tag/ffxiv) · [Imgflip FF14](https://imgflip.com/tag/ff14) · [Meme thread](https://forum.square-enix.com/ffxiv/threads/481919-Meme-thread) · [Funniest FFXIV memes](https://forum.square-enix.com/ffxiv/threads/347157-Funniest-FFXIV-memes%21) · [Final Fantasy XIV Memes](https://forum.square-enix.com/ffxiv/threads/63462-Final-Fantasy-XIV-Memes) · [Why It Empty](https://forum.square-enix.com/ffxiv/showthread.php?p=5646409) · [Role Queue Times](https://forum.square-enix.com/ffxiv/threads/483526) · [Healer Mindset](https://forum.square-enix.com/ffxiv/showthread.php?p=4050112) · [FFXIV Trinity Roles](https://forum.square-enix.com/ffxiv/threads/497910)

The APWorld ships with the recipe and gathering tables. To reproduce them, place the CSV sheets and corresponding patch metadata in one folder, using names such as `Recipe.csv` and `RecipePatches.json`. Then run `python tools/build_arr_production.py <data-directory>`. [Game-data sheets](https://github.com/xivapi/ffxiv-datamining/tree/5d45773d35a859bf2ea25c20616554cb508bc5ae/csv/en) · [Patch metadata](https://github.com/xivapi/ffxiv-datamining-patches/tree/d6397410fa051a8a35827c6b7f97fc59dd00d5e5/patchdata)

## Verify the world

With the APWorld installed in a source checkout of Archipelago, set `PYTHONPATH` to that checkout and run `python tests/test_progression.py` using Archipelago's supported Python environment. The tests cover a valid placement, circular progression gates, premature rewards, sampled dungeon progression, both ARR cutoffs for each starting class, quest variants, shared job caps, region and duty gates, overworld check coverage, item production gates and placement rules, and the Stormblood duty, job and fishing cutoffs.

[Archipelago World API](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/world%20api.md) / [Network protocol](https://github.com/ArchipelagoMW/Archipelago/blob/main/docs/network%20protocol.md)
