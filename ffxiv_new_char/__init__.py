from dataclasses import dataclass
from graphlib import TopologicalSorter

from BaseClasses import Item, ItemClassification, Location, Region
from Options import Choice, DefaultOnToggle, NamedRange, OptionError, OptionSet, PerGameCommonOptions, Range, Toggle
from worlds.AutoWorld import World

from .catalog import (
    ALL_DUTIES, BASE_DUTIES, BASE_ID, CUL, DUNGEONS, FILLER, ITEMS, NATIVE_REQUIREMENTS,
    GOAL, JOB_ITEMS, TRAPS, ULTIMA_GOAL, VISHAP_GOAL, catalog,
)

from .overworld import MAX_FATES, fate_checks
from .optional_duties import LEVELING_DUNGEONS, OPTIONAL_DUTIES, OPTIONAL_DUTY_NAMES, OPTIONAL_PRESETS
from .production import GATHER_PERMITS, PRODUCTION_KINDS, RECIPE_BANDS, production_checks
from .quest_catalog import GUILDS, JOB_ALIASES, START_ROUTES, add_quests, quest_check_id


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


class FatesPerZone(Range):
    """The same number of FATE checks in every ARR field zone in the seed."""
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
    """Stop at Ultima Weapon or Vishap. Prototype mode keeps the short test routes."""
    display_name = "ARR Goal"
    option_prototype = 0
    option_ultima_weapon = 1
    option_pre_heavensward = 2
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


class Fishing(DefaultOnToggle):
    """Include Fisher, its ARR quests, and fishing item checks."""
    display_name = "Include Fishing"


class ProductionCheckCount(NamedRange):
    """Total randomly selected checks. Use all to include every target at the selected goal cutoff."""
    range_start = 0
    range_end = 10_000
    special_range_names = {"all": -1}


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
    """Add shared permits for selected recipes in the 1–10, 11–20, 21–30, 31–40, and 41–50 bands."""
    display_name = "Recipe Level Unlocks"


class GatheringTargetUnlocks(Toggle):
    """Add one permit for each selected mining or botany material, shared by its checks across zones."""
    display_name = "Gathering Target Unlocks"


class TrapPercentage(Range):
    """Percent of slots left after unlock items that contain cosmetic traps."""
    display_name = "Trap Percentage"
    range_start = 0
    range_end = 100
    default = 10


class OptionalDutyPreset(Choice):
    """Include none, dungeons, trials, raids, or all optional ARR duties available at the goal cutoff."""
    display_name = "Optional Duty Preset"
    option_none = 0
    option_dungeons = 1
    option_trials = 2
    option_raids = 3
    option_all = 4
    default = 0


class OptionalDutyNames(OptionSet):
    """Exact Duty Finder titles. Include adds to the preset and exclude takes precedence."""
    valid_keys = frozenset(OPTIONAL_DUTY_NAMES)


class IncludeOptionalDuties(OptionalDutyNames):
    display_name = "Include Optional Duties"


class ExcludeOptionalDuties(OptionalDutyNames):
    display_name = "Exclude Optional Duties"


@dataclass
class FFXIVOptions(PerGameCommonOptions):
    starting_class: StartingClass
    fates_per_zone: FatesPerZone
    synced_duties: SyncedDuties
    extra_dungeons: ExtraDungeons
    goal: ArrGoal
    grand_company: GrandCompany
    fishing: Fishing
    crafting_gathering_progression: CraftingGatheringProgression
    crafting_checks: CraftingChecks
    gathering_checks: GatheringChecks
    fishing_checks: FishingChecks
    recipe_level_unlocks: RecipeLevelUnlocks
    gathering_target_unlocks: GatheringTargetUnlocks
    trap_percentage: TrapPercentage
    optional_duty_preset: OptionalDutyPreset
    include_optional_duties: IncludeOptionalDuties
    exclude_optional_duties: ExcludeOptionalDuties


class FFXIVItem(Item):
    game = "FFXIV New Character"


class FFXIVLocation(Location):
    game = FFXIVItem.game


