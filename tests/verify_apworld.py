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

    with tempfile.TemporaryDirectory(prefix="apxiv-verify-") as work:
        for goal in args.goal or GOALS:
            case = Path(work) / goal
            players = case / "players"
            players.mkdir(parents=True)
            (players / "slot.yaml").write_text(f"""name: FFXIV
game: FFXIV New Character
FFXIV New Character:
  starting_class: marauder
  goal: {goal}
  extra_dungeons: 0
  fates_per_zone: 2
  fishing: true
  synced_duties: true
  crafting_checks: 24
  gathering_checks: 16
  fishing_checks: 6
  crafting_gathering_progression: false
  recipe_level_unlocks: true
  gathering_target_unlocks: true
  trap_percentage: 10
  optional_duty_preset: all
""", encoding="utf-8")
            seed_number = 2 if goal == "pre_heavensward" else 1
            sys.argv[1:] = ["--player_files_path", str(players), "--outputpath", str(case / "output"),
                            "--seed", str(seed_number)]
            ap_args, seed = Generate.main()
            multiworld = Main.main(ap_args, seed)
            world = multiworld.worlds[1]
            victory = world.locations[world.goal].name
            if not victory.endswith(GOALS[goal]) or not multiworld.can_beat_game():
                raise RuntimeError(f"{goal}: unexpected or unreachable victory {victory}")
            if not list((case / "output").glob("*.zip")):
                raise RuntimeError(f"{goal}: generation produced no room archive")
            print(f"Verified {goal}: {len(world.checks)} checks, {victory}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
