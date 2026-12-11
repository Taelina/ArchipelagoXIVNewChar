from collections import Counter
from dataclasses import dataclass
from graphlib import TopologicalSorter
import logging

from BaseClasses import CollectionState, Item, ItemClassification, Location, LocationProgressType, Region
from Fill import swap_location_item
from Options import Choice, DefaultOnToggle, NamedRange, OptionError, OptionSet, PerGameCommonOptions, Range, Toggle
from worlds.AutoWorld import World

from .catalog import (
    ALL_DUTIES, BASE_DUTIES, BASE_ID, DUNGEONS, FILLER, ITEMS, NATIVE_REQUIREMENTS,
    GOAL, HADES_GOAL, QUEEN_GOAL, JOB_ITEMS, SHINRYU_GOAL, THORDAN_GOAL, TRAPS, ULTIMA_GOAL, VISHAP_GOAL, catalog,
)
from .dawntrail import (DT_BASE_OPTIONALS, DT_DUTIES, DT_JOB_START, DT_JOB_UNLOCK_QUEST,
                         DT_OPTIONAL_DUNGEONS, DT_OPTIONAL_DUTIES, DT_OPTIONAL_RAIDS, DT_OPTIONAL_TRIALS,
                         DT_PATCH_STORY_DUTIES, DT_SOURCES, DT_STORY_DUTIES, THRALL_QUEST)
from .endwalker import (
    COLIBRI_QUEST, EW_BASE_OPTIONALS, EW_CRITERION_DUTIES, EW_DUTIES, EW_JOB_START, EW_JOB_UNLOCK_QUEST, EW_OPTIONAL_DUNGEONS,
    EW_OPTIONAL_DUTIES, EW_OPTIONAL_RAIDS, EW_OPTIONAL_TRIALS, EW_PATCH_STORY_DUTIES, EW_SOURCES,
    EW_STORY_DUTIES, EW_VARIANT_DUTIES, ZENOS_QUEST,
)

from .heavensward import (
    GRYNEWAHT_QUEST, HW_DUSK_VIGIL, HW_DUTIES, HW_JOB_START, HW_JOB_UNLOCK_QUEST, HW_OPTIONAL_DUNGEONS,
    HW_OPTIONAL_DUTIES, HW_OPTIONAL_RAIDS, HW_OPTIONAL_TRIALS, HW_PATCH_STORY_DUTIES, HW_SOURCES, HW_STORY_DUTIES,
)
from .overworld import MAX_FATES, fate_checks
from .optional_duties import LEVELING_DUNGEONS, OPTIONAL_DUTIES, OPTIONAL_DUTY_NAMES, OPTIONAL_PRESETS
from .production import GATHER_PERMITS, PRODUCTION_KINDS, RECIPE_BANDS, production_checks
from .quest_catalog import (
    CLASS_UPGRADES, CRAFTING_JOBS, GATHERING_JOBS, GUILDS, JOB_ALIASES, START_ROUTES, add_quests, quest_check_id,
)
from .region_access import QUEST_TRAVEL, region_access
from .shadowbringers import (
    LUNAR_IFRIT_QUEST, SHB_BASE_OPTIONALS, SHB_DUTIES, SHB_JOB_START, SHB_JOB_UNLOCK_QUEST,
    SHB_OPTIONAL_DUNGEONS, SHB_OPTIONAL_DUTIES, SHB_OPTIONAL_RAIDS, SHB_OPTIONAL_TRIALS,
    SHB_PATCH_STORY_DUTIES, SHB_SOURCES, SHB_STORY_DUTIES,
)
from .stormblood import (
    BLUE_MAGE_AVAILABLE_QUEST, ELIDIBUS_QUEST, SB_DUTIES, SB_JOB_START, SB_JOB_UNLOCK_QUEST, SB_OPTIONAL_DUNGEONS,
    SB_OPTIONAL_DUTIES, SB_OPTIONAL_RAIDS, SB_OPTIONAL_TRIALS, SB_PATCH_STORY_DUTIES,
    SB_SHISUI, SB_SOURCES, SB_STORY_DUTIES,
)

STANDALONE_JOB_START = HW_JOB_START | SB_JOB_START | SHB_JOB_START | EW_JOB_START | DT_JOB_START | {"BST": 1}
STANDALONE_JOB_QUESTS = HW_JOB_UNLOCK_QUEST | SB_JOB_UNLOCK_QUEST | SHB_JOB_UNLOCK_QUEST | EW_JOB_UNLOCK_QUEST | DT_JOB_UNLOCK_QUEST | {"BST": 71026}
STANDALONE_JOB_ITEM_GATES = STANDALONE_JOB_QUESTS | {"BLU": BLUE_MAGE_AVAILABLE_QUEST, "BST": 70058}
JOB_TRACK_BY_ITEM = {JOB_ITEMS[job]: (job, guild) for job, guild in GUILDS.items()}
PRODUCTION_JOBS = CRAFTING_JOBS | GATHERING_JOBS | {"FSH"}
LIMITED_JOBS = {"BLU", "BST"}
LIMITED_JOB_RESTRICTED_DUTIES = EW_VARIANT_DUTIES | EW_CRITERION_DUTIES.keys() | {
    *(duty + 1 for duty in EW_CRITERION_DUTIES), 1066, 1084,
    *(duty.id for duty in SB_DUTIES + SHB_DUTIES + EW_DUTIES + DT_DUTIES if duty.title.endswith(" (Ultimate)")),
}
JOB_PRESETS = {
    "tank_only": frozenset(("PLD", "WAR", "DRK", "GNB")),
    "healer_only": frozenset(("WHM", "SCH", "AST", "SGE")),
    "melee_dps_only": frozenset(("MNK", "DRG", "NIN", "SAM", "RPR", "VPR")),
    "magic_dps_only": frozenset(("BLM", "SMN", "RDM", "PCT")),
    "physical_ranged_dps_only": frozenset(("BRD", "MCH", "DNC")),
}


class StartingClass(Choice):
    """The class selected during ARR character creation."""
    display_name = "Starting Class"
    option_marauder = 0
    option_arcanist = 1
    option_lancer = 2
    option_archer = 3
    option_conjurer = 4
    option_gladiator = 5
    option_pugilist = 6
    option_thaumaturge = 7
    default = 0


