"""Personal ARR production targets from Recipe, GatheringPoint and FishingSpot."""

import json
from collections import Counter
from importlib.resources import files

from .dawntrail import DT_ENTRY, DT_FIELD_ZONES
from .endwalker import EW_ENTRY, EW_FIELD_ZONES
from .heavensward import HW_FIELD_ZONES, ISHGARD_ENTRY
from .quest_catalog import GUILDS, quest_check_id
from .shadowbringers import SHB_ENTRY, SHB_FIELD_ZONES
from .stormblood import SB_FIELD_ZONES, STORMBLOOD_ENTRY

PRODUCTION_KINDS = frozenset(("craft", "gather", "fish"))
_DATA = json.loads(files(__package__).joinpath("arr_production.json").read_text(encoding="utf-8"))
_HW = json.loads(files(__package__).joinpath("hw_production.json").read_text(encoding="utf-8"))
_SB = json.loads(files(__package__).joinpath("sb_production.json").read_text(encoding="utf-8"))
_SHB = json.loads(files(__package__).joinpath("shb_production.json").read_text(encoding="utf-8"))
_EW = json.loads(files(__package__).joinpath("ew_production.json").read_text(encoding="utf-8"))
_DT = json.loads(files(__package__).joinpath("dt_production.json").read_text(encoding="utf-8"))
RECIPE_BANDS = tuple(f"Recipe Permit (Levels {start}–{start + 9})" for start in range(1, 101, 10))
_MATERIAL_NAMES = {item: name for _, item, _, _, name, *_
                   in _DATA["gathering"] + _HW["gathering"] + _SB["gathering"]}
_REPEATED_NAMES = Counter(_MATERIAL_NAMES.values())
GATHER_PERMITS = {
    item: f"Gathering Permit ({name})" if _REPEATED_NAMES[name] == 1
    else f"Gathering Permit ({name} #{item})"
    for item, name in _MATERIAL_NAMES.items()
}
for _, item, _, _, name, *_ in _SHB["gathering"] + _EW["gathering"] + _DT["gathering"]:
    if item not in GATHER_PERMITS:
        GATHER_PERMITS[item] = f"Gathering Permit ({name} #{item})"


def production_permit_items(base_id):
    return {
        **{name: base_id + 0x9000 + band for band, name in enumerate(RECIPE_BANDS)},
        **{name: base_id + 0x20000 + item for item, name in GATHER_PERMITS.items()},
    }

# Keep existing entries in order: each index defines a stable protocol ID.
CRAFT_TARGETS = (
    ("CRP", 5361, "Maple Lumber", 1),
    ("CRP", 5364, "Ash Lumber", 10),
    ("CRP", 5367, "Elm Lumber", 16),
    ("BSM", 5056, "Bronze Ingot", 1),
    ("BSM", 5091, "Bronze Rivets", 3),
    ("BSM", 5057, "Iron Ingot", 16),
    ("ARM", 5056, "Bronze Ingot", 1),
    ("ARM", 5071, "Bronze Plate", 3),
    ("ARM", 5072, "Iron Plate", 14),
    ("GSM", 5062, "Copper Ingot", 1),
    ("GSM", 5063, "Brass Ingot", 14),
    ("GSM", 5064, "Silver Ingot", 23),
    ("LTW", 5275, "Leather", 1),
    ("LTW", 5276, "Hard Leather", 8),
    ("LTW", 5277, "Aldgoat Leather", 17),
    ("WVR", 5333, "Hempen Yarn", 1),
    ("WVR", 5324, "Undyed Hempen Cloth", 2),
    ("WVR", 5334, "Cotton Yarn", 12),
    ("ALC", 5487, "Distilled Water", 1),
    ("ALC", 5470, "Growth Formula Alpha", 3),
    ("ALC", 5510, "Rubber", 7),
    ("CUL", 4849, "Maple Syrup", 1),
    ("CUL", 4825, "Rye Flour", 4),
)
GATHER_TARGETS = (
    ("MIN", 5106, "Copper Ore", "Central Thanalan", 5),
    ("MIN", 5107, "Tin Ore", "Western Thanalan", 10),
    ("MIN", 5432, "Bone Chip", "Central Thanalan", 5),
    ("MIN", 5111, "Iron Ore", "Western Thanalan", 15),
    ("MIN", 5524, "Alumen", "Eastern Thanalan", 20),
    ("MIN", 5113, "Silver Ore", "South Shroud", 25),
    ("MIN", 5528, "Bomb Ash", "Southern Thanalan", 30),
    ("MIN", 5114, "Mythril Ore", "Southern Thanalan", 35),
    ("BTN", 5380, "Maple Log", "Central Shroud", 5),
    ("BTN", 5383, "Ash Log", "North Shroud", 10),
    ("BTN", 5385, "Elm Log", "Central Shroud", 15),
    ("BTN", 5343, "Cotton Boll", "Central Shroud", 15),
    ("BTN", 5341, "Moko Grass", "Western Thanalan", 15),
    ("BTN", 5386, "Yew Log", "East Shroud", 20),
    ("BTN", 5390, "Oak Log", "South Shroud", 35),
    ("BTN", 5346, "Flax", "South Shroud", 35),
)
FISH_TARGETS = (
    (4870, "Lominsan Anchovy", "Limsa Lominsa", 1),
    (4869, "Merlthor Goby", "Middle La Noscea", 5),
    (4874, "Harbor Herring", "Western La Noscea", 10),
    (4925, "Crayfish", "Lower La Noscea", 5),
    (4936, "Maiden Carp", "Central Shroud", 5),
    (4948, "Copperfish", "Western Thanalan", 10),
)


