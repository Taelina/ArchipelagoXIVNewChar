"""Personal ARR production targets from Recipe, GatheringPoint and FishingSpot."""

import json
from collections import Counter
from importlib.resources import files

from .quest_catalog import GUILDS, quest_check_id

PRODUCTION_KINDS = frozenset(("craft", "gather", "fish"))
_DATA = json.loads(files(__package__).joinpath("arr_production.json").read_text(encoding="utf-8"))
RECIPE_BANDS = tuple(f"Recipe Permit (Levels {start}–{start + 9})" for start in range(1, 51, 10))
_MATERIAL_NAMES = {item: name for _, item, _, _, name, *_ in _DATA["gathering"]}
_REPEATED_NAMES = Counter(_MATERIAL_NAMES.values())
GATHER_PERMITS = {
    item: f"Gathering Permit ({name})" if _REPEATED_NAMES[name] == 1
    else f"Gathering Permit ({name} #{item})"
    for item, name in _MATERIAL_NAMES.items()
}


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


def production_checks(base_id, armory, envoy, starting_capital, fishing, post_arr):
    def row(offset, kind, action, job, item, name, zone, level, master_book=False):
        guild = GUILDS[job]
        checks = [armory] if guild == starting_capital else [armory, envoy]
        if master_book:
            checks.append(quest_check_id(70058))
        qualifier = job if kind == "craft" else zone
        return dict(id=base_id + offset, name=f"{action} {name} ({qualifier})", kind=kind,
                    zone=zone, level=level, job=job, item_id=item, items=[], checks=checks,
                    guild_region=guild)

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