class JobPreset(Choice):
    """Restrict combat jobs to a role. Production jobs keep their own settings."""
    display_name = "Job Preset"
    option_all = 0
    option_tank_only = 1
    option_healer_only = 2
    option_melee_dps_only = 3
    option_magic_dps_only = 4
    option_physical_ranged_dps_only = 5
    default = 0


class JobList(OptionSet):
    valid_keys = frozenset(job.lower() for job in JOB_ALIASES)
    valid_keys_casefold = True


class IncludeJobs(JobList):
    """Allow only the listed class or job abbreviations. An empty list allows all jobs in the preset."""
    display_name = "Include Jobs"


class ExcludeJobs(JobList):
    """Remove the listed classes or jobs. A base class excludes its whole family."""
    display_name = "Exclude Jobs"


class FatesPerZone(Range):
    """The same number of FATE checks in every supported field zone in the seed."""
    display_name = "FATEs per Zone"
    range_start = 0
    range_end = MAX_FATES
    default = 3

    @classmethod
    def from_any(cls, value):
        if isinstance(value, dict):
            raise OptionError("fates_per_zone takes one global number, not a zone mapping.")
        return super().from_any(value)


class SyncedDuties(Toggle):
    """Require synced clears for duty boss checks."""
    display_name = "Synced Duties Only"


class ArrGoal(Choice):
    """Choose a story cutoff from Ultima Weapon through Thrall Subjugator. Prototype keeps the short test routes."""
    display_name = "Story Goal"
    option_prototype = 0
    option_ultima_weapon = 1
    option_pre_heavensward = 2
    option_heavensward = 3
    option_pre_stormblood = 4
    option_stormblood = 5
    option_pre_shadowbringers = 6
    option_shadowbringers = 7
    option_pre_endwalker = 8
    option_endwalker = 9
    option_pre_dawntrail = 10
    option_dawntrail = 11
    option_pre_evercold = 12
    default = 1


class ExtraDungeons(Range):
    """Sample extra dungeons in prototype mode."""
    display_name = "Extra ARR MSQ Dungeons"
    range_start = 0
    range_end = len(DUNGEONS)
    default = 0


class GrandCompany(Choice):
    """Select the Grand Company branch of the ARR main scenario."""
    display_name = "Grand Company"
    option_twin_adder = 0
    option_maelstrom = 1
    option_immortal_flames = 2
    default = 1


class CraftingGatheringProgression(Toggle):
    """Allow crafted and gathered item checks, including fish, to hold advancement items."""
    display_name = "Crafting and Gathering Progression"


class Crafting(DefaultOnToggle):
    """Include crafting classes, their quests, and crafted item checks."""
    display_name = "Include Crafting"


class Gathering(DefaultOnToggle):
    """Include Miner and Botanist, their quests, and gathering item checks."""
    display_name = "Include Gathering"


class Fishing(DefaultOnToggle):
    """Include Fisher, its quests, and fishing item checks."""
    display_name = "Include Fishing"


class BlueMage(Toggle):
    """Include the eligible Blue Mage quests and cap items as side content."""
    display_name = "Include Blue Mage"


class Beastmaster(Toggle):
    """Include Beastmaster quest checks and cap items in the pre-Evercold route."""
    display_name = "Include Beastmaster"


class ProductionCheckCount(NamedRange):
    """Total randomly selected checks. Use all to include every target at the selected goal cutoff."""
    range_start = 0
    range_end = 10_000
    special_range_names = {"all": -1, "off": 0, "false": 0}


class CraftingChecks(ProductionCheckCount):
    display_name = "Crafting Checks"
    default = 24


class GatheringChecks(ProductionCheckCount):
    display_name = "Gathering Checks"
    default = 16


class FishingChecks(ProductionCheckCount):
    display_name = "Fishing Checks"
    default = 6


class RecipeLevelUnlocks(Toggle):
    """Add shared permits for selected recipes in ten-level bands."""
    display_name = "Recipe Level Unlocks"


class GatheringTargetUnlocks(Toggle):
    """Add one permit for each selected mining or botany material, shared by its checks across zones."""
    display_name = "Gathering Target Unlocks"


class TrapPercentage(Range):
    """Legacy YAML setting. All slots left after unlock items now contain cosmetic traps."""
    display_name = "Trap Percentage (Legacy)"
    range_start = 0
    range_end = 100
    default = 100


class OptionalDutyPreset(Choice):
    """Include none, dungeons, trials, raids, or all eligible optional duties, subject to difficulty toggles."""
    display_name = "Optional Duty Preset"
    option_none = 0
    option_dungeons = 1
    option_trials = 2
    option_raids = 3
    option_all = 4
    default = 0


class ExtremeDuties(Toggle):
    """Add eligible Extreme trials, including The Minstrel's Ballad, regardless of optional duty preset."""
    display_name = "Extreme Duties"


class SavageDuties(Toggle):
    """Add eligible Savage raids and Criterion Savage duties regardless of optional duty preset."""
    display_name = "Savage Duties"


class UltimateDuties(Toggle):
    """Add eligible Ultimate duties regardless of optional duty preset. Native unlock requirements still apply."""
    display_name = "Ultimate Duties"


class OptionalDutyNames(OptionSet):
    """Exact Duty Finder titles. Includes respect difficulty toggles and excludes take precedence."""
    valid_keys = frozenset(OPTIONAL_DUTY_NAMES) | {
        duty.title for duty in HW_OPTIONAL_DUTIES + SB_OPTIONAL_DUTIES + SHB_OPTIONAL_DUTIES + EW_OPTIONAL_DUTIES + DT_OPTIONAL_DUTIES
    }


class IncludeOptionalDuties(OptionalDutyNames):
    display_name = "Include Optional Duties"


class ExcludeOptionalDuties(OptionalDutyNames):
    display_name = "Exclude Optional Duties"