def production_checks(base_id, armory, envoy, starting_capital, fishing, post_arr,
                      heavensward=False, post_hw=False, stormblood=False, post_sb=False,
                      shadowbringers=False, post_shb=False, endwalker=False, post_ew=False,
                      dawntrail=False, post_dt=False):
    def row(offset, kind, action, job, item, name, zone, level, master_book=False, hw=False, sb=False,
            spearfishing=False, expansion_checkpoint=None):
        guild = GUILDS[job]
        checks = [armory] if guild == starting_capital else [armory, envoy]
        if master_book:
            checks.append(quest_check_id(70058))
        if hw:
            checkpoint = HW_FIELD_ZONES[zone][1] if zone in HW_FIELD_ZONES else ISHGARD_ENTRY
            checks.append(quest_check_id(checkpoint))
        if sb:
            checkpoint = SB_FIELD_ZONES[zone][1] if zone in SB_FIELD_ZONES else STORMBLOOD_ENTRY
            checks.append(quest_check_id(checkpoint))
        if expansion_checkpoint is not None:
            fields, entry = expansion_checkpoint
            checks.append(quest_check_id(fields[zone][1] if zone in fields else entry))
        if spearfishing:
            checks.append(quest_check_id(68458))
        qualifier = job if kind == "craft" else zone
        return dict(id=base_id + offset, name=f"{action} {name} ({qualifier})", kind=kind,
                    zone=zone, level=level, job=job, item_id=item, items=[], checks=checks,
                    guild_region=guild, **({"spearfishing": True} if spearfishing else {}))

    legacy_craft = {(job, item): 0x6800 + index for index, (job, item, _, _) in enumerate(CRAFT_TARGETS)}
    legacy_gather = {(job, item, zone): 0x6900 + index
                     for index, (job, item, _, zone, _) in enumerate(GATHER_TARGETS)}
    legacy_fish = {(item, zone): 0x6A00 + index for index, (item, _, zone, _) in enumerate(FISH_TARGETS)}

    recipes = _DATA["recipes"]
    craft_names = Counter((job, name) for _, job, _, name, *_ in recipes)
    for recipe, job, item, name, level, patch, master_book in recipes:
        if (patch and not post_arr) or (job, item) == ("CUL", 4847):  # Existing Table Salt check.
            continue
        offset = legacy_craft.get((job, item), 0x10000 + recipe)
        if craft_names[job, name] > 1 and (job, item) not in legacy_craft:
            name = f"{name} [recipe {recipe}]"
        yield row(offset, "craft", "Craft", job, item, name, GUILDS[job], level, master_book)

    if heavensward:
        hw_names = Counter((job, name) for _, job, _, name, *_ in _HW["recipes"])
        for recipe, job, item, name, level, patch, _ in _HW["recipes"]:
            if patch and not post_hw:
                continue
            if craft_names[job, name] or hw_names[job, name] > 1:
                name = f"{name} [recipe {recipe}]"
            yield row(0x10000 + recipe, "craft", "Craft", job, item, name, GUILDS[job], level, hw=True)

    if stormblood:
        sb_names = Counter((job, name) for _, job, _, name, *_ in _SB["recipes"])
        for recipe, job, item, name, level, patch, _ in _SB["recipes"]:
            if patch and not post_sb:
                continue
            if craft_names[job, name] or hw_names[job, name] or sb_names[job, name] > 1:
                name = f"{name} [recipe {recipe}]"
            yield row(0x10000 + recipe, "craft", "Craft", job, item, name, GUILDS[job], level, sb=True)

    later_expansions = []
    if shadowbringers:
        later_expansions.append((_SHB, post_shb, (SHB_FIELD_ZONES, SHB_ENTRY)))
    if endwalker:
        later_expansions.append((_EW, post_ew, (EW_FIELD_ZONES, EW_ENTRY)))
    if dawntrail:
        later_expansions.append((_DT, post_dt, (DT_FIELD_ZONES, DT_ENTRY)))
    if later_expansions:
        earlier_recipes = craft_names + hw_names + sb_names
    for data, post_patch, checkpoint in later_expansions:
        recipe_names = Counter((job, name) for _, job, _, name, *_ in data["recipes"])
        for recipe, job, item, name, level, patch, _ in data["recipes"]:
            if patch and not post_patch:
                continue
            if earlier_recipes[job, name] or recipe_names[job, name] > 1:
                name = f"{name} [recipe {recipe}]"
            yield row(0x10000 + recipe, "craft", "Craft", job, item, name, GUILDS[job], level,
                      expansion_checkpoint=checkpoint)
        earlier_recipes.update(recipe_names)

    material_names = Counter((name, zone) for _, _, _, zone, name, *_ in _DATA["gathering"])
    for job, item, territory, zone, name, base_level, patch_level in _DATA["gathering"]:
        level = patch_level if post_arr else base_level
        if level == 0:
            continue
        key = job, item, zone
        # These IDs encode job, item and territory so data ordering cannot affect them.
        offset = legacy_gather.get(key, 0x100000 + (item << 11) + (512 if job == "BTN" else 0) + territory)
        if material_names[name, zone] > 1 and key not in legacy_gather:
            name = f"{name} [{job} {item}]"
        yield row(offset, "gather", "Gather", job, item, name, zone, level)

    if heavensward:
        arr_materials = {(job, item, zone) for job, item, _, zone, *_ in _DATA["gathering"]}
        hw_names = Counter((name, zone) for _, _, _, zone, name, *_ in _HW["gathering"])
        for job, item, territory, zone, name, base_level, patch_level in _HW["gathering"]:
            level = patch_level if post_hw else base_level
            if not level or (job, item, zone) in arr_materials:
                continue
            offset = 0x100000 + (item << 11) + (512 if job == "BTN" else 0) + territory
            if material_names[name, zone] or hw_names[name, zone] > 1:
                name = f"{name} [{job} {item}]"
            yield row(offset, "gather", "Gather", job, item, name, zone, level, hw=True)

    if stormblood:
        old_materials = arr_materials | {(job, item, zone) for job, item, _, zone, *_ in _HW["gathering"]}
        sb_names = Counter((name, zone) for _, _, _, zone, name, *_ in _SB["gathering"])
        for job, item, territory, zone, name, base_level, patch_level in _SB["gathering"]:
            level = patch_level if post_sb else base_level
            if not level or (job, item, zone) in old_materials:
                continue
            offset = 0x10000000 + (item << 13) + (2048 if job == "BTN" else 0) + territory
            if material_names[name, zone] or hw_names[name, zone] or sb_names[name, zone] > 1:
                name = f"{name} [{job} {item}]"
            yield row(offset, "gather", "Gather", job, item, name, zone, level, sb=True)

    if later_expansions:
        seen = old_materials | {(job, item, zone) for job, item, _, zone, *_ in _SB["gathering"]}
        earlier_materials = material_names + hw_names + sb_names
    for data, post_patch, checkpoint in later_expansions:
        names = Counter((name, zone) for _, _, _, zone, name, *_ in data["gathering"])
        for job, item, territory, zone, name, base_level, patch_level in data["gathering"]:
            level = patch_level if post_patch else base_level
            if not level or (job, item, zone) in seen:
                continue
            offset = 0x10000000 + (item << 13) + (2048 if job == "BTN" else 0) + territory
            if earlier_materials[name, zone] or names[name, zone] > 1:
                name = f"{name} [{job} {item}]"
            yield row(offset, "gather", "Gather", job, item, name, zone, level, expansion_checkpoint=checkpoint)
        seen.update((job, item, zone) for job, item, _, zone, *_ in data["gathering"])
        earlier_materials.update(names)

    if not fishing:
        return
    catches = {}
    for item, territory, zone, name, base_level, patch_level in _DATA["fishing"]:
        key = item, zone
        old_territory, old_base, old_patch, _ = catches.get(key, (territory, 0, patch_level, name))
        shared_base = min(old_base, base_level) if old_base and base_level else old_base or base_level
        catches[key] = min(old_territory, territory), shared_base, min(old_patch, patch_level), name
    fish_names = Counter((name, zone) for (_, zone), (_, _, _, name) in catches.items())
    for (item, zone), (territory, base_level, patch_level, name) in catches.items():
        level = patch_level if post_arr else base_level
        if level == 0:
            continue
        offset = legacy_fish.get((item, zone), 0x100000 + (item << 11) + 1024 + territory)
        if fish_names[name, zone] > 1 and (item, zone) not in legacy_fish:
            name = f"{name} [{item}]"
        yield row(offset, "fish", "Catch", "FSH", item, name, zone, level)

    if heavensward:
        hw_catches = {}
        for item, territory, zone, name, base_level, patch_level in _HW["fishing"]:
            level = patch_level if post_hw else base_level
            key = item, zone
            if level and key not in catches:
                old_territory, old_level, _ = hw_catches.get(key, (territory, level, name))
                hw_catches[key] = (min(old_territory, territory), min(old_level, level), name)
        hw_names = Counter((name, zone) for (_, zone), (_, _, name) in hw_catches.items())
        for (item, zone), (territory, level, name) in hw_catches.items():
            offset = 0x100000 + (item << 11) + 1024 + territory
            if fish_names[name, zone] or hw_names[name, zone] > 1:
                name = f"{name} [{item}]"
            yield row(offset, "fish", "Catch", "FSH", item, name, zone, level, hw=True)

    if stormblood:
        earlier_catches = {False: set(catches) | set(hw_catches), True: set()}
        earlier_names = {False: fish_names + hw_names, True: Counter()}
        for spear, method, kind_offset in ((False, "fishing", 4096), (True, "spearfishing", 6144)):
            sb_catches = {}
            for item, territory, zone, name, base_level, patch_level in _SB[method]:
                level = patch_level if post_sb else base_level
                key = item, zone
                if level and (spear or key not in catches and key not in hw_catches):
                    old_territory, old_level, _ = sb_catches.get(key, (territory, level, name))
                    sb_catches[key] = (min(old_territory, territory), min(old_level, level), name)
            sb_names = Counter((name, zone) for (_, zone), (_, _, name) in sb_catches.items())
            for (item, zone), (territory, level, name) in sb_catches.items():
                offset = 0x10000000 + (item << 13) + kind_offset + territory
                if fish_names[name, zone] or hw_names[name, zone] or sb_names[name, zone] > 1:
                    name = f"{name} [{item}]"
                yield row(offset, "fish", "Spear" if spear else "Catch", "FSH", item, name, zone, level,
                          sb=True, spearfishing=spear)
            earlier_catches[spear].update(sb_catches)
            earlier_names[spear].update(sb_names)

    for data, post_patch, checkpoint in later_expansions:
        for spear, method, kind_offset in ((False, "fishing", 4096), (True, "spearfishing", 6144)):
            targets = {}
            for item, territory, zone, name, base_level, patch_level in data[method]:
                level = patch_level if post_patch else base_level
                key = item, zone
                if level and key not in earlier_catches[spear]:
                    previous_territory, previous_level, _ = targets.get(key, (territory, level, name))
                    targets[key] = (min(previous_territory, territory), min(previous_level, level), name)
            names = Counter((name, zone) for (_, zone), (_, _, name) in targets.items())
            for (item, zone), (territory, level, name) in targets.items():
                offset = 0x10000000 + (item << 13) + kind_offset + territory
                if earlier_names[spear][name, zone] or names[name, zone] > 1:
                    name = f"{name} [{item}]"
                yield row(offset, "fish", "Spear" if spear else "Catch", "FSH", item, name, zone, level,
                          expansion_checkpoint=checkpoint, spearfishing=spear)
            earlier_catches[spear].update(targets)
            earlier_names[spear].update(names)
