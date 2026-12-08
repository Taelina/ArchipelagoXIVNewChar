"""Run against Archipelago with the prototype APWorld installed."""

import unittest
from argparse import Namespace

from Options import OptionError
from BaseClasses import CollectionState, ItemClassification, MultiWorld
from worlds.ffxiv_new_char import FatesPerZone, FFXIVItem, FFXIVWorld
from worlds.ffxiv_new_char.catalog import (
    BASE_ID, CAP, CUL, DUNGEONS, DUTY_ACCESS, FILLER, GOAL, ITEMS,
    JOB_QUEST, SASTASHA, START_REGIONS, TRAPS, ULTIMA_GOAL, VISHAP_GOAL, WEST,
)
from worlds.ffxiv_new_char.overworld import ATTUNEMENTS, FATE_ZONES, PATCH_ATTUNEMENTS
from worlds.ffxiv_new_char.optional_duties import LEVELING_DUNGEONS, OPTIONAL_DUTIES
from worlds.ffxiv_new_char.production import GATHER_PERMITS, PRODUCTION_KINDS, RECIPE_BANDS
from worlds.ffxiv_new_char.quest_catalog import START_ROUTES, quest_check_id


class ProgressionTests(unittest.TestCase):
    def setUp(self):
        self.setup_world()

    def setup_world(self, extra_dungeons=0, seed=1, goal="prototype", fates=3, company="maelstrom",
                    fishing=True, starting_class="marauder", production_progression=False,
                    duty_preset="none", include_duties=(), exclude_duties=(), crafting_checks="all",
                    gathering_checks="all", fishing_checks="all", recipe_level_unlocks=False,
                    gathering_target_unlocks=False, trap_percentage=0):
        self.multiworld = MultiWorld(1)
        self.multiworld.game[1] = FFXIVWorld.game
        self.multiworld.player_name = {1: "Marauder"}
        self.multiworld.set_seed(seed)
        options = Namespace(**{
            name: {1: option.from_any(option.default)}
            for name, option in FFXIVWorld.options_dataclass.type_hints.items()
        })
        options.extra_dungeons[1] = options.extra_dungeons[1].from_any(extra_dungeons)
        options.goal[1] = options.goal[1].from_any(goal)
        options.grand_company[1] = options.grand_company[1].from_any(company)
        options.fishing[1] = options.fishing[1].from_any(fishing)
        options.crafting_gathering_progression[1] = options.crafting_gathering_progression[1].from_any(
            production_progression)
        options.starting_class[1] = options.starting_class[1].from_any(starting_class)
        options.fates_per_zone[1] = options.fates_per_zone[1].from_any(fates)
        options.optional_duty_preset[1] = options.optional_duty_preset[1].from_any(duty_preset)
        options.include_optional_duties[1] = options.include_optional_duties[1].from_any(include_duties)
        options.exclude_optional_duties[1] = options.exclude_optional_duties[1].from_any(exclude_duties)
        for key, value in (
            ("crafting_checks", crafting_checks), ("gathering_checks", gathering_checks),
            ("fishing_checks", fishing_checks), ("recipe_level_unlocks", recipe_level_unlocks),
            ("gathering_target_unlocks", gathering_target_unlocks), ("trap_percentage", trap_percentage),
        ):
            option = getattr(options, key)
            option[1] = option[1].from_any(value)
        self.multiworld.set_options(options)
        self.multiworld.state = CollectionState(self.multiworld)
        self.world = self.multiworld.worlds[1]
        self.world.create_regions()
        self.world.set_rules()
        self.placement = {
            BASE_ID + 1: CAP,
            BASE_ID + 2: CAP,
            BASE_ID + 3: WEST,
            JOB_QUEST: CUL,
            DUTY_ACCESS: SASTASHA,
        }
        if goal == "prototype" and starting_class == "marauder":
            openings = (check["id"] for check in self.world.checks
                        if check["id"] > BASE_ID + 195 and check["job"] == "MRD"
                        and self.world.locations[check["id"]].can_reach(self.multiworld.state))
            for zone in self.world.region_keys:
                if zone != WEST:
                    self.placement[next(openings)] = zone

    def add_sampled_placements(self):
        last_level = self.world.dungeons[-1][4]
        for offset in range(11, 11 + (last_level - 1) // 5 - 2):
            self.placement[BASE_ID + offset] = CAP
        for offset, name, *_ in self.world.dungeons:
            self.placement[BASE_ID + offset] = name

    def validate(self):
        for code, location in self.world.locations.items():
            location.place_locked_item(self.world.create_item(self.placement.get(code, FILLER)))
        self.world.stage_pre_output(self.multiworld)

    def test_valid_seed_reaches_goal_and_all_checks(self):
        self.validate()
        self.assertTrue(self.multiworld.can_beat_game())

    def test_arr_item_checks_and_independent_fishing_toggle(self):
        for goal, crafts, materials, catches in (
            ("ultima_weapon", 1940, 259, 480),
            ("pre_heavensward", 2752, 307, 604),
        ):
            for fishing in (False, True):
                with self.subTest(goal=goal, fishing=fishing):
                    self.setup_world(goal=goal, fishing=fishing)
                    checks = self.world.fill_slot_data()["checks"]
                    self.assertEqual(len({check["id"] for check in checks}), len(checks))
                    self.assertEqual(len({check["name"] for check in checks}), len(checks))
                    for kind, expected in (("craft", crafts), ("gather", materials), ("fish", catches if fishing else 0)):
                        rows = [check for check in checks if check["kind"] == kind]
                        self.assertEqual(len(rows), expected)
                        self.assertTrue(all(check["item_id"] for check in rows))
                        for check in rows:
                            self.assertEqual(self.world.location_name_to_id[check["name"]], check["id"])
                    self.assertEqual("FSH" in self.world.job_items, fishing)
                    self.assertTrue(any(check["kind"] == "gather" and check["item_id"] == 2 for check in checks))
                    darksteel = next(check for check in checks if check.get("item_id") == 5121
                                     and check["kind"] == "gather")
                    self.assertEqual(darksteel["level"], 50)
                    topsoil = any(check["kind"] == "gather" and check["item_id"] == 7766 for check in checks)
                    self.assertEqual(topsoil, goal == "pre_heavensward")

    def test_production_sampling_is_exact_reproducible_and_respects_fishing_toggle(self):
        samples = []
        for seed, fishing in ((1, True), (1, True), (2, True), (1, False)):
            self.setup_world(goal="ultima_weapon", seed=seed, fishing=fishing,
                             crafting_checks=12, gathering_checks=0, fishing_checks=4)
            kinds = {kind: {check["id"] for check in self.world.checks if check["kind"] == kind}
                     for kind in PRODUCTION_KINDS}
            self.assertEqual(len(kinds["craft"]), 12)
            self.assertFalse(kinds["gather"])
            self.assertEqual(len(kinds["fish"]), 4 if fishing else 0)
            samples.append(kinds)
        self.assertEqual(samples[0], samples[1])
        self.assertNotEqual(samples[0]["craft"], samples[2]["craft"])
        self.assertEqual(samples[0]["craft"], samples[3]["craft"])
        self.setup_world(goal="ultima_weapon", crafting_checks=0, gathering_checks=0, fishing_checks=0)
        self.assertTrue(PRODUCTION_KINDS.isdisjoint(check["kind"] for check in self.world.checks))

    def test_sampled_production_permits_gate_targets_and_leave_room_for_traps(self):
        self.setup_world(goal="pre_heavensward", crafting_checks=20, gathering_checks=15, fishing_checks=5,
                         recipe_level_unlocks=True, gathering_target_unlocks=True,
                         production_progression=True, trap_percentage=35)
        self.world.create_items()
        state = self.multiworld.get_all_state()
        locations = self.world.locations
        pool = self.multiworld.itempool
        expected = set()
        for check in self.world.checks:
            if check["kind"] == "craft":
                permit = RECIPE_BANDS[(check["level"] - 1) // 10]
            elif check["kind"] == "gather":
                permit = GATHER_PERMITS[check["item_id"]]
            else:
                continue
            expected.add(permit)
            item = self.world.create_item(permit)
            location = locations[check["id"]]
            self.assertIn(item.code, check["items"])
            self.assertTrue(location.can_reach(state))
            blocked = state.copy()
            blocked.remove(item)
            self.assertFalse(location.can_reach(blocked))
            self.assertFalse(location.item_rule(item))
        permit_catalog = set(RECIPE_BANDS) | set(GATHER_PERMITS.values())
        self.assertCountEqual([item.name for item in pool if item.name in permit_catalog], expected)
        self.assertEqual(len(pool), len(locations))
        traps = [item for item in pool if item.trap]
        self.assertEqual(len(traps), (len(pool) - sum(item.advancement for item in pool)) * 35 // 100)
        self.assertTrue(all(item.name in TRAPS for item in traps))
        self.assertEqual({ITEMS[name] for name in TRAPS}, self.world.fill_slot_data()["trap_messages"].keys())

    def test_optional_presets_respect_goal_cutoffs_and_do_not_change_victory(self):
        for goal, expected, victory in (
            ("ultima_weapon", LEVELING_DUNGEONS, ULTIMA_GOAL),
            ("pre_heavensward", OPTIONAL_DUTIES, VISHAP_GOAL),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all")
                self.assertEqual(self.world.goal, victory)
                self.world.create_items()
                state = self.multiworld.get_all_state()
                checks = self.world.checks
                self.assertEqual({check["duty_id"] for check in checks if check["kind"] == "duty_access"}
                                 & OPTIONAL_DUTIES.keys(), set(expected))
                for duty, (title, _, _, encounters) in expected.items():
                    native, *bosses = [check for check in checks if check.get("duty_id") == duty]
                    self.assertEqual(native["kind"], "duty_access")
                    self.assertEqual([boss["name"].split(" — ", 1)[1] for boss in bosses],
                                     [name for name, _ in encounters])
                    self.assertTrue(bosses[-1]["final_boss"])
                    unlock = self.world.create_item(title)
                    self.assertTrue(self.world.locations[native["id"]].item_rule(unlock))
                    locked = state.copy()
                    locked.remove(unlock)
                    self.assertTrue(self.world.locations[native["id"]].can_reach(locked))
                    for boss in bosses:
                        self.assertTrue(self.world.locations[boss["id"]].can_reach(state))
                        self.assertFalse(self.world.locations[boss["id"]].can_reach(locked))

    def test_optional_duty_include_and_exclude_can_override_the_preset(self):
        self.setup_world(goal="pre_heavensward", duty_preset="raids",
                         include_duties=("Halatali", "Battle on the Big Bridge"),
                         exclude_duties=("Halatali", "The Binding Coil of Bahamut - Turn 1"))
        self.assertIn("Battle on the Big Bridge", self.world.duty_unlocks)
        self.assertNotIn("Halatali", self.world.duty_unlocks)
        self.assertNotIn("The Binding Coil of Bahamut - Turn 1", self.world.duty_unlocks)
        self.assertIn("The Binding Coil of Bahamut - Turn 2", self.world.duty_unlocks)
        self.setup_world(goal="ultima_weapon", include_duties=("Halatali", "Battle on the Big Bridge"))
        self.assertIn("Halatali", self.world.duty_unlocks)
        self.assertNotIn("Battle on the Big Bridge", self.world.duty_unlocks)

    def test_arr_item_checks_require_guild_region_target_region_and_job_cap(self):
        for goal in ("ultima_weapon", "pre_heavensward"):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal)
                self.world.create_items()
                state = self.multiworld.get_all_state()
                tin = next(check for check in self.world.checks if check["name"] == "Gather Tin Ore (Western Thanalan)")
                location = self.world.locations[tin["id"]]
                self.assertTrue(location.can_reach(state))
                for name in ("Ul'dah", "Western Thanalan", "MIN +5 Levels"):
                    blocked = state.copy()
                    amount = blocked.count(name, 1)
                    self.assertGreater(amount, 0)
                    for _ in range(amount):
                        blocked.remove(self.world.create_item(name))
                    self.assertFalse(location.can_reach(blocked), name)

    def test_arr_item_checks_progression_option_applies_to_local_and_remote_advancement(self):
        for goal in ("ultima_weapon", "pre_heavensward"):
            for enabled in (False, True):
                with self.subTest(goal=goal, enabled=enabled):
                    self.setup_world(goal=goal, production_progression=enabled)
                    remote = FFXIVItem("Remote progression", ItemClassification.progression, 1, 2)
                    local = self.world.create_item(CAP)
                    filler = self.world.create_item(FILLER)
                    for check in self.world.checks:
                        if check["kind"] in PRODUCTION_KINDS:
                            rule = self.world.locations[check["id"]].item_rule
                            self.assertEqual(rule(remote), enabled)
                            self.assertEqual(rule(local), enabled)
                            self.assertTrue(rule(filler))

    def test_validation_rejects_forced_advancement_on_production(self):
        self.placement[BASE_ID + 7] = CAP
        with self.assertRaisesRegex(ValueError, "cannot be placed at production check"):
            self.validate()

    def test_zone_key_cannot_be_behind_its_own_gate(self):
        del self.placement[BASE_ID + 3]
        self.placement[BASE_ID + 6] = WEST
        with self.assertRaisesRegex(ValueError, "unreachable placement"):
            self.validate()

    def test_reachable_job_reward_cannot_arrive_before_native_requirement(self):
        del self.placement[JOB_QUEST]
        self.placement[BASE_ID + 5] = CUL
        with self.assertRaisesRegex(ValueError, "arrives before Wake of Destruction"):
            self.validate()

    def test_reachable_duty_reward_cannot_arrive_before_native_unlock(self):
        del self.placement[DUTY_ACCESS]
        self.placement[BASE_ID + 11] = SASTASHA
        with self.assertRaisesRegex(ValueError, "arrives before Sastasha"):
            self.validate()


    def test_seed_sampling_uses_guide_order_and_reaches_last_sampled_boss(self):
        sampled = set()
        for seed in range(8):
            self.setup_world(extra_dungeons=1, seed=seed)
            (offset, name, duty_id, _, _, _, _) = self.world.dungeons[0]
            sampled.add(name)
            with self.subTest(seed=seed, dungeon=name):
                self.add_sampled_placements()
                self.validate()
                self.assertEqual(self.world.goal, BASE_ID + offset + 3)
                goal = next(check for check in self.world.checks if check["id"] == self.world.goal)
                self.assertTrue(goal["final_boss"])
                self.assertEqual(goal["duty_id"], duty_id)
                self.assertTrue(self.multiworld.can_beat_game())
        self.assertEqual(sampled, {name for _, name, *_ in DUNGEONS})

    def test_all_sampled_dungeons_chain_after_sastasha_in_story_order(self):
        self.setup_world(extra_dungeons=2)
        self.add_sampled_placements()
        self.validate()
        previous = GOAL
        for offset, *_ in DUNGEONS:
            access = next(check for check in self.world.checks if check["id"] == BASE_ID + offset)
            self.assertEqual(access["checks"], [previous])
            previous = BASE_ID + offset + 3
        self.assertEqual(self.world.goal, previous)
        self.assertTrue(self.multiworld.can_beat_game())

    def test_sampled_dungeon_key_cannot_arrive_before_native_access(self):
        self.setup_world(extra_dungeons=1)
        self.add_sampled_placements()
        offset, name, *_ = self.world.dungeons[0]
        self.placement[BASE_ID + 5] = self.placement.pop(BASE_ID + offset)
        with self.assertRaisesRegex(ValueError, f"arrives before {name}"):
            self.validate()


    def test_arr_goal_cutoffs_and_victory_location(self):
        base_duties = {1, 2, 3, 4, 6, 8, 11, 15, 16, 56, 57, 58, 830}
        patch_duties = {27, 32, 59, 60, 61, 66, 72, 77, 79, 84, 92, 102, 111}
        for option, final_check, extra in (
            ("ultima_weapon", ULTIMA_GOAL, set()),
            ("pre_heavensward", VISHAP_GOAL, patch_duties),
        ):
            with self.subTest(goal=option):
                self.setup_world(goal=option, fates=20)
                self.world.create_items()
                pool = self.multiworld.itempool
                self.assertEqual(len(pool), len(self.world.checks))
                self.assertEqual(sum(item.name == CAP for item in pool), 9)
                self.assertEqual(any(item.name == "Snowcloak" for item in pool), bool(extra))
                state = CollectionState(self.multiworld)
                for item in pool:
                    state.collect(item)
                data = self.world.fill_slot_data()
                self.assertEqual(self.world.goal, final_check)
                self.assertEqual(data["goal"], final_check)
                access = {check["duty_id"]: check for check in data["checks"]
                          if check["kind"] == "duty_access"}
                self.assertEqual(set(access), base_duties | extra)
                self.assertEqual(access[16]["instance_id"], 86)
                self.assertEqual(access[830]["instance_id"], 20082)
                for name in ("Snowcloak", "The Chrysalis", "The World of Darkness"):
                    self.assertEqual(ITEMS[name] in data["items"], bool(extra))
                self.assertEqual(VISHAP_GOAL in self.world.locations, bool(extra))
                goal = next(check for check in data["checks"] if check["id"] == final_check)
                if extra:
                    self.assertEqual(goal["quest_id"], 70127)
                else:
                    self.assertEqual(goal["duty_id"], 830)
                    self.assertTrue(goal["final_boss"])
                victory = self.multiworld.get_location("Victory", 1)
                self.assertTrue(victory.can_reach(state))
                self.world.locations[final_check].access_rule = lambda state: False
                self.assertFalse(victory.can_reach(state))

    def test_repeated_encounters_require_separate_enemy_deaths(self):
        self.setup_world(goal="ultima_weapon")
        for duty_id, expected_counts in ((2, [1, 2, 3]), (1, [1, 2])):
            checks = [check for check in self.world.checks
                      if check.get("duty_id") == duty_id and check.get("enemies")]
            self.assertEqual([len(check["enemies"]) for check in checks], expected_counts)
            self.assertEqual(len({check["id"] for check in checks}), len(expected_counts))


    def test_every_region_and_its_content_uses_the_region_gate(self):
        for goal in ("prototype", "ultima_weapon", "pre_heavensward"):
            self.setup_world(goal=goal)
            self.world.create_items()
            entrances = {check["duty_id"]: check["zone"] for check in self.world.checks
                         if check["kind"] == "duty_access"}
            for zone in START_REGIONS:
                self.assertTrue(self.world.regions[zone].can_reach(self.multiworld.state))
            for zone, item_id in self.world.region_keys.items():
                with self.subTest(goal=goal, region=zone):
                    state = CollectionState(self.multiworld)
                    for item in self.multiworld.itempool:
                        if item.code != item_id:
                            state.collect(item)
                    self.assertFalse(self.world.regions[zone].can_reach(state))
                    content = [check for check in self.world.checks if check["zone"] == zone or
                               check["kind"] == "boss" and entrances[check["duty_id"]] == zone]
                    self.assertTrue(content)
                    for check in content:
                        self.assertIn(item_id, check["items"])
                        self.assertFalse(self.world.locations[check["id"]].can_reach(state), check["name"])
                    state.collect(self.world.create_item(zone))
                    self.assertTrue(self.world.regions[zone].can_reach(state))
                    for check in content:
                        self.assertTrue(self.world.locations[check["id"]].can_reach(state), check["name"])

    def test_every_duty_unlock_leaves_native_check_reachable_but_blocks_bosses(self):
        self.setup_world(goal="pre_heavensward")
        self.world.create_items()
        for access in (check for check in self.world.checks if check["kind"] == "duty_access"):
            bosses = [check for check in self.world.checks if check["kind"] == "boss"
                      and check["duty_id"] == access["duty_id"]]
            name = bosses[0]["zone"]
            with self.subTest(duty=name):
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    if item.name != name:
                        state.collect(item)
                self.assertTrue(self.world.locations[access["id"]].can_reach(state))
                self.assertFalse(self.world.regions[name].can_reach(state))
                self.assertTrue(all(not self.world.locations[check["id"]].can_reach(state) for check in bosses))
                state.collect(self.world.create_item(name))
                self.assertTrue(self.world.regions[name].can_reach(state))
                self.assertTrue(all(self.world.locations[check["id"]].can_reach(state) for check in bosses))


    def test_arr_quest_ids_and_branches(self):
        for goal, post in (("ultima_weapon", False), ("pre_heavensward", True)):
            self.setup_world(goal=goal)
            checks = {check.get("quest_id"): check for check in self.world.checks if check["kind"] == "quest"}
            self.assertIn(65643, checks)  # Limsa opening
            self.assertNotIn(65564, checks)  # Gridania opening
            self.assertIn(66217, checks)  # Maelstrom choice
            self.assertNotIn(66216, checks)  # Twin Adder alternative
            self.assertEqual(checks[65644]["quest_aliases"], [65645])
            self.assertIn(65790, checks)  # My First Skillet
            self.assertIn(66585, checks)  # Warrior unlock quest
            self.assertEqual(70058 in checks, post)  # Turn-in after Ultima Weapon
            self.assertEqual(70127 in checks, post)  # Vishap
            self.assertNotIn(65956, checks)  # Quest after the Vishap cutoff
            self.assertEqual(len(checks), len([c for c in self.world.checks if c["kind"] == "quest"]))

    def test_class_quest_waits_for_shared_job_cap_and_guild_region(self):
        self.setup_world(goal="ultima_weapon")
        self.world.create_items()
        check = next(check for check in self.world.checks if check.get("quest_id") == 65824)
        location = self.world.locations[check["id"]]
        state = CollectionState(self.multiworld)
        paladin = next(check for check in self.world.checks if check.get("quest_id") == 66591)
        self.assertEqual(paladin["job"], "GLA")
        gla = self.world.job_items["GLA"]
        city = self.world.region_keys["Ul'dah"]
        for item in self.multiworld.itempool:
            if item.code not in (gla, city):
                state.collect(item)
        self.assertFalse(location.can_reach(state))
        state.collect(self.world.create_item("Ul'dah"))
        self.assertFalse(location.can_reach(state))
        state.collect(self.world.create_item("GLA +5 Levels"))
        self.assertFalse(location.can_reach(state))
        state.collect(self.world.create_item("GLA +5 Levels"))
        self.assertTrue(location.can_reach(state))


    def test_company_and_fishing_options_select_quest_catalog(self):
        for company, quest in (("twin_adder", 66216), ("maelstrom", 66217), ("immortal_flames", 66218)):
            self.setup_world(goal="ultima_weapon", company=company, fishing=False)
            with self.subTest(company=company):
                checks = self.world.checks
                ids = {check.get("quest_id") for check in checks}
                self.assertEqual(ids.intersection({66216, 66217, 66218}), {quest})
                self.assertFalse(any(check["job"] == "FSH" for check in checks))
                self.assertNotIn("FSH", self.world.fill_slot_data()["job_cap_items"])


    def test_every_starting_class_at_both_cutoffs(self):
        for starter, route in START_ROUTES.items():
            for goal, endpoint in (("ultima_weapon", ULTIMA_GOAL), ("pre_heavensward", VISHAP_GOAL)):
                with self.subTest(starter=starter, goal=goal):
                    self.setup_world(goal=goal, starting_class=starter)
                    self.world.create_items()
                    data = self.world.fill_slot_data()
                    first_state = CollectionState(self.multiworld)
                    overworld = {check["zone"] for check in data["checks"] if check["kind"] != "boss"}
                    self.assertEqual({name for name in overworld if self.world.regions[name].can_reach(first_state)},
                                     route.open_regions)
                    self.assertEqual(set(data["starting_regions"]), route.open_regions)
                    self.assertEqual(data["starting_class"], route.job)
                    self.assertEqual(set(data["job_cap_rules"]), set(data["job_cap_items"]))
                    for job, rule in data["job_cap_rules"].items():
                        self.assertEqual(rule, {
                            "item": data["job_cap_items"][job],
                            "starting_cap": 5 if job == route.job else 0,
                            "first_unlock_cap": 5,
                            "levels_per_item": 5,
                        })
                    by_quest = {check["quest_id"]: check for check in data["checks"] if check.get("quest_id")}
                    for other in START_ROUTES.values():
                        self.assertEqual(other.intro in by_quest, other.capital == route.capital)
                    self.assertTrue(self.world.locations[quest_check_id(route.intro)].can_reach(first_state))
                    self.assertFalse(self.world.locations[quest_check_id(route.armory)].can_reach(first_state))
                    starter_5 = [check for check in data["checks"]
                                 if check["kind"] == "quest" and check["job"] == route.job and
                                 check["level"] == 5 and check["zone"] in route.open_regions]
                    self.assertTrue(any(self.world.locations[check["id"]].can_reach(first_state)
                                        for check in starter_5))
                    self.assertEqual(by_quest[route.envoy]["job"], route.job)
                    self.assertIn(quest_check_id(route.armory), by_quest[route.envoy]["checks"])
                    self.assertEqual(sum(item.code == data["cap_item"] for item in self.multiworld.itempool), 9)
                    cap_item = next(item for item in self.multiworld.itempool if item.code == data["cap_item"])
                    first_state.collect(cap_item)
                    self.assertTrue(self.world.locations[quest_check_id(route.armory)].can_reach(first_state))

                    for item in self.multiworld.itempool:
                        first_state.collect(item)
                    victory = self.multiworld.get_location("Victory", 1)
                    self.assertTrue(victory.can_reach(first_state))
                    self.assertEqual(data["goal"], endpoint)
                    self.assertEqual(70127 in by_quest, goal == "pre_heavensward")
                    self.assertNotIn(65956, by_quest)
                    self.world.locations[endpoint].access_rule = lambda state: False
                    self.assertFalse(victory.can_reach(first_state))


    def test_prototype_uses_the_selected_opening_branch_for_every_class(self):
        for starter, route in START_ROUTES.items():
            with self.subTest(starter=starter):
                self.setup_world(starting_class=starter)
                self.assertTrue(self.world.locations[quest_check_id(route.intro)].can_reach(self.multiworld.state))
                self.assertEqual(self.world.goal, GOAL)
                self.assertIn(quest_check_id(route.envoy), self.world.required_checks[DUTY_ACCESS])
                self.world.create_items()
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    state.collect(item)
                self.assertTrue(self.multiworld.get_location("Victory", 1).can_reach(state))


    def test_arr_aetherytes_and_zone_fates_at_both_goal_cutoffs(self):
        for goal, post_arr in (("ultima_weapon", False), ("pre_heavensward", True)):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, fates=2)
                self.world.create_items()
                checks = self.world.fill_slot_data()["checks"]
                aetherytes = [check for check in checks if check["kind"] == "attunement"]
                expected = ATTUNEMENTS + (PATCH_ATTUNEMENTS if post_arr else ())
                self.assertEqual(len(aetherytes), len(expected))
                self.assertEqual({(check["aetheryte_id"], check["territory_id"]) for check in aetherytes},
                                 {(aetheryte, territory) for aetheryte, territory, *_ in expected})
                fates = [check for check in checks if check["kind"] == "fate"]
                self.assertEqual(len(fates), 2 * len(FATE_ZONES))
                for zone in FATE_ZONES:
                    self.assertEqual(sum(check["zone"] == zone for check in fates), 2)
                self.assertTrue(all(check["territory_id"] > 0 for check in fates))
                self.assertEqual(len(set(check["id"] for check in checks)), len(checks))
                for zone in ("The Gold Saucer", "Wolves' Den Pier", "Mist", "The Lavender Beds", "The Goblet"):
                    self.assertEqual(zone in self.world.region_keys, post_arr)
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    state.collect(item)
                self.assertTrue(all(self.world.locations[check["id"]].can_reach(state) for check in checks))
                self.assertTrue(self.multiworld.get_location("Victory", 1).can_reach(state))

    def test_fate_quota_preserves_legacy_slots_and_validates_yaml(self):
        self.setup_world(goal="ultima_weapon", fates=1)
        original = {check["name"]: check["id"] for check in self.world.checks if check["kind"] == "fate"}
        self.assertEqual(original["Middle La Noscea FATE 1"], BASE_ID + 11)
        self.setup_world(goal="ultima_weapon", fates=2)
        grown = {check["name"]: check["id"] for check in self.world.checks if check["kind"] == "fate"}
        self.assertEqual({name: grown[name] for name in original}, original)
        self.setup_world(goal="ultima_weapon", fates=0)
        self.assertFalse(any(check["kind"] == "fate" for check in self.world.checks))
        with self.assertRaisesRegex(OptionError, "one global number"):
            FatesPerZone.from_any({"North Shroud": 2})


    def test_saucer_attunement_requires_its_region_and_ul_dah(self):
        self.setup_world(goal="pre_heavensward")
        self.world.create_items()
        state = CollectionState(self.multiworld)
        for item in self.multiworld.itempool:
            if item.name not in ("The Gold Saucer", "Ul'dah"):
                state.collect(item)
        region = self.world.regions["The Gold Saucer"]
        check = self.multiworld.get_location("The Gold Saucer Aetheryte", 1)
        self.assertFalse(region.can_reach(state))
        self.assertFalse(check.can_reach(state))
        state.collect(self.world.create_item("The Gold Saucer"))
        self.assertFalse(region.can_reach(state))
        self.assertFalse(check.can_reach(state))
        state.collect(self.world.create_item("Ul'dah"))
        self.assertTrue(region.can_reach(state))
        self.assertTrue(check.can_reach(state))


if __name__ == "__main__":
    unittest.main()
