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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archipelago", type=Path)
    parser.add_argument("--goal", choices=GOALS, action="append", help="Limit generation to selected goals")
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
        goals = args.goal or GOALS
        cases = [(goal, "default", "marauder", "all") for goal in goals]
        cases.extend((goal, "no-production", "marauder", "all")
                     for goal in ("ultima_weapon", "pre_evercold") if goal in goals)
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
            production = variant != "no-production"
            high_difficulty = variant == "extreme-and-savage"
            ultimate = variant == "ultimate"
            label = f"{goal} ({variant})"
            case = Path(work) / f"{goal}-{variant}"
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
  fates_per_zone: 2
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
  optional_duty_preset: all
{difficulty_options}{job_options}""", encoding="utf-8")
            seed_number = 2 if goal == "pre_heavensward" else 1
            sys.argv[1:] = ["--player_files_path", str(players), "--outputpath", str(case / "output"),
                            "--seed", str(seed_number)]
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