@dataclass
class FFXIVOptions(PerGameCommonOptions):
    starting_class: StartingClass
    job_preset: JobPreset
    include_jobs: IncludeJobs
    exclude_jobs: ExcludeJobs
    fates_per_zone: FatesPerZone
    synced_duties: SyncedDuties
    extra_dungeons: ExtraDungeons
    goal: ArrGoal
    grand_company: GrandCompany
    crafting: Crafting
    gathering: Gathering
    fishing: Fishing
    blue_mage: BlueMage
    beastmaster: Beastmaster
    crafting_gathering_progression: CraftingGatheringProgression
    crafting_checks: CraftingChecks
    gathering_checks: GatheringChecks
    fishing_checks: FishingChecks
    recipe_level_unlocks: RecipeLevelUnlocks
    gathering_target_unlocks: GatheringTargetUnlocks
    trap_percentage: TrapPercentage
    optional_duty_preset: OptionalDutyPreset
    extreme_duties: ExtremeDuties
    savage_duties: SavageDuties
    ultimate_duties: UltimateDuties
    include_optional_duties: IncludeOptionalDuties
    exclude_optional_duties: ExcludeOptionalDuties


class FFXIVItem(Item):
    game = "FFXIV New Character"


class FFXIVLocation(Location):
    game = FFXIVItem.game


