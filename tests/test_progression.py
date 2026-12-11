"""Run against Archipelago with the prototype APWorld installed."""

from argparse import Namespace
from collections import Counter
import unittest

from Options import OptionError
from BaseClasses import CollectionState, ItemClassification, MultiWorld
from worlds.ffxiv_new_char import FatesPerZone, FFXIVItem, FFXIVWorld
from worlds.ffxiv_new_char.catalog import (
    BASE_ID, CAP, CUL, DUNGEONS, DUTY_ACCESS, FILLER, GOAL, ITEMS,
    HADES_GOAL, JOB_ITEMS, JOB_QUEST, SASTASHA, SHINRYU_GOAL, START_REGIONS, THORDAN_GOAL, TRAPS,
    ULTIMA_GOAL, VISHAP_GOAL, WEST,
)
from worlds.ffxiv_new_char.endwalker import (
    COLIBRI_QUEST, EW_AETHERYTES, EW_BASE_OPTIONALS, EW_DUTIES, EW_FIELD_ZONES, EW_JOB_UNLOCK_QUEST,
    EW_STORY_DUTIES, ZENOS_QUEST,
)
from worlds.ffxiv_new_char.catalog import QUEEN_GOAL
from worlds.ffxiv_new_char.dawntrail import (
    DT_AETHERYTES, DT_BASE_OPTIONALS, DT_DUTIES, DT_FIELD_ZONES, DT_STORY_DUTIES, THRALL_QUEST,
)
from worlds.ffxiv_new_char.heavensward import (
    GRYNEWAHT_QUEST, HW_AETHERYTES, HW_DUSK_VIGIL, HW_FIELD_ZONES, HW_JOB_UNLOCK_QUEST,
    HW_OPTIONAL_DUTIES, HW_PATCH_STORY_DUTIES, HW_STORY_DUTIES,
)
from worlds.ffxiv_new_char.overworld import ATTUNEMENTS, FATE_ZONES, PATCH_ATTUNEMENTS
from worlds.ffxiv_new_char.optional_duties import LEVELING_DUNGEONS, OPTIONAL_DUTIES
from worlds.ffxiv_new_char.production import GATHER_PERMITS, PRODUCTION_KINDS, RECIPE_BANDS
from worlds.ffxiv_new_char.quest_catalog import CRAFTING_JOBS, GATHERING_JOBS, JOB_BASE, JOB_TRACKS, START_ROUTES, quest_check_id
from worlds.ffxiv_new_char.shadowbringers import (
    LUNAR_IFRIT_QUEST, SHB_AETHERYTES, SHB_BASE_OPTIONALS, SHB_DUTIES, SHB_FIELD_ZONES,
    SHB_JOB_UNLOCK_QUEST, SHB_STORY_DUTIES,
)
from worlds.ffxiv_new_char.stormblood import (
    ELIDIBUS_QUEST, SB_AETHERYTES, SB_DUTIES, SB_FIELD_ZONES, SB_JOB_UNLOCK_QUEST,
    SB_SHISUI, SB_STORY_DUTIES,
)


