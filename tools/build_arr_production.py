"""Rebuild ARR checks from xivapi CSV sheets and *Patches.json patch metadata."""

import csv
import json
import sys
from pathlib import Path


CRAFT_JOBS = ("CRP", "BSM", "ARM", "GSM", "LTW", "WVR", "ALC", "CUL")
GATHER_JOBS = ("MIN", "MIN", "BTN", "BTN")
BASE_ARR = 3  # Patch 2.05 precedes the post-Ultima MSQ.
END_ARR = 18  # Patch 2.55 in xivapi's patchlist.
TERRITORIES = {
    128: "Limsa Lominsa", 129: "Limsa Lominsa",
    130: "Ul'dah", 131: "Ul'dah", 132: "Gridania", 133: "Gridania",
    134: "Middle La Noscea", 135: "Lower La Noscea", 137: "Eastern La Noscea",
    138: "Western La Noscea", 139: "Upper La Noscea", 180: "Outer La Noscea",
    140: "Western Thanalan", 141: "Central Thanalan", 145: "Eastern Thanalan",
    146: "Southern Thanalan", 147: "Northern Thanalan", 148: "Central Shroud",
    152: "East Shroud", 153: "South Shroud", 154: "North Shroud",
    155: "Coerthas Central Highlands", 156: "Mor Dhona",
    339: "Mist", 340: "The Lavender Beds", 341: "The Goblet",
}


def build(source):
    def sheet(name):
        with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return {int(row["#"]): row for row in csv.DictReader(stream) if row["#"].isdigit()}

    def patches(name):
        return {int(key): value for key, value in
                json.loads((source / f"{name}Patches.json").read_text(encoding="utf-8-sig")).items()}

    items = sheet("Item")
    item_patches = patches("Item")
    recipe_levels = sheet("RecipeLevelTable")
    recipe_patches = patches("Recipe")
    crafts = []
    for key, recipe in sheet("Recipe").items():
        item = int(recipe["ItemResult"])
        patch = recipe_patches.get(key, 999)
        if not item or patch > END_ARR:
            continue
        level = int(recipe_levels[int(recipe["RecipeLevelTable"])]["ClassJobLevel"])
        if 1 <= level <= 50 and items[item]["Name"]:
            crafts.append([key, CRAFT_JOBS[int(recipe["CraftType"])], item, items[item]["Name"], level,
                           patch > BASE_ARR, int(recipe["SecretRecipeBook"]) != 0])

    gathering_items = sheet("GatheringItem")
    gathering_patches = patches("GatheringItem")
    node_bases = sheet("GatheringPointBase")
    node_patches = patches("GatheringPoint")
    gathering = {}
    for node_id, node in sheet("GatheringPoint").items():
        territory = int(node["TerritoryType"])
        patch = node_patches.get(node_id, 999)
        if territory not in TERRITORIES or patch > END_ARR:
            continue
        base = node_bases[int(node["GatheringPointBase"])]
        level = int(base["GatheringLevel"])
        node_type = int(base["GatheringType"])
        if not 1 <= level <= 50 or not 0 <= node_type < len(GATHER_JOBS):
            continue
        job = GATHER_JOBS[node_type]
        for index in range(8):
            gathering_id = int(base[f"Item[{index}]"])
            if gathering_id not in gathering_items or gathering_patches.get(gathering_id, 999) > END_ARR:
                continue
            entry = gathering_items[gathering_id]
            item = int(entry["Item"])
            if not item or not items[item]["Name"] or item_patches.get(item, 999) > END_ARR:
                continue
            patch_tier = max(patch, gathering_patches[gathering_id], item_patches[item]) > BASE_ARR
            key = job, item, territory
            # ARR starred items use gathering item levels 51–60 on level-50 nodes.
            required_level = max(level, min(50, int(entry["GatheringItemLevel"])))
            gathering.setdefault(key, {}).setdefault(patch_tier, []).append(required_level)

    fish_patches = patches("FishParameter")
    fish = {int(row["Item"]): (fish_patches[key], min(50, int(row["GatheringItemLevel"])))
            for key, row in sheet("FishParameter").items()
            if key in fish_patches and 0 < int(row["Item"]) and fish_patches[key] <= END_ARR}
    catches = {}
    for spot in sheet("FishingSpot").values():
        territory = int(spot["TerritoryType"])
        level = int(spot["GatheringLevel"])
        if territory not in TERRITORIES or not 1 <= level <= 50:
            continue
        for index in range(10):
            item = int(spot[f"Item[{index}]"])
            if item not in fish or not items[item]["Name"]:
                continue
            patch, fish_level = fish[item]
            patch_tier = patch > BASE_ARR or territory >= 339
            catches.setdefault((item, territory), {}).setdefault(patch_tier, []).append(max(level, fish_level))

    def levels(tiers):
        base_level = min(tiers.get(False, (0,)))
        return base_level, min(level for tier in tiers.values() for level in tier)

    return {
        "recipes": crafts,
        "gathering": [[job, item, territory, TERRITORIES[territory], items[item]["Name"], *levels(tiers)]
                      for (job, item, territory), tiers in sorted(gathering.items())],
        "fishing": [[item, territory, TERRITORIES[territory], items[item]["Name"], *levels(tiers)]
                    for (item, territory), tiers in sorted(catches.items())],
    }


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "ffxiv_new_char" / "arr_production.json"
    destination.write_text(json.dumps(build(Path(sys.argv[1])), ensure_ascii=False, separators=(",", ":")) + "\n",
                           encoding="utf-8")