class FFXIVWorld(World):
    """FFXIV story duties and their starting routes."""
    game = FFXIVItem.game
    options_dataclass = FFXIVOptions
    options: FFXIVOptions
    item_name_to_id = ITEMS
    location_name_to_id = {
        entry["name"]: entry["id"]
        for route in START_ROUTES.values()
        for company in range(3)
        for entry in add_quests(catalog(MAX_FATES, ALL_DUTIES, vishap=True, route=route, company=company,
                                       optional_duties=OPTIONAL_DUTIES, hw_duties=HW_DUTIES, heavensward=True,
                                       sb_duties=SB_DUTIES, post_sb=True, shb_duties=SHB_DUTIES,
                                       ew_duties=EW_DUTIES, dt_duties=DT_DUTIES, post_dt=True),
                                12, company, True, route, blue_mage=True, beastmaster=True)
    } | {
        entry["name"]: entry["id"]
        for story in range(1, 13)
        for entry in production_checks(BASE_ID, 0, 0, "", fishing=True, post_arr=story >= 2,
                                       heavensward=story >= 3, post_hw=story >= 4,
                                       stormblood=story >= 5, post_sb=story >= 6,
                                       shadowbringers=story >= 7, post_shb=story >= 8,
                                       endwalker=story >= 9, post_ew=story >= 10,
                                       dawntrail=story >= 11, post_dt=story >= 12)
    }

    def select_jobs(self):
        include = {job.upper() for job in self.options.include_jobs.value}
        exclude = {job.upper() for job in self.options.exclude_jobs.value}
        jobs = JOB_ALIASES.keys() - CLASS_UPGRADES.keys()
        if include:
            jobs = {job for job in jobs if job in include or JOB_ALIASES[job] in include}
        if self.options.job_preset.current_key != "all":
            jobs &= JOB_PRESETS[self.options.job_preset.current_key] | PRODUCTION_JOBS
        jobs = {job for job in jobs if job not in exclude and JOB_ALIASES[job] not in exclude}
        for enabled, group in (
            (self.options.crafting.value, CRAFTING_JOBS), (self.options.gathering.value, GATHERING_JOBS),
            (self.options.fishing.value, {"FSH"}), (self.options.blue_mage.value, {"BLU"}),
            (self.options.beastmaster.value, {"BST"}),
        ):
            if not enabled:
                jobs.difference_update(group)
        return jobs | {JOB_ALIASES[job] for job in jobs}

    def create_regions(self):
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        prototype = self.options.goal == ArrGoal.option_prototype
        self.route = START_ROUTES[self.options.starting_class.current_key]
        self.enabled_jobs = self.select_jobs()
        if self.route.job not in self.enabled_jobs:
            raise OptionError(f"{self.player_name}: starting_class {self.options.starting_class.current_key} "
                              "must be enabled by job_preset, include_jobs, and exclude_jobs.")
        self.armory = quest_check_id(self.route.armory)
        self.envoy = quest_check_id(self.route.envoy)
        story = max(1, self.options.goal.value)
        # Level-100 role checks can use several jobs. A story milestone at the
        # native unlock level also proves the corresponding job can be acquired.
        self.job_availability = STANDALONE_JOB_ITEM_GATES.copy()
        if story >= 11:
            self.job_availability.update(GNB=GRYNEWAHT_QUEST, DNC=GRYNEWAHT_QUEST,
                                         SGE=ELIDIBUS_QUEST, RPR=ELIDIBUS_QUEST,
                                         VPR=LUNAR_IFRIT_QUEST, PCT=LUNAR_IFRIT_QUEST)
        post_arr = story >= 2
        heavensward = story >= 3
        stormblood = story >= 5
        post_sb = story >= 6
        shadowbringers = story >= 7
        post_shb = story >= 8
        endwalker = story >= 9
        post_ew = story >= 10
        preset = self.options.optional_duty_preset.current_key
        includes = self.options.include_optional_duties.value
        excludes = self.options.exclude_optional_duties.value

        def select_optional(title, in_preset):
            if title in excludes:
                return False
            if title.endswith(" (Extreme)") or title.startswith("The Minstrel's Ballad:"):
                return bool(self.options.extreme_duties.value)
            if " (Savage)" in title:
                return bool(self.options.savage_duties.value)
            if title.endswith(" (Ultimate)"):
                return bool(self.options.ultimate_duties.value)
            return in_preset or title in includes

        optional = {duty for title, duty in OPTIONAL_DUTY_NAMES.items()
                    if select_optional(title, duty in OPTIONAL_PRESETS[preset])}
        if prototype:
            optional.clear()
        elif not post_arr:
            optional.intersection_update(LEVELING_DUNGEONS)
        hw_optional = {
            "none": (), "dungeons": HW_OPTIONAL_DUNGEONS, "trials": HW_OPTIONAL_TRIALS,
            "raids": HW_OPTIONAL_RAIDS, "all": HW_OPTIONAL_DUTIES,
        }[preset]
        hw_duties = ()
        if heavensward:
            eligible = HW_OPTIONAL_DUTIES if story >= 4 else (HW_DUSK_VIGIL,)
            hw_duties = HW_STORY_DUTIES
            if story >= 4:
                hw_duties += HW_PATCH_STORY_DUTIES
            hw_duties += tuple(duty for duty in eligible if select_optional(duty.title, duty in hw_optional))
        sb_duties = ()
        if stormblood:
            sb_optional = {
                "none": (), "dungeons": SB_OPTIONAL_DUNGEONS, "trials": SB_OPTIONAL_TRIALS,
                "raids": SB_OPTIONAL_RAIDS, "all": SB_OPTIONAL_DUTIES,
            }[preset]
            eligible = SB_OPTIONAL_DUTIES if post_sb else (SB_SHISUI,)
            sb_duties = SB_STORY_DUTIES + (SB_PATCH_STORY_DUTIES if post_sb else ())
            sb_duties += tuple(duty for duty in eligible if select_optional(duty.title, duty in sb_optional))
        shb_duties = ()
        if shadowbringers:
            shb_optional = {
                "none": (), "dungeons": SHB_OPTIONAL_DUNGEONS, "trials": SHB_OPTIONAL_TRIALS,
                "raids": SHB_OPTIONAL_RAIDS, "all": SHB_OPTIONAL_DUTIES,
            }[preset]
            eligible = SHB_OPTIONAL_DUTIES if post_shb else SHB_BASE_OPTIONALS
            shb_duties = SHB_STORY_DUTIES + (SHB_PATCH_STORY_DUTIES if post_shb else ())
            shb_duties += tuple(duty for duty in eligible if select_optional(duty.title, duty in shb_optional))
        ew_duties = ()
        if endwalker:
            ew_optional = {
                "none": (), "dungeons": EW_OPTIONAL_DUNGEONS, "trials": EW_OPTIONAL_TRIALS,
                "raids": EW_OPTIONAL_RAIDS, "all": EW_OPTIONAL_DUTIES,
            }[preset]
            eligible = EW_OPTIONAL_DUTIES if post_ew else EW_BASE_OPTIONALS
            ew_duties = EW_STORY_DUTIES + (EW_PATCH_STORY_DUTIES if post_ew else ())
            ew_duties += tuple(duty for duty in eligible if select_optional(duty.title, duty in ew_optional))
        dt_duties = ()
        if story >= 11:
            dt_optional = {"none": (), "dungeons": DT_OPTIONAL_DUNGEONS, "trials": DT_OPTIONAL_TRIALS,
                           "raids": DT_OPTIONAL_RAIDS, "all": DT_OPTIONAL_DUTIES}[preset]
            eligible = DT_OPTIONAL_DUTIES if story >= 12 else DT_BASE_OPTIONALS
            dt_duties = DT_STORY_DUTIES + (DT_PATCH_STORY_DUTIES if story >= 12 else ())
            dt_duties += tuple(duty for duty in eligible if select_optional(duty.title, duty in dt_optional))
        self.dungeons = (
            sorted(self.random.sample(DUNGEONS, self.options.extra_dungeons.value))
            if prototype else ALL_DUTIES if post_arr else BASE_DUTIES
        )
        fate_count = self.options.fates_per_zone.value
        self.checks = catalog(fate_count, self.dungeons, vishap=post_arr, route=self.route, prototype=prototype,
                              company=self.options.grand_company.value, optional_duties=optional,
                              hw_duties=hw_duties, heavensward=heavensward, sb_duties=sb_duties, post_sb=post_sb,
                              shb_duties=shb_duties, ew_duties=ew_duties, dt_duties=dt_duties, post_dt=story >= 12)
        enabled_ids = {check["id"] for check in self.checks}
        self.duty_unlocks = [name for name, (code, _) in NATIVE_REQUIREMENTS.items() if code in enabled_ids]
        if prototype:
            self.goal = self.checks[-1]["id"] if self.dungeons else GOAL
        else:
            self.goal = (ULTIMA_GOAL, VISHAP_GOAL, THORDAN_GOAL, quest_check_id(GRYNEWAHT_QUEST),
                         SHINRYU_GOAL, quest_check_id(ELIDIBUS_QUEST),
                         HADES_GOAL, quest_check_id(LUNAR_IFRIT_QUEST),
                         quest_check_id(ZENOS_QUEST), quest_check_id(COLIBRI_QUEST),
                         QUEEN_GOAL, quest_check_id(THRALL_QUEST))[story - 1]
        disabled_jobs = JOB_ALIASES.keys() - self.enabled_jobs
        if "MRD" in disabled_jobs:
            # The legacy ARR Marauder rows also exist outside the quest catalog.
            self.checks = [check for check in self.checks if check["id"] not in (BASE_ID + 3, BASE_ID + 4)]
        add_quests(self.checks, story, self.options.grand_company.value, bool(self.options.fishing.value),
                   self.route, opening_only=prototype, blue_mage=bool(self.options.blue_mage.value),
                   beastmaster=bool(self.options.beastmaster.value), disabled_jobs=disabled_jobs)
        if prototype:
            self.checks.extend(fate_checks(BASE_ID, fate_count, self.route.job,
                                           {check["zone"] for check in self.checks}))
        salt = next(check for check in self.checks if check["id"] == BASE_ID + 7)
        if self.route.capital != GUILDS["CUL"]:
            salt["checks"].append(self.envoy)
        self.production_permits = set()
        if not prototype or "CUL" not in self.enabled_jobs or self.options.crafting_checks.value == 0:
            self.checks.remove(salt)
        if not prototype:
            self.add_production_checks(salt, story)
        self.job_caps = {}
        for check in self.checks:
            if check["kind"] in PRODUCTION_KINDS:
                unlock = ITEMS[JOB_ITEMS[check["job"]]]
                if unlock not in check["items"]:
                    check["items"].append(unlock)
            for job in check.get("job_tracks", (check["job"],)):
                self.job_caps[job] = max(self.job_caps.get(job, 0), check["level"])
        self.job_items = {job: ITEMS[JOB_ITEMS[job]] for job in self.job_caps}
        combat_jobs = sorted(self.job_caps.keys() - PRODUCTION_JOBS)
        regular_jobs = [job for job in combat_jobs if job not in LIMITED_JOBS]
        for check in self.checks:
            if check["kind"] == "quest" and "active_jobs" not in check:
                check["job_tracks"] = regular_jobs
            elif check["kind"] in ("fate", "boss", "duty_access"):
                check["job_tracks"] = (
                    regular_jobs if check.get("duty_id") in LIMITED_JOB_RESTRICTED_DUTIES else combat_jobs
                )
        entrances = {check["duty_id"]: check["zone"] for check in self.checks
                     if check["kind"] == "duty_access"}
        sources = {check["zone"]: check["source_region"] for check in self.checks if check.get("source_region")}
        if heavensward:
            sources.update(HW_SOURCES)
        zones = {check["zone"] for check in self.checks if check["kind"] != "boss"}
        if stormblood:
            sources.update({zone: parent for zone, parent in SB_SOURCES.items() if zone in zones})
        if shadowbringers:
            sources.update({zone: parent for zone, parent in SHB_SOURCES.items() if zone in zones})
        if endwalker:
            sources.update({zone: parent for zone, parent in EW_SOURCES.items() if zone in zones})
        if story >= 11:
            sources.update({zone: parent for zone, parent in DT_SOURCES.items() if zone in zones})
        zones.update(sources.values())
        self.region_keys = {zone: ITEMS[zone] for zone in sorted(zones - self.route.open_regions)}
        check_ids = {check["id"] for check in self.checks}
        self.region_access = {zone: region_access(zone, sources, self.route, self.options.grand_company.value, check_ids)
                              for zone in self.region_keys}
        self.region_jobs = frozenset(regular_jobs)
        sources.update({zone: parent for zone, (_, parent, _) in self.region_access.items() if parent in zones})
        self.regions = {}
        for zone in sorted(zones):
            region = Region(zone, self.player, self.multiworld)
            self.regions[zone] = region
            self.multiworld.regions.append(region)
        for zone, region in self.regions.items():
            parent = self.regions[sources[zone]] if zone in sources else menu
            parent.connect(region, rule=lambda state, zone=zone:
                           zone not in self.region_keys or state.has(zone, self.player))

        self.locations = {}
        for check in self.checks:
            zone = check["zone"]
            if check["kind"] == "boss":
                entrance = entrances[check["duty_id"]]
                if zone not in self.regions:
                    region = Region(zone, self.player, self.multiworld)
                    self.regions[zone] = region
                    self.multiworld.regions.append(region)
                    self.regions[entrance].connect(region, rule=lambda state, duty_name=zone:
                                                   state.has(duty_name, self.player))
            else:
                entrance = zone
            if (guild_key := self.region_keys.get(check.get("guild_region"))) is not None and guild_key not in check["items"]:
                check["items"].append(guild_key)
            travel_key = self.region_keys.get(QUEST_TRAVEL.get(check["id"]))
            if travel_key is not None:
                check["items"].append(travel_key)
            required_zone = entrance
            while required_zone is not None:
                if (key := self.region_keys.get(required_zone)) is not None and key not in check["items"]:
                    check["items"].append(key)
                required_zone = sources.get(required_zone)
            region = self.regions[zone]
            location = FFXIVLocation(self.player, check["name"], check["id"], region)
            self.locations[check["id"]] = location
            region.locations.append(location)
        victory = FFXIVLocation(self.player, "Victory", None, menu)
        victory.place_locked_item(FFXIVItem("Victory", ItemClassification.progression, None, self.player))
        victory.access_rule = self.locations[self.goal].can_reach
        menu.locations.append(victory)

    def add_production_checks(self, salt, story):
        counts = {
            "craft": self.options.crafting_checks.value if self.options.crafting.value else 0,
            "gather": self.options.gathering_checks.value if self.options.gathering.value else 0,
            "fish": self.options.fishing_checks.value if self.options.fishing.value else 0,
        }
        if not any(counts.values()):
            return
        candidates = [salt, *production_checks(BASE_ID, self.armory, self.envoy, self.route.capital,
                                              bool(self.options.fishing.value), post_arr=story >= 2,
                                              heavensward=story >= 3, post_hw=story >= 4,
                                              stormblood=story >= 5, post_sb=story >= 6,
                                              shadowbringers=story >= 7, post_shb=story >= 8,
                                              endwalker=story >= 9, post_ew=story >= 10,
                                       dawntrail=story >= 11, post_dt=story >= 12)]
        for kind, count in counts.items():
            available = [check for check in candidates if check["kind"] == kind and check["job"] in self.enabled_jobs]
            selected = available if count == -1 or count >= len(available) else self.random.sample(available, count)
            for check in selected:
                permit = None
                if kind == "craft" and self.options.recipe_level_unlocks.value:
                    permit = RECIPE_BANDS[(check["level"] - 1) // 10]
                elif kind == "gather" and self.options.gathering_target_unlocks.value:
                    permit = GATHER_PERMITS[check["item_id"]]
                if permit is not None:
                    self.production_permits.add(permit)
                    check["items"].append(ITEMS[permit])
            self.checks.extend(sorted(selected, key=lambda check: check["id"]))

    def set_rules(self):
        names = {code: name for name, code in ITEMS.items()}
        by_id = {check["id"]: check for check in self.checks}
        dependencies = {code: set(check["checks"]) | set(check.get("any_checks", ()))
                        for code, check in by_id.items()}
        requirements = {}
        self.required_checks = {}
        # Flatten the long MSQ chain once. Checking each predecessor recursively on
        # every fill probe would repeatedly traverse the same dungeon/quest branches.
        for code in TopologicalSorter(dependencies).static_order():
            check = by_id[code]
            items = set(check["items"])
            levels = {tuple(check.get("job_tracks", (check["job"],))): check["level"]}
            alternatives = {tuple(check["any_checks"])} if check.get("any_checks") else set()
            for parent in check["checks"]:
                parent_items, parent_levels, parent_alternatives = requirements[parent]
                items.update(parent_items)
                alternatives.update(parent_alternatives)
                for job, level in parent_levels.items():
                    levels[job] = max(levels.get(job, 0), level)
            requirements[code] = items, levels, alternatives
            required = set(check["checks"]).union(*(self.required_checks[parent] for parent in check["checks"]))
            if group := check.get("any_checks"):
                required.update(set.intersection(*({parent} | self.required_checks[parent] for parent in group)))
            self.required_checks[code] = required

        rules = {}
        for code, (items, levels, alternatives) in requirements.items():
            item_names = tuple(names[item] for item in items)
            caps = tuple((JOB_ITEMS[jobs[0]], self.cap_items_required(jobs[0], level))
                         for jobs, level in levels.items() if len(jobs) == 1)
            cap_choices = tuple(tuple((JOB_ITEMS[job], self.cap_items_required(job, level)) for job in jobs)
                                for jobs, level in levels.items() if len(jobs) > 1)
            choices = tuple(tuple(rules[id] for id in group) for group in alternatives)
            rules[code] = lambda state, item_names=item_names, caps=caps, choices=choices, cap_choices=cap_choices: (
                state.has_all(item_names, self.player)
                and all(state.has(item, self.player, count) for item, count in caps)
                and all(any(state.has(item, self.player, count) for item, count in group) for group in cap_choices)
                and all(any(rule(state) for rule in group) for group in choices)
            )
            self.locations[code].access_rule = rules[code]
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

        duty_keys = {name: code for name, (code, _) in NATIVE_REQUIREMENTS.items()
                     if code in by_id}
        track_keys = {JOB_ITEMS[job]: job for job in self.job_caps if job != self.route.job}
        # A local check can award the region if reaching it proves the travel
        # route and combat cap were already available. Completing that check
        # can itself satisfy the story milestone.
        eligible_region_rewards = {}
        region_rules = {self.region_keys[zone]: data for zone, data in self.region_access.items()}
        for code, (items, levels, _) in requirements.items():
            level = max((value for jobs, value in levels.items()
                         if jobs and self.region_jobs.issuperset(jobs)), default=0)
            milestones = self.required_checks[code] | {code}
            for item in items & region_rules.keys():
                entry, _, milestone = region_rules[item]
                level = max(entry, level)
                if milestone is not None:
                    milestones.update(self.required_checks[milestone])
                    milestones.add(milestone)
            level = max(5, (level + 4) // 5 * 5)
            eligible_region_rewards[code] = {
                zone for zone, (entry, parent, milestone) in self.region_access.items()
                if level >= entry and self.region_keys[zone] not in items
                and (parent not in self.region_keys or self.region_keys[parent] in items)
                and (milestone is None or milestone in milestones)
            }

        def allows_item(item, code):
            if (by_id[code].get("beastmaster") and item.advancement
                    and (item.player != self.player or item.name != JOB_ITEMS["BST"])):
                return False
            if (by_id[code].get("blue_mage") and item.advancement
                    and (item.player != self.player or item.name != JOB_ITEMS["BLU"])):
                return False
            if (not self.options.crafting_gathering_progression.value and item.advancement
                    and by_id[code]["kind"] in PRODUCTION_KINDS):
                return False
            if item.player != self.player:
                return True
            if item.name in self.region_keys:
                return item.name in eligible_region_rewards[code]
            if item.name in self.production_permits:
                return item.code not in requirements[code][0]
            if item.name in duty_keys:
                need = duty_keys[item.name]
                return code == need or need in self.required_checks[code]
            if (job := track_keys.get(item.name)) is not None:
                guild = GUILDS[job]
                if job in STANDALONE_JOB_QUESTS:
                    gates = (quest_check_id(STANDALONE_JOB_QUESTS[job]), quest_check_id(self.job_availability[job]))
                    return any(code == gate or gate in self.required_checks[code] for gate in gates)
                return (code == self.armory or self.armory in self.required_checks[code]) and (
                    guild == self.route.capital or
                    self.envoy in self.required_checks[code] and self.region_keys[guild] in requirements[code][0]
                )
            return True

        for code, location in self.locations.items():
            location.item_rule = lambda item, code=code: allows_item(item, code)

    def cap_items_required(self, job, level):
        if job in STANDALONE_JOB_START:
            return max(1, (level - STANDALONE_JOB_START[job] + 4) // 5)
        return (level + 4) // 5 - (job == self.route.job)

    def create_items(self):
        unlocks = [*self.region_keys, *self.duty_unlocks, *sorted(self.production_permits)]
        for job, level in sorted(self.job_caps.items()):
            unlocks.extend([JOB_ITEMS[job]] * self.cap_items_required(job, level))
        if len(unlocks) > len(self.checks):
            raise ValueError("FFXIV progression: more unlocks than available checks")
        spare = len(self.checks) - len(unlocks)
        pool = unlocks + self.random.choices(tuple(TRAPS), k=spare)
        self.multiworld.itempool.extend(self.create_item(name) for name in pool)

    def create_item(self, name):
        classification = ItemClassification.progression
        if name == FILLER:
            classification = ItemClassification.filler
        elif name in TRAPS:
            classification = ItemClassification.trap
        return FFXIVItem(name, classification, ITEMS[name], self.player)

    def get_filler_item_name(self):
        return self.random.choice(tuple(TRAPS))

    def native_unlock_problem(self, name, proven, received):
        if name in self.region_access:
            level, parent, milestone = self.region_access[name]
            if not any(received[JOB_ITEMS[job]] >= self.cap_items_required(job, level)
                       for job in self.region_jobs):
                return f"a combat job cap of {level} for {name}"
            if parent in self.region_keys and not received[parent]:
                return f"travel access to {parent}"
            if milestone is not None and milestone not in proven:
                return self.locations[milestone].name
            return None
        if name in NATIVE_REQUIREMENTS:
            required, description = NATIVE_REQUIREMENTS[name]
            return None if required in proven else description
        track = JOB_TRACK_BY_ITEM.get(name)
        if track is None or track[0] == self.route.job:
            return None
        job, guild = track
        if job in STANDALONE_JOB_QUESTS:
            gates = (quest_check_id(STANDALONE_JOB_QUESTS[job]), quest_check_id(self.job_availability[job]))
            return None if any(gate in proven for gate in gates) else "its native job unlock"
        if self.armory not in proven:
            return self.locations[self.armory].name
        if guild != self.route.capital and (self.envoy not in proven or guild not in received):
            return f"access to {guild}"
        return None

    def native_reward_names(self):
        return NATIVE_REQUIREMENTS.keys() | self.region_keys.keys() | (
            JOB_TRACK_BY_ITEM.keys() - {JOB_ITEMS[self.route.job]}
        )

    def prefill_travel(self):
        state = self.multiworld.state.copy()
        names = self.region_keys.keys() | set(self.duty_unlocks)
        local = [item for item in self.multiworld.itempool if item.player == self.player
                 and item.name not in self.options.non_local_items.value]
        keys = [item for item in local if item.name in names]
        caps = [item for item in local if item.name == JOB_ITEMS[self.route.job]]
        # Leave enrollment checks available for the first job item. Most later
        # checks on that job's track cannot be used to place the first copy.
        enrollment = {self.armory, *(quest_check_id(quest) for job, quest in STANDALONE_JOB_QUESTS.items()
                                     if job in self.job_caps)}
        locations = sorted(location for location in self.multiworld.get_unfilled_locations(self.player)
                           if location.address not in enrollment)
        self.random.shuffle(locations)
        self.random.shuffle(keys)
        location_order = {location: index for index, location in enumerate(locations)}
        available_locations = set(locations)
        eligible = {item.name: {location for location in locations
                                if location.can_fill(state, item, check_access=False)}
                    for item in keys}
        # Reserve the first two city visits in story order. If the envoy's
        # reward opens the second city first, its introductory checks can
        # consume the only available slot for a field needed by the MSQ.
        first_city = "Gridania" if self.route.capital == "Ul'dah" else "Ul'dah"
        second_city = "Gridania" if self.route.capital == "Limsa Lominsa" else "Limsa Lominsa"
        call_of_sea = quest_check_id(66209 if self.route.capital == "Ul'dah" else 66210)
        city_checks = {first_city: self.envoy, second_city: call_of_sea}
        for name, code in city_checks.items():
            if (location := self.locations.get(code)) in eligible.get(name, ()):
                eligible[name] = {location}
        # These attunements provide a slot even when the foreign opening
        # branch and FATE checks are disabled.
        bridge_checks = {
            "Western La Noscea": BASE_ID + 5,
            "Central Shroud": BASE_ID + 31,
            "Eastern Thanalan": BASE_ID + 34,
        }
        travel_checks = city_checks | bridge_checks
        travel_checks.update({item.name: NATIVE_REQUIREMENTS[item.name][0]
                              for item in keys if item.name in NATIVE_REQUIREMENTS})
        reserved_checks = {}
        for item in keys:
            if (location := self.locations.get(travel_checks.get(item.name))) in eligible[item.name]:
                reserved_checks[location] = item
        early_fields = {route.field for route in START_ROUTES.values()}
        placed = set()
        while keys:
            reachable = {location for location in available_locations if location.can_reach(state)}
            slots = {item.name: {location for location in eligible[item.name] & reachable
                                 if reserved_checks.get(location, item) is item}
                     for item in keys}
            available = [item for item in keys if slots[item.name]]
            if available:
                item = min(available, key=lambda item: (len(slots[item.name]), item.name not in early_fields))
                demand = Counter(location for candidates in slots.values() for location in candidates)
                location = min(slots[item.name], key=lambda location: (demand[location], location_order[location]))
                keys.remove(item)
                reserved_checks.pop(self.locations.get(travel_checks.get(item.name)), None)
            elif caps and (location := min((location for location in reachable if location not in reserved_checks
                                            and location.can_fill(state, caps[-1], check_access=False)),
                                           key=location_order.__getitem__, default=None)):
                item = caps.pop()
            else:
                break
            self.multiworld.push_item(location, item, collect=False)
            self.multiworld.itempool.remove(item)
            state.collect(item, True, location)
            available_locations.remove(location)
            placed.add(location)
        return placed

    @classmethod
    def stage_pre_fill(cls, multiworld):
        transit_locations = set().union(*(world.prefill_travel() for world in multiworld.get_game_worlds(cls.game)))
        if multiworld.players < 2:
            return
        # A local rule can prove native prerequisites from the check itself.
        # Archipelago's reverse fill cannot prove that timing for a remote check.
        reserved = {
            world.player: world.native_reward_names() - world.options.non_local_items.value
            for world in multiworld.get_game_worlds(cls.game)
        }
        locations = set(multiworld.get_unfilled_locations())
        multiworld.ffxiv_native_reservations = reserved, locations | transit_locations
        for location in locations:
            rule = location.item_rule
            location.item_rule = lambda item, player=location.player, rule=rule: (
                (item.player == player or item.name not in reserved.get(item.player, ())) and rule(item)
            )

    @classmethod
    def stage_finalize_multiworld(cls, multiworld):
        reservations = getattr(multiworld, "ffxiv_native_reservations", None)
        if reservations is None:
            return
        reserved, locations = reservations
        reserved.clear()
        del multiworld.ffxiv_native_reservations

        worlds = {world.player: world for world in multiworld.get_game_worlds(cls.game)}
        reached = {player: set() for player in worlds}
        received = {player: Counter(item.name for item in multiworld.precollected_items[player]) for player in worlds}
        native_rewards = {player: world.native_reward_names() for player, world in worlds.items()}
        movable = {location for location in locations
                   if not location.locked and location.progress_type == LocationProgressType.DEFAULT}
        remaining = set(multiworld.get_filled_locations())
        state = CollectionState(multiworld)
        moved = 0

        while remaining:
            sphere = {location for location in remaining if location.can_reach(state)}
            if not sphere:
                break
            remaining.difference_update(sphere)

            # Swapping within a sphere preserves the items it gives. Only trade
            # rewards whose owner can already use them before any check in it.
            eligible = []
            native = []
            for location in sorted(sphere & movable):
                item = location.item
                owner = worlds.get(item.player)
                if owner and owner.native_unlock_problem(item.name, reached[item.player], received[item.player]):
                    continue
                eligible.append(location)
                if owner and item.name in native_rewards[item.player]:
                    native.append(location)

            multiworld.random.shuffle(eligible)
            multiworld.random.shuffle(native)
            available = set(eligible)
            for source in native:
                if source not in available or source.item.player != source.player:
                    continue
                target = next((candidate for candidate in eligible
                               if candidate in available and candidate.player != source.player
                               and candidate.item_rule(source.item) and source.item_rule(candidate.item)), None)
                if target is not None:
                    swap_location_item(source, target)
                    available.difference_update((source, target))
                    moved += 1

            for location in sphere:
                if location.player in worlds:
                    reached[location.player].add(location.address)

            # A check that proves native access can grant its own unlock.
            # To send that item from another world, use a later check that can
            # be reached independently of the rewards being moved.
            travel_keys = []
            for location in sorted(sphere & movable):
                item = location.item
                owner = worlds.get(item.player)
                if (owner and item.player == location.player
                        and (item.name in owner.region_keys or item.name in NATIVE_REQUIREMENTS)
                        and item.name not in owner.options.local_items.value
                        and not owner.native_unlock_problem(item.name, reached[item.player], received[item.player])):
                    travel_keys.append(location)
            if travel_keys:
                lookahead = state.copy()
                for location in sphere.difference(travel_keys):
                    lookahead.collect(location.item, True, location)
                targets = sorted(location for location in remaining & movable
                                 if not (location.item.advancement or location.item.useful)
                                 and location.can_reach(lookahead))
                multiworld.random.shuffle(targets)
                for source in travel_keys:
                    for index, target in enumerate(targets):
                        if (target.player != source.player and target.item_rule(source.item)
                                and source.item_rule(target.item)):
                            swap_location_item(source, targets.pop(index))
                            moved += 1
                            break

            for location in sphere:
                state.collect(location.item, True, location)
                if location.item.player in worlds:
                    received[location.item.player][location.item.name] += 1
        if moved:
            logging.info("FFXIV placed native-gated rewards across worlds in %d safe swaps.", moved)

    def fill_hook(self, progitempool, usefulitempool, filleritempool, fill_locations):
        local_locations = [location for location in fill_locations if location.player == self.player]
        local_items = [item for item in progitempool if item.player == self.player]
        distinct_items = {item.name: item for item in local_items}
        allowed_counts = {name: sum(location.item_rule(item) for location in local_locations)
                          for name, item in distinct_items.items()}
        travel_items = {name: item for name, item in distinct_items.items()
                        if name in self.region_keys or name in self.duty_unlocks}
        state = self.multiworld.state.copy()
        for item in local_items:
            if item.name not in travel_items:
                state.collect(item, True)
        ranks = {}
        while travel_items:
            reachable = [location for location in local_locations if location.can_reach(state)]
            available = [name for name, item in travel_items.items()
                         if any(location.item_rule(item) for location in reachable)]
            if not available:
                break
            rank = len(ranks) + 1
            for name in available:
                ranks[name] = rank
                state.collect(travel_items.pop(name), True)
        # Reverse fill places later travel rewards first, keeping the earlier
        # keys in its assumed inventory until their dependent keys are placed.
        local_items.sort(key=lambda item: (ranks.get(item.name, 0), -allowed_counts[item.name]))
        ordered = iter(local_items)
        progitempool[:] = [next(ordered) if item.player == self.player else item for item in progitempool]

    def fill_slot_data(self):
        active_items = {*self.region_keys, *self.duty_unlocks, *self.production_permits, *TRAPS,
                        *(JOB_ITEMS[job] for job in self.job_caps)}
        return {
            "schema": 1,
            "goal": self.goal,
            "synced_duties": bool(self.options.synced_duties.value),
            "checks": self.checks,
            "items": {code: name for name, code in ITEMS.items() if name in active_items},
            "trap_messages": {ITEMS[name]: message for name, message in TRAPS.items()},
            "regions": self.region_keys,
            "job_cap_items": self.job_items,
            "job_cap_rules": {
                job: {"item": item, "starting_cap": 5 if job == self.route.job else 0,
                      "first_unlock_cap": STANDALONE_JOB_START.get(job, 0) + 5, "levels_per_item": 5,
                      **({"maximum_cap": self.job_caps[job]} if job in ("BLU", "BST") else {})}
                for job, item in self.job_items.items()
            },
            "job_aliases": {job: track for job, track in JOB_ALIASES.items()
                            if track in self.job_items and job in self.enabled_jobs},
            "allowed_jobs": sorted(job for job in self.enabled_jobs if JOB_ALIASES[job] in self.job_items),
            "starting_class": self.route.job,
            "starting_regions": sorted(self.route.open_regions),
            "cap_item": self.job_items[self.route.job],
            "craft_job_item": self.job_items.get("CUL", 0),
        }

    @classmethod
    def stage_pre_output(cls, multiworld):
        players = set(multiworld.get_game_players(cls.game))
        restricted = {
            player: {check["id"] for check in multiworld.worlds[player].checks
                     if check["kind"] in PRODUCTION_KINDS}
            for player in players if not multiworld.worlds[player].options.crafting_gathering_progression.value
        }
        blue_checks = {player: {check["id"] for check in multiworld.worlds[player].checks
                                if check.get("blue_mage")} for player in players}
        beast_checks = {player: {check["id"] for check in multiworld.worlds[player].checks
                                 if check.get("beastmaster")} for player in players}
        reached = {player: set() for player in players}
        received = {player: Counter(item.name for item in multiworld.precollected_items[player]) for player in players}
        unreachable = False
        for sphere in multiworld.get_spheres():
            if not sphere:
                unreachable = True
                continue
            for location in sorted(sphere):
                item = location.item
                if (item.advancement and location.address in beast_checks.get(location.player, ())
                        and (item.player != location.player or item.name != JOB_ITEMS["BST"])):
                    raise ValueError(f"FFXIV progression: {item} cannot be placed at Beastmaster check {location}")
                if (item.advancement and location.address in blue_checks.get(location.player, ())
                        and (item.player != location.player or item.name != JOB_ITEMS["BLU"])):
                    raise ValueError(f"FFXIV progression: {item} cannot be placed at Blue Mage check {location}")
                if item.advancement and location.address in restricted.get(location.player, ()):
                    raise ValueError(f"FFXIV progression: {item} cannot be placed at production check {location}")
                if unreachable and (location.player in players or item.player in players):
                    raise ValueError(f"FFXIV progression: unreachable placement at {location} ({item})")
                if item.player not in players:
                    continue
                proven = reached[item.player]
                if location.player == item.player and location.address is not None:
                    # A required local check was physically completed before this reward,
                    # even when both were reachable in the same Archipelago sphere.
                    proven = proven | {location.address} | multiworld.worlds[item.player].required_checks[location.address]
                world = multiworld.worlds[item.player]
                if reason := world.native_unlock_problem(item.name, proven, received[item.player]):
                    raise ValueError(f"FFXIV progression: {item} at {location} arrives before {reason}")
            for location in sphere:
                if location.player in players:
                    reached[location.player].add(location.address)
                if location.item.player in players:
                    received[location.item.player][location.item.name] += 1
        for player in players:
            for item in multiworld.precollected_items[player]:
                if item.name in multiworld.worlds[player].native_reward_names():
                    raise ValueError(f"FFXIV progression: {item} cannot be used from starting inventory")