class FFXIVWorld(World):
    """ARR story duties and their starting routes."""
    game = FFXIVItem.game
    options_dataclass = FFXIVOptions
    options: FFXIVOptions
    item_name_to_id = ITEMS
    location_name_to_id = {
        entry["name"]: entry["id"]
        for route in START_ROUTES.values()
        for company in range(3)
        for entry in add_quests(catalog(MAX_FATES, ALL_DUTIES, vishap=True, route=route, company=company,
                                       optional_duties=OPTIONAL_DUTIES),
                                True, company, True, route)
    } | {
        entry["name"]: entry["id"]
        for post_arr in (False, True)
        for entry in production_checks(BASE_ID, 0, 0, "", fishing=True, post_arr=post_arr)
    }

    def create_regions(self):
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        prototype = self.options.goal == ArrGoal.option_prototype
        self.route = START_ROUTES[self.options.starting_class.current_key]
        self.armory = quest_check_id(self.route.armory)
        self.envoy = quest_check_id(self.route.envoy)
        vishap = self.options.goal == ArrGoal.option_pre_heavensward
        optional = set(OPTIONAL_PRESETS[self.options.optional_duty_preset.current_key])
        optional.update(OPTIONAL_DUTY_NAMES[name] for name in self.options.include_optional_duties.value)
        optional.difference_update(OPTIONAL_DUTY_NAMES[name] for name in self.options.exclude_optional_duties.value)
        if prototype:
            optional.clear()
        elif not vishap:
            optional.intersection_update(LEVELING_DUNGEONS)
        self.dungeons = (
            sorted(self.random.sample(DUNGEONS, self.options.extra_dungeons.value))
            if prototype else ALL_DUTIES if vishap else BASE_DUTIES
        )
        fate_count = self.options.fates_per_zone.value
        self.checks = catalog(fate_count, self.dungeons, vishap=vishap, route=self.route, prototype=prototype,
                              company=self.options.grand_company.value, optional_duties=optional)
        enabled_ids = {check["id"] for check in self.checks}
        self.duty_unlocks = [name for name, (code, _) in NATIVE_REQUIREMENTS.items() if code in enabled_ids]
        if prototype:
            self.goal = self.checks[-1]["id"] if self.dungeons else GOAL
        else:
            self.goal = VISHAP_GOAL if vishap else ULTIMA_GOAL
        add_quests(self.checks, vishap, self.options.grand_company.value, bool(self.options.fishing.value),
                   self.route, opening_only=prototype)
        if prototype:
            self.checks.extend(fate_checks(BASE_ID, fate_count, self.route.job,
                                           {check["zone"] for check in self.checks}))
        salt = next(check for check in self.checks if check["id"] == BASE_ID + 7)
        if self.route.capital != GUILDS["CUL"]:
            salt["checks"].append(self.envoy)
        self.production_permits = set()
        if not prototype:
            self.checks.remove(salt)
            self.add_production_checks(salt, vishap)
        self.job_caps = {
            job: max(check["level"] for check in self.checks if check["job"] == job)
            for job in {check["job"] for check in self.checks}
        }
        self.job_items = {job: ITEMS[JOB_ITEMS[job]] for job in self.job_caps}
        entrances = {check["duty_id"]: check["zone"] for check in self.checks
                     if check["kind"] == "duty_access"}
        sources = {check["zone"]: check["source_region"] for check in self.checks if check.get("source_region")}
        zones = {check["zone"] for check in self.checks if check["kind"] != "boss"} | set(sources.values())
        self.region_keys = {zone: ITEMS[zone] for zone in sorted(zones - self.route.open_regions)}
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
            if (source_key := self.region_keys.get(sources.get(entrance))) is not None and source_key not in check["items"]:
                check["items"].append(source_key)
            if (key := self.region_keys.get(entrance)) is not None and key not in check["items"]:
                check["items"].append(key)
            region = self.regions[zone]
            location = FFXIVLocation(self.player, check["name"], check["id"], region)
            self.locations[check["id"]] = location
            region.locations.append(location)
        victory = FFXIVLocation(self.player, "Victory", None, menu)
        victory.place_locked_item(FFXIVItem("Victory", ItemClassification.progression, None, self.player))
        victory.access_rule = self.locations[self.goal].can_reach
        menu.locations.append(victory)

    def add_production_checks(self, salt, post_arr):
        counts = {
            "craft": self.options.crafting_checks.value,
            "gather": self.options.gathering_checks.value,
            "fish": self.options.fishing_checks.value,
        }
        candidates = [salt, *production_checks(BASE_ID, self.armory, self.envoy, self.route.capital,
                                              bool(self.options.fishing.value), post_arr=post_arr)]
        for kind, count in counts.items():
            available = [check for check in candidates if check["kind"] == kind]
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
            levels = {check["job"]: check["level"]}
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
            caps = tuple((JOB_ITEMS[job], (level + 4) // 5 - (job == self.route.job)) for job, level in levels.items())
            choices = tuple(tuple(rules[id] for id in group) for group in alternatives)
            rules[code] = lambda state, item_names=item_names, caps=caps, choices=choices: (
                state.has_all(item_names, self.player)
                and all(state.has(item, self.player, count) for item, count in caps)
                and all(any(rule(state) for rule in group) for group in choices)
            )
            self.locations[code].access_rule = rules[code]
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

        duty_keys = {name: code for name, (code, _) in NATIVE_REQUIREMENTS.items()
                     if code in by_id}
        track_keys = {JOB_ITEMS[job]: job for job in self.job_caps if job != self.route.job}

        def allows_item(item, code):
            if (not self.options.crafting_gathering_progression.value and item.advancement
                    and by_id[code]["kind"] in PRODUCTION_KINDS):
                return False
            if item.player != self.player:
                return True
            if item.name in self.production_permits:
                return item.code not in requirements[code][0]
            if item.name in duty_keys:
                need = duty_keys[item.name]
                return code == need or need in self.required_checks[code]
            if (job := track_keys.get(item.name)) is not None:
                guild = GUILDS[job]
                return (code == self.armory or self.armory in self.required_checks[code]) and (
                    guild == self.route.capital or
                    self.envoy in self.required_checks[code] and self.region_keys[guild] in requirements[code][0]
                )
            return True

        for code, location in self.locations.items():
            location.item_rule = lambda item, code=code: allows_item(item, code)

    def create_items(self):
        unlocks = [*self.region_keys, *self.duty_unlocks, *sorted(self.production_permits)]
        for job, level in sorted(self.job_caps.items()):
            unlocks.extend([JOB_ITEMS[job]] * ((level + 4) // 5 - (job == self.route.job)))
        if len(unlocks) > len(self.checks):
            raise ValueError("FFXIV progression: more unlocks than available checks")
        spare = len(self.checks) - len(unlocks)
        trap_count = spare * self.options.trap_percentage.value // 100
        pool = unlocks + self.random.choices(tuple(TRAPS), k=trap_count) + [FILLER] * (spare - trap_count)
        self.multiworld.itempool.extend(self.create_item(name) for name in pool)

    def create_item(self, name):
        classification = ItemClassification.progression
        if name == FILLER:
            classification = ItemClassification.filler
        elif name in TRAPS:
            classification = ItemClassification.trap
        return FFXIVItem(name, classification, ITEMS[name], self.player)

    def get_filler_item_name(self):
        return FILLER

    def fill_slot_data(self):
        active_items = {FILLER, *self.region_keys, *self.duty_unlocks, *self.production_permits, *TRAPS,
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
                      "first_unlock_cap": 5, "levels_per_item": 5}
                for job, item in self.job_items.items()
            },
            "job_aliases": {job: track for job, track in JOB_ALIASES.items() if track in self.job_items},
            "starting_class": self.route.job,
            "starting_regions": sorted(self.route.open_regions),
            "cap_item": self.job_items[self.route.job],
            "craft_job_item": ITEMS[CUL],
        }

    @classmethod
    def stage_pre_output(cls, multiworld):
        players = {player for player, world in multiworld.worlds.items() if isinstance(world, cls)}
        restricted = {
            player: {check["id"] for check in multiworld.worlds[player].checks
                     if check["kind"] in PRODUCTION_KINDS}
            for player in players if not multiworld.worlds[player].options.crafting_gathering_progression.value
        }
        reached = {player: set() for player in players}
        received = {player: {item.name for item in multiworld.precollected_items[player]} for player in players}
        track_keys = {JOB_ITEMS[job]: guild for job, guild in GUILDS.items()}
        unreachable = False
        for sphere in multiworld.get_spheres():
            if not sphere:
                unreachable = True
                continue
            for location in sorted(sphere):
                item = location.item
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
                if item.name in NATIVE_REQUIREMENTS:
                    required, description = NATIVE_REQUIREMENTS[item.name]
                    if required not in proven:
                        raise ValueError(f"FFXIV progression: {item} at {location} arrives before {description}")
                world = multiworld.worlds[item.player]
                guild = track_keys.get(item.name)
                if guild is not None and item.name != JOB_ITEMS[world.route.job]:
                    if world.armory not in proven:
                        milestone = world.locations[world.armory].name
                        raise ValueError(f"FFXIV progression: {item} at {location} arrives before {milestone}")
                    if guild != world.route.capital and (world.envoy not in proven or guild not in received[item.player]):
                        raise ValueError(f"FFXIV progression: {item} at {location} arrives before access to {guild}")
            for location in sphere:
                if location.player in players:
                    reached[location.player].add(location.address)
                if location.item.player in players:
                    received[location.item.player].add(location.item.name)
        for player in players:
            for item in multiworld.precollected_items[player]:
                if item.name in NATIVE_REQUIREMENTS or (
                    item.name in track_keys and item.name != JOB_ITEMS[multiworld.worlds[player].route.job]
                ):
                    raise ValueError(f"FFXIV progression: {item} cannot be used from starting inventory")