class ProgressionTests(unittest.TestCase):
    def setUp(self):
        self.setup_world()

    def setup_world(self, extra_dungeons=0, seed=1, goal="prototype", fates=3, company="maelstrom",
                    fishing=True, starting_class="marauder", production_progression=False,
                    duty_preset="none", include_duties=(), exclude_duties=(), crafting_checks="all",
                    gathering_checks="all", fishing_checks="all", recipe_level_unlocks=False,
                    gathering_target_unlocks=False, trap_percentage=0, blue_mage=False, beastmaster=False,
                    crafting=True, gathering=True, extreme_duties=False, savage_duties=False, ultimate_duties=False,
                    job_preset="all", include_jobs=(), exclude_jobs=()):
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
        options.blue_mage[1] = options.blue_mage[1].from_any(blue_mage)
        options.beastmaster[1] = options.beastmaster[1].from_any(beastmaster)
        options.crafting_gathering_progression[1] = options.crafting_gathering_progression[1].from_any(
            production_progression)
        options.starting_class[1] = options.starting_class[1].from_any(starting_class)
        options.fates_per_zone[1] = options.fates_per_zone[1].from_any(fates)
        options.optional_duty_preset[1] = options.optional_duty_preset[1].from_any(duty_preset)
        options.include_optional_duties[1] = options.include_optional_duties[1].from_any(include_duties)
        options.exclude_optional_duties[1] = options.exclude_optional_duties[1].from_any(exclude_duties)
        for key, value in (
            ("crafting", crafting), ("gathering", gathering),
            ("extreme_duties", extreme_duties), ("savage_duties", savage_duties),
            ("ultimate_duties", ultimate_duties), ("job_preset", job_preset),
            ("include_jobs", include_jobs), ("exclude_jobs", exclude_jobs),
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
            JOB_QUEST: CUL,
            DUTY_ACCESS: SASTASHA,
        }
        if goal == "prototype" and starting_class == "marauder":
            self.western_check = self.multiworld.get_location("Brutal Strength", 1).address
            self.placement.update({
                self.western_check: WEST,
                BASE_ID + 3: "Lower La Noscea",
                self.world.envoy: "Ul'dah",
            })
            if "Western Thanalan" in self.world.region_keys:
                self.placement[quest_check_id(66210)] = "Western Thanalan"
            if "Central Shroud" in self.world.region_keys:
                self.placement[BASE_ID + 60] = "Central Shroud"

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

    def test_heavensward_cutoffs_duties_and_overworld(self):
        for goal, victory, story_duties, optional_duties in (
            ("heavensward", THORDAN_GOAL, HW_STORY_DUTIES, (HW_DUSK_VIGIL,)),
            ("pre_stormblood", quest_check_id(GRYNEWAHT_QUEST),
             HW_STORY_DUTIES + HW_PATCH_STORY_DUTIES, HW_OPTIONAL_DUTIES),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all", fates=2, extreme_duties=True, savage_duties=True)
                self.world.create_items()
                state = self.multiworld.get_all_state()
                checks = self.world.checks
                self.assertEqual(self.world.goal, victory)
                self.assertTrue(all(location.can_reach(state) for location in self.world.locations.values()))
                self.assertEqual(len(checks), len({check["id"] for check in checks}))
                self.assertEqual(len(checks), len({check["name"] for check in checks}))
                self.assertNotIn(quest_check_id(67895), self.world.locations)
                self.assertNotIn(quest_check_id(67982), self.world.locations)
                crystal_ids = {check.get("aetheryte_id") for check in checks if check["kind"] == "attunement"}
                self.assertTrue(all(crystal in crystal_ids for crystal, *_ in HW_AETHERYTES))
                for zone in HW_FIELD_ZONES:
                    self.assertEqual(sum(check["kind"] == "fate" and check["zone"] == zone for check in checks), 2)
                for duty in story_duties + optional_duties:
                    native, *bosses = [check for check in checks if check.get("duty_id") == duty.id]
                    self.assertEqual(native["instance_id"], duty.instance)
                    self.assertEqual(len(bosses), len(duty.bosses))
                    self.assertTrue(bosses[-1]["final_boss"])
                    locked = state.copy()
                    locked.remove(self.world.create_item(duty.title))
                    self.assertTrue(self.world.locations[native["id"]].can_reach(locked))
                    self.assertTrue(all(not self.world.locations[check["id"]].can_reach(locked) for check in bosses))
                if goal == "heavensward":
                    post_ids = {duty.id for duty in HW_PATCH_STORY_DUTIES + HW_OPTIONAL_DUTIES if duty != HW_DUSK_VIGIL}
                    self.assertFalse(any(check.get("duty_id") in post_ids for check in checks))
                else:
                    self.assertIn(quest_check_id(67890), self.world.required_checks[victory])

    def test_heavensward_standalone_jobs_start_at_cap_35_after_native_unlock(self):
        self.setup_world(goal="heavensward", starting_class="lancer")
        self.world.create_items()
        data = self.world.fill_slot_data()["job_cap_rules"]
        for job, quest in HW_JOB_UNLOCK_QUEST.items():
            native = self.world.locations[quest_check_id(quest)]
            item = self.world.create_item(JOB_ITEMS[job])
            self.assertEqual(data[job]["starting_cap"], 0)
            self.assertEqual(data[job]["first_unlock_cap"], 35)
            self.assertEqual(self.world.cap_items_required(job, 30), 1)
            self.assertEqual(self.world.cap_items_required(job, 35), 1)
            self.assertEqual(self.world.cap_items_required(job, 60), 6)
            self.assertFalse(self.world.locations[quest_check_id(self.world.route.intro)].item_rule(item))
            self.assertTrue(native.item_rule(item))
            arr_finale = self.world.locations[quest_check_id(70058)]
            self.assertEqual(arr_finale.item_rule(item), job == "BLU")
            self.assertFalse(self.world.locations[ULTIMA_GOAL].item_rule(item))

    def test_heavensward_optional_duty_selection_applies_to_both_cutoffs(self):
        self.setup_world(goal="heavensward", include_duties=("The Dusk Vigil", "Dun Scaith"))
        self.assertIn("The Dusk Vigil", self.world.duty_unlocks)
        self.assertNotIn("Dun Scaith", self.world.duty_unlocks)
        self.setup_world(goal="pre_stormblood", duty_preset="all", exclude_duties=("Dun Scaith",))
        self.assertIn("The Weeping City of Mhach", self.world.duty_unlocks)
        self.assertNotIn("Dun Scaith", self.world.duty_unlocks)

    def test_stormblood_cutoffs_include_only_eligible_duties_and_targets(self):
        for goal, victory, duties, crystals in (
            ("stormblood", SHINRYU_GOAL, SB_STORY_DUTIES + (SB_SHISUI,), SB_AETHERYTES[:14]),
            ("pre_shadowbringers", quest_check_id(ELIDIBUS_QUEST), SB_DUTIES, SB_AETHERYTES),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all", fates=2, blue_mage=True,
                                 extreme_duties=True, savage_duties=True, ultimate_duties=True)
                self.world.create_items()
                state = self.multiworld.get_all_state()
                checks = self.world.checks
                self.assertEqual(self.world.goal, victory)
                self.assertEqual(len(checks), len({check["id"] for check in checks}))
                self.assertEqual(len(checks), len({check["name"] for check in checks}))
                self.assertTrue(all(location.can_reach(state) for location in self.world.locations.values()))
                self.assertTrue(all(self.world.location_name_to_id[check["name"]] == check["id"] for check in checks))
                active_duties = {check["duty_id"] for check in checks if check["kind"] == "duty_access"}
                self.assertEqual(active_duties & {duty.id for duty in SB_DUTIES}, {duty.id for duty in duties})
                crystal_ids = {check.get("aetheryte_id") for check in checks if check["kind"] == "attunement"}
                self.assertEqual(crystal_ids & {row[0] for row in SB_AETHERYTES}, {row[0] for row in crystals})
                for zone in SB_FIELD_ZONES:
                    self.assertEqual(sum(check["kind"] == "fate" and check["zone"] == zone for check in checks), 2)
                self.assertTrue(any(check.get("spearfishing") and check["kind"] == "fish" and
                                    quest_check_id(68458) in check["checks"] for check in checks))
                self.assertEqual(quest_check_id(68728) in self.world.locations, goal == "pre_shadowbringers")
                for duty in duties:
                    native, *bosses = [check for check in checks if check.get("duty_id") == duty.id]
                    self.assertEqual(native["instance_id"], duty.instance)
                    self.assertEqual(len(bosses), len(duty.bosses))
                    locked = state.copy()
                    locked.remove(self.world.create_item(duty.title))
                    self.assertTrue(self.world.locations[native["id"]].can_reach(locked))
                    self.assertTrue(all(not self.world.locations[check["id"]].can_reach(locked) for check in bosses))

    def test_stormblood_job_items_require_native_unlocks_and_correct_starting_caps(self):
        self.setup_world(goal="pre_shadowbringers", starting_class="lancer", fishing=False,
                         crafting_checks=24, gathering_checks=16, blue_mage=True)
        data = self.world.fill_slot_data()["job_cap_rules"]
        self.assertNotIn("FSH", data)
        self.assertNotIn(quest_check_id(68458), self.world.locations)
        self.assertFalse(any(check.get("spearfishing") for check in self.world.checks))
        for job, quest in SB_JOB_UNLOCK_QUEST.items():
            native = self.world.locations[quest_check_id(quest)]
            item = self.world.create_item(JOB_ITEMS[job])
            self.assertEqual(data[job]["starting_cap"], 0)
            self.assertEqual(data[job]["first_unlock_cap"], 6 if job == "BLU" else 55)
            self.assertEqual(data[job].get("maximum_cap"), 50 if job == "BLU" else None)
            self.assertFalse(self.world.locations[quest_check_id(self.world.route.intro)].item_rule(item))
            self.assertTrue(native.item_rule(item))

    def test_shadowbringers_cutoffs_allow_only_eligible_content(self):
        duty_ids = {duty.id for duty in SHB_DUTIES}
        for goal, victory, duties, blu_cap in (
            ("shadowbringers", HADES_GOAL, SHB_STORY_DUTIES + SHB_BASE_OPTIONALS, 50),
            ("pre_endwalker", quest_check_id(LUNAR_IFRIT_QUEST), SHB_DUTIES, 70),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all", fates=2, blue_mage=True,
                                 extreme_duties=True, savage_duties=True, ultimate_duties=True)
                self.world.create_items()
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    state.collect(item)
                checks = self.world.checks
                self.assertEqual(len(checks), len({check["id"] for check in checks}))
                self.assertEqual(len(checks), len({check["name"] for check in checks}))
                self.assertTrue(all(location.can_reach(state) for location in self.world.locations.values()))
                self.assertEqual(self.world.goal, victory)
                self.assertEqual(self.world.job_caps["BLU"], blu_cap)
                self.assertNotIn("SGE", self.world.job_caps)
                self.assertNotIn("RPR", self.world.job_caps)
                self.assertEqual({check["duty_id"] for check in checks if check["kind"] == "duty_access"
                                  and check["duty_id"] in duty_ids}, {duty.id for duty in duties})
                self.assertEqual({check["aetheryte_id"] for check in checks if check["kind"] == "attunement"
                                  and check["zone"] in SHB_FIELD_ZONES | {"The Crystarium": (), "Eulmore": ()}},
                                 {entry[0] for entry in SHB_AETHERYTES})
                self.assertTrue(all(sum(check["kind"] == "fate" and check["zone"] == zone for check in checks) == 2
                                    for zone in SHB_FIELD_ZONES))
                self.assertEqual(quest_check_id(69602) in self.world.locations, goal == "pre_endwalker")
                self.assertTrue(any(check.get("spearfishing") and check["zone"] in SHB_FIELD_ZONES for check in checks))
                for job, quest in SHB_JOB_UNLOCK_QUEST.items():
                    item = self.world.create_item(JOB_ITEMS[job])
                    self.assertTrue(self.world.locations[quest_check_id(quest)].item_rule(item))
                    self.assertFalse(self.world.locations[ULTIMA_GOAL].item_rule(item))
                    self.assertEqual(self.world.fill_slot_data()["job_cap_rules"][job]["first_unlock_cap"], 65)
                for duty in duties:
                    access, *bosses = [check for check in checks if check.get("duty_id") == duty.id]
                    self.assertEqual(access["instance_id"], duty.instance)
                    locked = state.copy()
                    locked.remove(self.world.create_item(duty.title))
                    self.assertTrue(self.world.locations[access["id"]].can_reach(locked))
                    self.assertTrue(all(not self.world.locations[check["id"]].can_reach(locked) for check in bosses))

    def test_shadowbringers_role_progression_accepts_any_eligible_job_and_keeps_fishing_optional(self):
        self.setup_world(goal="shadowbringers", starting_class="lancer", fishing=False,
                         crafting_checks=0, gathering_checks=0)
        self.world.create_items()
        state = CollectionState(self.multiworld)
        tank_caps = {JOB_ITEMS[job] for job in ("MRD", "GLA", "DRK", "GNB")}
        withheld = {}
        for item in self.multiworld.itempool:
            if item.name in tank_caps and item.name not in withheld:
                withheld[item.name] = item
                continue
            state.collect(item)
        tank_finale = self.world.locations[quest_check_id(68784)]
        light = self.world.locations[quest_check_id(69186)]
        self.assertFalse(tank_finale.can_reach(state))
        state.collect(withheld[JOB_ITEMS["GNB"]])
        self.assertTrue(tank_finale.can_reach(state))
        self.assertTrue(light.can_reach(state))
        self.assertNotIn("FSH", self.world.job_caps)
        self.assertNotIn(quest_check_id(68777), self.world.locations)
        self.assertNotIn(quest_check_id(68778), self.world.locations)

    def test_endwalker_cutoffs_unlock_completable_duties_and_overworld(self):
        duty_ids = {duty.id for duty in EW_DUTIES}
        crystal_ids = {entry[0] for entry in EW_AETHERYTES}
        for goal, victory, duties in (
            ("endwalker", ZENOS_QUEST, EW_STORY_DUTIES + EW_BASE_OPTIONALS),
            ("pre_dawntrail", COLIBRI_QUEST, EW_DUTIES),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all", fates=2,
                                 extreme_duties=True, savage_duties=True, ultimate_duties=True)
                self.world.create_items()
                state = self.multiworld.get_all_state()
                checks = self.world.checks
                self.assertEqual(self.world.goal, quest_check_id(victory))
                self.assertNotIn(quest_check_id(70289), self.world.locations)
                self.assertEqual(len(checks), len({check["id"] for check in checks}))
                self.assertEqual(len(checks), len({check["name"] for check in checks}))
                self.assertTrue(all(location.can_reach(state) for location in self.world.locations.values()))
                self.assertTrue(all(self.world.location_name_to_id[check["name"]] == check["id"] for check in checks))
                self.assertEqual({check["duty_id"] for check in checks if check["kind"] == "duty_access"
                                  and check["duty_id"] in duty_ids}, {duty.id for duty in duties})
                self.assertEqual({check.get("aetheryte_id") for check in checks} & crystal_ids, crystal_ids)
                for zone in EW_FIELD_ZONES:
                    fates = [check for check in checks if check["kind"] == "fate" and check["zone"] == zone]
                    self.assertEqual(len(fates), 2)
                    locked = state.copy()
                    locked.remove(self.world.create_item(zone))
                    self.assertTrue(all(not self.world.locations[check["id"]].can_reach(locked) for check in fates))
                self.assertTrue(any(check.get("spearfishing") and check["zone"] in EW_FIELD_ZONES for check in checks))
                self.assertNotIn("BLU", self.world.job_caps)
                self.assertNotIn("VPR", self.world.job_caps)
                self.assertNotIn("PCT", self.world.job_caps)
                for job, quest in EW_JOB_UNLOCK_QUEST.items():
                    native = self.world.locations[quest_check_id(quest)]
                    self.assertTrue(native.item_rule(self.world.create_item(JOB_ITEMS[job])))
                    self.assertEqual(self.world.fill_slot_data()["job_cap_rules"][job]["first_unlock_cap"], 75)
                for duty in duties:
                    access, *bosses = [check for check in checks if check.get("duty_id") == duty.id]
                    self.assertEqual(access["instance_id"], duty.instance)
                    locked = state.copy()
                    locked.remove(self.world.create_item(duty.title))
                    self.assertTrue(self.world.locations[access["id"]].can_reach(locked))
                    self.assertTrue(all(not self.world.locations[check["id"]].can_reach(locked) for check in bosses))

    def test_endwalker_variant_routes_have_independent_bosses(self):
        self.setup_world(goal="pre_dawntrail", include_duties=("Aloalo Island", "Another Aloalo Island"),
                         fishing=False, crafting_checks=0, gathering_checks=0)
        checks = self.world.checks
        _, first, *routes = [check for check in checks if check.get("duty_id") == 961]
        self.assertIn("Quaqua", first["name"])
        self.assertEqual(len(routes), 4)
        for check in routes:
            self.assertEqual(check["checks"], [first["id"]])
            self.assertFalse(check["final_boss"])
        criterion = next(check for check in checks if check.get("duty_id") == 979 and check["kind"] == "duty_access")
        self.assertEqual(set(criterion["any_checks"]), {check["id"] for check in routes})
        self.assertNotIn(quest_check_id(70010), self.world.locations)

    def test_blue_mage_is_optional_in_every_eligible_route(self):
        for goal, cap in (("pre_shadowbringers", 50), ("pre_endwalker", 70), ("pre_dawntrail", 80)):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, crafting_checks=0, gathering_checks=0, fishing_checks=0)
                self.world.create_items()
                self.assertNotIn("BLU", self.world.job_caps)
                self.assertNotIn(quest_check_id(68728), self.world.locations)
                self.assertNotIn(JOB_ITEMS["BLU"], {item.name for item in self.multiworld.itempool})
                self.setup_world(goal=goal, crafting_checks=0, gathering_checks=0, fishing_checks=0, blue_mage=True)
                self.world.create_items()
                self.assertEqual(self.world.fill_slot_data()["job_cap_rules"]["BLU"]["maximum_cap"], cap)
                blue_item = self.world.create_item(JOB_ITEMS["BLU"])
                other_progression = self.world.create_item(JOB_ITEMS[self.world.route.job])
                native = self.world.locations[quest_check_id(68728)]
                self.assertTrue(native.item_rule(blue_item))
                self.assertFalse(native.item_rule(other_progression))
                self.assertFalse(self.world.locations[ULTIMA_GOAL].item_rule(blue_item))
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    if item.name != JOB_ITEMS["BLU"]:
                        state.collect(item)
                self.assertTrue(self.world.locations[self.world.goal].can_reach(state))

    def test_dawntrail_cutoffs_regions_and_jobs(self):
        duty_ids = {duty.id for duty in DT_DUTIES}
        for goal, victory, duties, crystals in (
            ("dawntrail", QUEEN_GOAL, DT_STORY_DUTIES + DT_BASE_OPTIONALS, DT_AETHERYTES[:-1]),
            ("pre_evercold", quest_check_id(THRALL_QUEST), DT_DUTIES, DT_AETHERYTES),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all", fates=2,
                                 extreme_duties=True, savage_duties=True, ultimate_duties=True)
                self.world.create_items()
                state = self.multiworld.get_all_state()
                checks = self.world.checks
                self.assertEqual(self.world.goal, victory)
                self.assertEqual(len(checks), len({check["id"] for check in checks}))
                self.assertEqual(len(checks), len({check["name"] for check in checks}))
                self.assertTrue(all(location.can_reach(state) for location in self.world.locations.values()))
                self.assertEqual({check["duty_id"] for check in checks if check["kind"] == "duty_access"
                                  and check["duty_id"] in duty_ids}, {duty.id for duty in duties})
                current = {check.get("aetheryte_id") for check in checks}
                self.assertEqual(current & {row[0] for row in DT_AETHERYTES}, {row[0] for row in crystals})
                for zone in DT_FIELD_ZONES:
                    fates = [check for check in checks if check["kind"] == "fate" and check["zone"] == zone]
                    self.assertEqual(len(fates), 2)
                    locked = state.copy()
                    locked.remove(self.world.create_item(zone))
                    self.assertTrue(all(not self.world.locations[check["id"]].can_reach(locked) for check in fates))
                self.assertNotIn("BST", self.world.job_caps)
                self.assertEqual(self.world.fill_slot_data()["job_cap_rules"]["VPR"]["first_unlock_cap"], 85)
                self.assertEqual(self.world.fill_slot_data()["job_cap_rules"]["PCT"]["first_unlock_cap"], 85)
                self.assertNotIn(quest_check_id(71014), self.world.locations)
                self.assertTrue(any(check["kind"] == "craft" and check["level"] == 100 for check in checks))

    def test_beastmaster_is_opt_in_and_keeps_other_progression_available(self):
        for goal in ("dawntrail", "pre_evercold"):
            self.setup_world(goal=goal, beastmaster=True, crafting_checks=0, gathering_checks=0, fishing_checks=0)
            self.world.create_items()
            self.assertEqual("BST" in self.world.job_caps, goal == "pre_evercold")
        beast = self.world.create_item(JOB_ITEMS["BST"])
        native = self.world.locations[quest_check_id(71026)]
        self.assertTrue(native.item_rule(beast))
        self.assertFalse(native.item_rule(self.world.create_item(CAP)))
        self.assertEqual(self.world.fill_slot_data()["job_cap_rules"]["BST"]["maximum_cap"], 50)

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

    def test_production_toggles_remove_only_the_disabled_jobs_and_checks(self):
        for goal in ("ultima_weapon", "pre_evercold"):
            for kind, jobs, options in (
                ("craft", CRAFTING_JOBS, {"crafting": False}),
                ("gather", GATHERING_JOBS, {"gathering": False}),
                ("fish", {"FSH"}, {"fishing": False}),
            ):
                with self.subTest(goal=goal, kind=kind):
                    self.setup_world(goal=goal, crafting_checks=12, gathering_checks=8, fishing_checks=4,
                                     recipe_level_unlocks=True, gathering_target_unlocks=True, **options)
                    self.world.create_items()
                    checks = self.world.fill_slot_data()["checks"]
                    self.assertEqual({check["kind"] for check in checks} & PRODUCTION_KINDS,
                                     PRODUCTION_KINDS - {kind})
                    self.assertTrue(jobs.isdisjoint(self.world.job_caps))
                    self.assertTrue(jobs.isdisjoint(self.world.fill_slot_data()["job_cap_items"]))
                    self.assertFalse(any(jobs.intersection(check.get("active_jobs", [check["job"]]))
                                         for check in checks))
                    state = self.multiworld.get_all_state()
                    self.assertTrue(all(location.can_reach(state) for location in self.world.locations.values()))
        self.setup_world(goal="prototype", crafting_checks=False)
        self.assertNotIn(BASE_ID + 7, self.world.locations)
        self.setup_world(goal="prototype", crafting=False)
        self.assertNotIn(BASE_ID + 7, self.world.locations)

    def test_spare_slots_and_archipelago_padding_always_use_traps(self):
        for goal in ("prototype", "ultima_weapon"):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, trap_percentage=0, crafting=False, gathering=False, fishing=False)
                self.world.create_items()
                pool = self.multiworld.itempool
                self.assertEqual(len(pool), len(self.world.locations))
                self.assertTrue(any(item.trap for item in pool))
                self.assertTrue(all(item.advancement or item.trap for item in pool))
                self.assertTrue(self.world.create_filler().trap)
                self.assertNotIn(ITEMS[FILLER], self.world.fill_slot_data()["items"])
                self.assertEqual(self.world.create_item(FILLER).code, BASE_ID + 4)

    def test_all_arr_class_upgrades_share_their_original_cap_item_ids(self):
        self.setup_world(goal="ultima_weapon")
        seed = self.world.fill_slot_data()
        for track, jobs in {
            "GLA": ("PLD",), "PGL": ("MNK",), "MRD": ("WAR",), "LNC": ("DRG",), "ARC": ("BRD",),
            "CNJ": ("WHM",), "THM": ("BLM",), "ACN": ("SMN", "SCH"), "ROG": ("NIN",),
        }.items():
            with self.subTest(track=track):
                for job in jobs:
                    self.assertEqual(seed["job_aliases"][job], track)
                    self.assertNotIn(job, seed["job_cap_items"])
                    self.assertTrue(any(check.get("active_jobs") == [job] and check["job"] == track
                                        for check in seed["checks"]))
                label = " / ".join((track, *jobs)) + " +5 Levels"
                code = BASE_ID if track == "MRD" else JOB_BASE + JOB_TRACKS.index(track)
                self.assertEqual(seed["items"][code], label)
                self.assertEqual(self.world.create_item(label).code, code)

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
        self.assertEqual(len(traps), len(pool) - sum(item.advancement for item in pool))
        self.assertTrue(all(item.name in TRAPS for item in traps))
        self.assertEqual({ITEMS[name] for name in TRAPS}, self.world.fill_slot_data()["trap_messages"].keys())

    def test_extreme_and_savage_are_separate_opt_ins(self):
        extreme = "The Minstrel's Ballad: Ultima's Bane"
        savage = "The Second Coil of Bahamut (Savage) - Turn 1"
        for extreme_on, savage_on in ((False, False), (True, False), (False, True), (True, True)):
            self.setup_world(goal="pre_heavensward", duty_preset="all" if not (extreme_on or savage_on) else "none",
                             include_duties=(extreme, savage) if not (extreme_on or savage_on) else (),
                             extreme_duties=extreme_on, savage_duties=savage_on)
            self.assertEqual(extreme in self.world.duty_unlocks, extreme_on)
            self.assertEqual(savage in self.world.duty_unlocks, savage_on)
            self.assertEqual(self.world.goal, VISHAP_GOAL)
        self.setup_world(goal="pre_heavensward", extreme_duties=True, savage_duties=True,
                         exclude_duties=(extreme, savage))
        self.assertNotIn(extreme, self.world.duty_unlocks)
        self.assertNotIn(savage, self.world.duty_unlocks)
        self.setup_world(goal="ultima_weapon", extreme_duties=True, savage_duties=True)
        self.assertNotIn(extreme, self.world.duty_unlocks)
        self.assertNotIn(savage, self.world.duty_unlocks)

    def test_ultimates_require_their_own_opt_in(self):
        ultimate = "The Unending Coil of Bahamut (Ultimate)"
        self.setup_world(goal="pre_shadowbringers", duty_preset="all", extreme_duties=True, savage_duties=True,
                         include_duties=(ultimate,))
        self.assertNotIn(ultimate, self.world.duty_unlocks)
        self.setup_world(goal="pre_dawntrail", ultimate_duties=True, exclude_duties=(ultimate,))
        self.assertNotIn(ultimate, self.world.duty_unlocks)
        self.assertEqual(4, sum(title.endswith(" (Ultimate)") for title in self.world.duty_unlocks))
        self.assertFalse(any(" (Savage)" in title or title.endswith(" (Extreme)")
                             for title in self.world.duty_unlocks))
        self.setup_world(goal="stormblood", ultimate_duties=True)
        self.assertNotIn(ultimate, self.world.duty_unlocks)

    def test_combat_role_presets_keep_only_eligible_job_quests_and_story_role_paths(self):
        for preset, starter, finale, jobs in (
            ("tank_only", "marauder", 68784, {"WAR", "PLD", "DRK", "GNB"}),
            ("healer_only", "arcanist", 68808, {"WHM", "SCH", "AST"}),
            ("melee_dps_only", "lancer", 68814, {"DRG", "MNK", "NIN", "SAM"}),
            ("magic_dps_only", "arcanist", 69164, {"BLM", "SMN", "RDM"}),
            ("physical_ranged_dps_only", "archer", 68814, {"BRD", "MCH", "DNC"}),
        ):
            with self.subTest(preset=preset):
                self.setup_world(goal="shadowbringers", starting_class=starter, job_preset=preset,
                                 crafting_checks=12, gathering_checks=8, fishing_checks=4, blue_mage=True)
                checks = {check["id"]: check for check in self.world.checks}
                slot = self.world.fill_slot_data()
                self.assertEqual(checks[quest_check_id(69186)]["any_checks"], [quest_check_id(finale)])
                self.assertEqual(set(checks[quest_check_id(finale)]["active_jobs"]), jobs)
                self.assertNotIn("BLU", slot["allowed_jobs"])
                self.assertIn("CUL", slot["allowed_jobs"])
                self.assertIn("FSH", slot["allowed_jobs"])
                if starter == "arcanist":
                    self.assertIn("ACN", slot["allowed_jobs"])
                self.assertTrue(all(set(check.get("active_jobs", ())).issubset(slot["allowed_jobs"])
                                    for check in self.world.checks))

    def test_job_lists_filter_shared_upgrades_and_production(self):
        self.setup_world(goal="shadowbringers", starting_class="arcanist",
                         include_jobs=("acn", "MIN", "FSH"), exclude_jobs=("SMN", "FSH"))
        slot = self.world.fill_slot_data()
        self.assertEqual(set(slot["allowed_jobs"]), {"ACN", "SCH", "MIN"})
        self.assertEqual(set(self.world.job_caps), {"ACN", "MIN"})
        self.assertEqual({check["job"] for check in self.world.checks if check["kind"] in PRODUCTION_KINDS}, {"MIN"})
        self.assertEqual(slot["job_aliases"]["SCH"], "ACN")
        for options in ({"job_preset": "tank_only"}, {"include_jobs": ("NIN",)}, {"exclude_jobs": ("ACN",)}):
            with self.subTest(options=options), self.assertRaisesRegex(OptionError, "starting_class arcanist"):
                self.setup_world(goal="ultima_weapon", starting_class="arcanist", **options)

    def test_arr_story_and_duties_can_progress_on_a_second_combat_track(self):
        for goal in ("ultima_weapon", "pre_heavensward"):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, include_jobs=("MRD", "ACN", "CUL"))
                self.world.create_items()
                state = CollectionState(self.multiworld)
                for item in self.multiworld.itempool:
                    if item.name not in (CAP, JOB_ITEMS["ACN"]):
                        state.collect(item)
                state.collect(self.world.create_item(CAP))  # Keep Marauder at the Armoury unlock level.
                self.assertTrue(self.world.locations[self.world.armory].can_reach(state))
                self.assertFalse(self.world.locations[DUTY_ACCESS].can_reach(state))
                for _ in range(self.world.cap_items_required("ACN", 50)):
                    state.collect(self.world.create_item(JOB_ITEMS["ACN"]))
                self.assertTrue(self.world.locations[DUTY_ACCESS].can_reach(state))
                self.assertTrue(self.world.locations[GOAL].can_reach(state))
                self.assertTrue(self.world.locations[self.world.goal].can_reach(state))
                checks = self.world.fill_slot_data()["checks"]
                self.assertTrue(all(set(check["job_tracks"]) == {"MRD", "ACN"}
                                    for check in checks if check["kind"] == "fate"))
                warrior = next(check for check in checks if check.get("quest_id") == 66585)
                self.assertEqual(warrior["active_jobs"], ["WAR"])
                self.assertFalse(self.world.locations[warrior["id"]].can_reach(state))
                if goal == "pre_heavensward":
                    relic = next(check for check in checks if check.get("quest_id") == 66655)
                    titan = next(check for check in checks if check.get("duty_id") == 60 and check["kind"] == "boss")
                    self.assertIn(titan["id"], relic["checks"])
                    self.assertFalse(self.world.locations[relic["id"]].can_reach(state))

    def test_limited_jobs_can_share_fates_and_eligible_duties(self):
        self.setup_world(goal="pre_evercold", blue_mage=True, beastmaster=True, ultimate_duties=True,
                         crafting_checks=0, gathering_checks=0, fishing_checks=0, fates=1)
        checks = self.world.checks
        msq = next(check for check in checks if check.get("quest_id") == THRALL_QUEST)
        ultimate = next(check for check in checks if check["kind"] == "boss" and check["duty_id"] == 1094)
        for check in (msq, ultimate):
            self.assertTrue({"BLU", "BST"}.isdisjoint(check["job_tracks"]))
        for check in (next(check for check in checks if check["kind"] == "fate"),
                      next(check for check in checks if check["id"] == GOAL)):
            self.assertTrue({"BLU", "BST"}.issubset(check["job_tracks"]))

    def test_optional_presets_respect_goal_cutoffs_and_do_not_change_victory(self):
        for goal, expected, victory in (
            ("ultima_weapon", LEVELING_DUNGEONS, ULTIMA_GOAL),
            ("pre_heavensward", OPTIONAL_DUTIES, VISHAP_GOAL),
        ):
            with self.subTest(goal=goal):
                self.setup_world(goal=goal, duty_preset="all", extreme_duties=True, savage_duties=True)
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
                for check in self.world.checks:
                    if check["kind"] in PRODUCTION_KINDS:
                        self.assertIn(ITEMS[JOB_ITEMS[check["job"]]], check["items"])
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
                salt = self.world.locations[BASE_ID + 7]
                self.assertTrue(salt.can_reach(state))
                for _ in range(state.count(CUL, 1)):
                    state.remove(self.world.create_item(CUL))
                self.assertFalse(salt.can_reach(state))
                state.collect(self.world.create_item(CUL))
                self.assertTrue(salt.can_reach(state))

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
        del self.placement[self.western_check]
        self.placement[BASE_ID + 6] = WEST
        with self.assertRaisesRegex(ValueError, "unreachable placement"):
            self.validate()

    def test_reachable_zone_reward_cannot_arrive_before_entry_level(self):
        del self.placement[self.western_check]
        self.placement[BASE_ID + 5] = WEST
        with self.assertRaisesRegex(ValueError, "combat job cap of 10 for Western La Noscea"):
            self.validate()

    def test_region_entry_requires_cap_parent_and_story(self):
        self.setup_world(goal="dawntrail", starting_class="archer", fates=0,
                         crafting_checks=0, gathering_checks=0, fishing_checks=0)
        world = self.world
        opening = world.locations[quest_check_id(world.route.intro)]
        self.assertFalse(opening.item_rule(world.create_item("Tuliyollal")))
        self.assertFalse(opening.item_rule(world.create_item("Northern Thanalan")))
        caps = Counter({JOB_ITEMS["ARC"]: 2, "Mor Dhona": 1})
        self.assertIn("cap of 40", world.native_unlock_problem("Northern Thanalan", set(), caps))
        caps[JOB_ITEMS["ARC"]] = 17
        self.assertIn("Old Sharlayan", world.native_unlock_problem("Tuliyollal", set(), caps))
        caps["Old Sharlayan"] = 1
        departure = quest_check_id(70289)
        self.assertEqual(world.locations[departure].name, world.native_unlock_problem("Tuliyollal", set(), caps))
        self.assertIsNone(world.native_unlock_problem("Tuliyollal", {departure}, caps))

    def test_arr_region_routes_start_from_the_selected_capital(self):
        for starter, nearby, travel_from, foreign in (
            ("marauder", "Lower La Noscea", "Limsa Lominsa", "Gridania"),
            ("archer", "North Shroud", "Gridania", "Ul'dah"),
            ("gladiator", "Western Thanalan", "Ul'dah", "Limsa Lominsa"),
        ):
            with self.subTest(starter=starter):
                self.setup_world(goal="ultima_weapon", starting_class=starter,
                                 crafting_checks=0, gathering_checks=0, fishing_checks=0)
                world = self.world
                self.assertEqual(world.region_access[nearby][1], travel_from)
                self.assertIsNone(world.native_unlock_problem(nearby, set(), Counter()))
                caps = Counter({JOB_ITEMS[world.route.job]: 2})
                self.assertIsNotNone(world.native_unlock_problem(foreign, set(), caps))
                self.assertIsNone(world.native_unlock_problem(foreign, {world.envoy}, caps))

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
        state.collect(self.world.create_item(JOB_ITEMS["GLA"]))
        self.assertFalse(location.can_reach(state))
        state.collect(self.world.create_item(JOB_ITEMS["GLA"]))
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
