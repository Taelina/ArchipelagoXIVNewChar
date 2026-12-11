"""Run progression tests and generate every cutoff with a packaged APWorld."""

import argparse
import os
from pathlib import Path
import runpy
import shutil
import sys
import tempfile
import unittest


GOALS = {
    "prototype": "Denn the Orcatoothed",
    "ultima_weapon": "Ultima Weapon",
    "pre_heavensward": "Vishap",
    "heavensward": "King Thordan",
    "pre_stormblood": "Grynewaht",
    "stormblood": "Shinryu",
    "pre_shadowbringers": "Elidibus",
    "shadowbringers": "Hades",
    "pre_endwalker": "Lunar Ifrit",
    "endwalker": "Zenos viator Galvus",
    "pre_dawntrail": "Giant Colibri",
    "dawntrail": "Queen Eternal",
    "pre_evercold": "Thrall Subjugator",
}


def verify_multiworld(generate, output_world, work):
    from worlds.ffxiv_new_char import JOB_TRACK_BY_ITEM
    from worlds.ffxiv_new_char.catalog import NATIVE_REQUIREMENTS

    starters = ("marauder", "gladiator", "conjurer")
    scenarios = (
        (1, ("pre_stormblood", "pre_heavensward", "pre_shadowbringers")),
        (7, ("pre_evercold", "shadowbringers", "endwalker")),
    )
    for seed_number, goals in scenarios:
        case = work / f"multiworld-{seed_number}"
        players = case / "players"
        players.mkdir(parents=True)
        for index, (starter, goal) in enumerate(zip(starters, goals, strict=True), 1):
            (players / f"slot-{index}.yaml").write_text(f"""name: FFXIV{index}
game: FFXIV New Character
FFXIV New Character:
  starting_class: {starter}
  goal: {goal}
  fates_per_zone: 2
  crafting_checks: 24
  gathering_checks: 16
  fishing_checks: 6
  optional_duty_preset: all
  progression_balancing: 50
""", encoding="utf-8")
        sys.argv[1:] = ["--player_files_path", str(players), "--outputpath", str(case / "output"),
                        "--seed", str(seed_number), "--spoiler", "0"]
        args, seed = generate.main()
        multiworld = output_world.main(args, seed)
        for world, goal in zip(multiworld.get_game_worlds("FFXIV New Character"), goals, strict=True):
            victory = world.locations[world.goal].name
            if not victory.endswith(GOALS[goal]):
                raise RuntimeError(f"Three-player seed {seed_number}: unexpected victory {victory}")
        if not multiworld.can_beat_game() or not list((case / "output").glob("*.zip")):
            raise RuntimeError(f"Three-player seed {seed_number}: no beatable room archive")
        remote = [location.item for location in multiworld.get_filled_locations()
                  if location.player != location.item.player]
        if not any(item.name in NATIVE_REQUIREMENTS for item in remote) or not any(
            item.name in JOB_TRACK_BY_ITEM
            and JOB_TRACK_BY_ITEM[item.name][0] != multiworld.worlds[item.player].route.job
            for item in remote
        ):
            raise RuntimeError(f"Three-player seed {seed_number}: missing cross-world duty or job rewards")
        if not any(item.name in multiworld.worlds[item.player].region_keys for item in remote):
            raise RuntimeError(f"Three-player seed {seed_number}: missing cross-world region rewards")
        print(f"Verified three-player seed {seed_number}: {len(remote)} cross-world rewards", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archipelago", type=Path)
    parser.add_argument("--goal", choices=GOALS, action="append", help="Limit generation to selected goals")
    parser.add_argument("--multiworld-only", action="store_true", help="Generate the three-player regression rooms")
    args = parser.parse_args()
    checkout = args.archipelago.resolve()
    repo = Path(__file__).resolve().parents[1]
    package = checkout / "worlds/ffxiv_new_char.apworld"
    shutil.copyfile(repo / "dist/ffxiv_new_char.apworld", package)
    sys.path.insert(0, str(checkout))
    os.chdir(checkout)

    os.environ["SKIP_REQUIREMENTS_UPDATE"] = "1"
    os.environ["AP_TEST_WORLDS"] = "ffxiv_new_char"
    sys.argv[1:] = []

    from Utils import __version__, version_tuple
    from worlds import failed_world_loads
    from worlds.AutoWorld import AutoWorldRegister
    from worlds.Files import APWorldContainer

    manifest = APWorldContainer(package)
    manifest.read()
    if manifest.minimum_ap_version != version_tuple:
        raise RuntimeError(f"Run against the APWorld minimum release {manifest.minimum_ap_version}; "
                           f"the checkout reports {__version__}.")
    if manifest.game not in AutoWorldRegister.world_types:
        raise RuntimeError(f"Archipelago did not load the packaged world: "
                           f"{failed_world_loads.get(manifest.game, manifest.game)}")
    print(f"Verified the APWorld loads on Archipelago {__version__}", flush=True)

    tests = runpy.run_path(str(repo / "tests/test_progression.py"))

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests["ProgressionTests"])
    if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
        return 1

    import Generate
    import Main
    from worlds.ffxiv_new_char.catalog import FILLER
    from worlds.ffxiv_new_char.production import PRODUCTION_KINDS

    with tempfile.TemporaryDirectory(prefix="apxiv-verify-") as work:
        goals = () if args.multiworld_only else args.goal or GOALS
        cases = [(goal, "default", "marauder", "all") for goal in goals]
        cases.extend((goal, "no-production", "marauder", "all")
                     for goal in ("ultima_weapon", "pre_evercold") if goal in goals)
        cases.extend((goal, "sparse", starter, "all")
                     for goal in ("ultima_weapon", "pre_heavensward") if goal in goals
                     for starter in ("marauder", "archer", "gladiator"))
        if "pre_heavensward" in goals:
            cases.append(("pre_heavensward", "extreme-and-savage", "marauder", "all"))
        if "pre_shadowbringers" in goals:
            cases.append(("pre_shadowbringers", "ultimate", "marauder", "all"))
        if "shadowbringers" in goals:
            cases.extend(("shadowbringers", preset, starter, preset) for preset, starter in (
                ("tank_only", "marauder"), ("healer_only", "arcanist"), ("melee_dps_only", "lancer"),
                ("magic_dps_only", "arcanist"), ("physical_ranged_dps_only", "archer"),
            ))
            cases.append(("shadowbringers", "job-lists", "arcanist", "all"))
        for goal, variant, starter, job_preset in cases:
            production = variant not in ("no-production", "sparse")
            high_difficulty = variant == "extreme-and-savage"
            ultimate = variant == "ultimate"
            label = f"{goal} ({variant}, {starter})"
            case = Path(work) / f"{goal}-{variant}-{starter}"
            players = case / "players"
            players.mkdir(parents=True)
            difficulty_options = "  extreme_duties: true\n  savage_duties: true\n" if high_difficulty else ""
            if ultimate:
                difficulty_options = "  ultimate_duties: true\n"
            job_options = "  include_jobs: [ACN, MIN, FSH]\n  exclude_jobs: [smn, fsh]\n" if variant == "job-lists" else ""
            (players / "slot.yaml").write_text(f"""name: FFXIV
game: FFXIV New Character
FFXIV New Character:
  starting_class: {starter}
  job_preset: {job_preset}
  goal: {goal}
  extra_dungeons: 0
  fates_per_zone: {0 if variant == "sparse" else 2}
  crafting: {str(production).lower()}
  gathering: {str(production).lower()}
  fishing: {str(production).lower()}
  synced_duties: true
  crafting_checks: 24
  gathering_checks: 16
  fishing_checks: 6
  crafting_gathering_progression: false
  recipe_level_unlocks: true
  gathering_target_unlocks: true
  optional_duty_preset: {"none" if variant == "sparse" else "all"}
{difficulty_options}{job_options}""", encoding="utf-8")
            seed_number = 48 if variant == "sparse" else 2 if goal == "pre_heavensward" else 1
            sys.argv[1:] = ["--player_files_path", str(players), "--outputpath", str(case / "output"),
                            "--seed", str(seed_number), "--spoiler", "0"]
            ap_args, seed = Generate.main()
            multiworld = Main.main(ap_args, seed)
            world = multiworld.worlds[1]
            if variant == "job-lists" and set(world.fill_slot_data()["allowed_jobs"]) != {"ACN", "SCH", "MIN"}:
                raise RuntimeError(f"{label}: generated jobs outside the requested pool")
            victory = world.locations[world.goal].name
            if not victory.endswith(GOALS[goal]) or not multiworld.can_beat_game():
                raise RuntimeError(f"{label}: unexpected or unreachable victory {victory}")
            if not list((case / "output").glob("*.zip")):
                raise RuntimeError(f"{label}: generation produced no room archive")
            if not production and any(check["kind"] in PRODUCTION_KINDS for check in world.checks):
                raise RuntimeError(f"{label}: generated disabled production checks")
            extremes = {title for title in world.duty_unlocks
                        if title.endswith(" (Extreme)") or title.startswith("The Minstrel's Ballad:")}
            savages = {title for title in world.duty_unlocks if " (Savage)" in title}
            ultimates = {title for title in world.duty_unlocks if title.endswith(" (Ultimate)")}
            if (bool(extremes) != high_difficulty or bool(savages) != high_difficulty
                    or bool(ultimates) != ultimate):
                raise RuntimeError(f"{label}: unexpected optional duty difficulty selection")
            rewards = [location.item for location in world.locations.values()]
            if any(item.name == FILLER or not (item.advancement or item.trap) for item in rewards):
                raise RuntimeError(f"{label}: generated a reward other than an unlock or trap")
            print(f"Verified {label}: {len(world.checks)} checks, "
                  f"{sum(item.trap for item in rewards)} traps, {victory}", flush=True)
        if args.multiworld_only or not args.goal:
            verify_multiworld(Generate, Main, Path(work))
    return 0


if __name__ == "__main__":
    sys.exit(main())
