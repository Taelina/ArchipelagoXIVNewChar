"""Rebuild production checks from xivapi CSV sheets and *Patches.json patch metadata."""

import csv
import json
import sys
from pathlib import Path


CRAFT_JOBS = ("CRP", "BSM", "ARM", "GSM", "LTW", "WVR", "ALC", "CUL")
GATHER_JOBS = ("MIN", "MIN", "BTN", "BTN")
BASE_ARR = 3  # Patch 2.05 precedes the post-Ultima MSQ.
END_ARR = 18  # Patch 2.55 in xivapi's patchlist.
BASE_HW = 19
END_HW = 35
BASE_SB = 36
END_SB = 55  # Patch 4.56, the final MSQ update of Stormblood.
BASE_SHB = 58
END_SHB = 76  # Patch 5.55.
BASE_EW = 77
END_EW = 93  # Patch 6.55, the last Endwalker MSQ update.
BASE_DT = 95
END_DT = 108
DT_TERRITORIES = {1185: "Tuliyollal", 1186: "Solution Nine", 1187: "Urqopacha",
                  1188: "Kozama'uka", 1189: "Yak T'el", 1190: "Shaaloani",
                  1191: "Heritage Found", 1192: "Living Memory"}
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
HW_TERRITORIES = {
    397: "Coerthas Western Highlands", 398: "The Dravanian Forelands",
    399: "The Dravanian Hinterlands", 400: "The Churning Mists", 401: "The Sea of Clouds",
    402: "Azys Lla", 418: "Ishgard", 419: "Ishgard", 478: "Idyllshire",
}
SB_TERRITORIES = {
    612: "The Fringes", 613: "The Ruby Sea", 614: "Yanxia", 620: "The Peaks", 621: "The Lochs",
    622: "The Azim Steppe", 628: "Kugane", 635: "Rhalgr's Reach", 641: "Shirogane",
    759: "The Doman Enclave",
}
SHB_TERRITORIES = {
    813: "Lakeland", 814: "Kholusia", 815: "Amh Araeng", 816: "Il Mheg",
    817: "The Rak'tika Greatwood", 818: "The Tempest", 819: "The Crystarium",
    820: "Eulmore",
}
EW_TERRITORIES = {
    956: "Labyrinthos", 957: "Thavnair", 958: "Garlemald", 959: "Mare Lamentorum",
    960: "Ultima Thule", 961: "Elpis", 962: "Old Sharlayan", 963: "Radz-at-Han",
}


def build(source, expansion):
    def sheet(name):
        with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return {int(row["#"]): row for row in csv.DictReader(stream) if row["#"].isdigit()}

    def patches(name):
        return {int(key): value for key, value in
                json.loads((source / f"{name}Patches.json").read_text(encoding="utf-8-sig")).items()}

    min_patch, base_patch, final_patch, max_level, new_territories = {
        "arr": (0, BASE_ARR, END_ARR, 50, {}),
        "hw": (BASE_HW, BASE_HW, END_HW, 60, HW_TERRITORIES),
        "sb": (BASE_SB, BASE_SB, END_SB, 70, SB_TERRITORIES),
        "shb": (BASE_SHB, BASE_SHB, END_SHB, 80, SHB_TERRITORIES),
        "dt": (BASE_DT, BASE_DT, END_DT, 100, DT_TERRITORIES),
        "ew": (BASE_EW, BASE_EW, END_EW, 90, EW_TERRITORIES),
    }[expansion]
    territories = TERRITORIES | new_territories
    if expansion in ("sb", "shb", "ew", "dt"):
        territories |= HW_TERRITORIES
    if expansion in ("shb", "ew", "dt"):
        territories |= SB_TERRITORIES
    if expansion in ("ew", "dt"):
        territories |= SHB_TERRITORIES
    if expansion == "dt":
        territories |= EW_TERRITORIES
    patch_territories = (339, 340, 341, 641, 759)
    items = sheet("Item")
    item_patches = patches("Item")
    recipe_levels = sheet("RecipeLevelTable")
    recipe_patches = patches("Recipe")
    crafts = []
    for key, recipe in sheet("Recipe").items():
        item = int(recipe["ItemResult"])
        patch = recipe_patches.get(key, item_patches.get(item, 999) if expansion == "dt" else 999)
        if not item or not min_patch <= patch <= final_patch:
            continue
        level = int(recipe_levels[int(recipe["RecipeLevelTable"])]["ClassJobLevel"])
        if 1 <= level <= max_level and items[item]["Name"]:
            crafts.append([key, CRAFT_JOBS[int(recipe["CraftType"])], item, items[item]["Name"], level,
                           patch > base_patch, int(recipe["SecretRecipeBook"]) != 0])

    gathering_items = sheet("GatheringItem")
    gathering_patches = patches("GatheringItem")
    node_bases = sheet("GatheringPointBase")
    node_patches = patches("GatheringPoint")
    gathering = {}
    for node_id, node in sheet("GatheringPoint").items():
        territory = int(node["TerritoryType"])
        patch = node_patches.get(node_id, base_patch if expansion == "dt" and territory in new_territories else 999)
        if territory not in territories or patch > final_patch:
            continue
        base = node_bases[int(node["GatheringPointBase"])]
        level = int(base["GatheringLevel"])
        node_type = int(base["GatheringType"])
        if not 1 <= level <= max_level or not 0 <= node_type < len(GATHER_JOBS):
            continue
        job = GATHER_JOBS[node_type]
        for index in range(8):
            gathering_id = int(base[f"Item[{index}]"])
            if gathering_id not in gathering_items:
                continue
            entry = gathering_items[gathering_id]
            item = int(entry["Item"])
            gathering_patch = gathering_patches.get(gathering_id, item_patches.get(item, 999)
                                                    if expansion == "dt" else 999)
            if gathering_patch > final_patch:
                continue
            if item not in items or not items[item]["Name"] or item_patches.get(item, 999) > final_patch:
                continue
            first = max(patch, gathering_patch, item_patches[item])
            if first < min_patch and territory not in new_territories:
                continue
            patch_tier = first > base_patch or (expansion in ("sb", "shb", "ew", "dt") and territory in patch_territories)
            key = job, item, territory
            # ARR starred items use gathering item levels 51–60 on level-50 nodes.
            required_level = max(level, min(max_level, int(entry["GatheringItemLevel"])))
            gathering.setdefault(key, {}).setdefault(patch_tier, []).append(required_level)

    fish_patches = patches("FishParameter")
    if expansion == "dt":
        for key, row in sheet("FishParameter").items():
            fish_patches.setdefault(key, item_patches.get(int(row["Item"]), 999))
    fish = {int(row["Item"]): (fish_patches[key], min(max_level, int(row["GatheringItemLevel"])))
            for key, row in sheet("FishParameter").items()
            if key in fish_patches and 0 < int(row["Item"]) and fish_patches[key] <= final_patch}
    catches = {}
    for spot in sheet("FishingSpot").values():
        territory = int(spot["TerritoryType"])
        level = int(spot["GatheringLevel"])
        if territory not in territories or not 1 <= level <= max_level:
            continue
        for index in range(10):
            item = int(spot[f"Item[{index}]"])
            if item not in fish or not items[item]["Name"]:
                continue
            patch, fish_level = fish[item]
            if patch < min_patch and territory not in new_territories:
                continue
            patch_tier = patch > base_patch or territory in patch_territories
            catches.setdefault((item, territory), {}).setdefault(patch_tier, []).append(max(level, fish_level))

    def levels(tiers):
        base_level = min(tiers.get(False, (0,)))
        return base_level, min(level for tier in tiers.values() for level in tier)

    result = {
        "recipes": crafts,
        "gathering": [[job, item, territory, territories[territory], items[item]["Name"], *levels(tiers)]
                      for (job, item, territory), tiers in sorted(gathering.items())],
        "fishing": [[item, territory, territories[territory], items[item]["Name"], *levels(tiers)]
                    for (item, territory), tiers in sorted(catches.items())],
    }
    if expansion in ("sb", "shb", "ew", "dt"):
        spearfish = sheet("SpearfishingItem")
        spear_catches = {}
        for spot in sheet("SpearfishingNotebook").values():
            territory, level = int(spot["TerritoryType"]), int(spot["GatheringLevel"])
            if territory not in new_territories or not max_level - 9 <= level <= max_level:
                continue
            base = node_bases[int(spot["GatheringPointBase"])]
            for index in range(8):
                row = spearfish.get(int(base[f"Item[{index}]"]))
                if row is None:
                    continue
                item = int(row["Item"])
                patch = item_patches.get(item, 999)
                if item in items and items[item]["Name"] and min_patch <= patch <= final_patch:
                    spear_catches.setdefault((item, territory), {}).setdefault(patch > base_patch, []).append(level)
        result["spearfishing"] = [
            [item, territory, territories[territory], items[item]["Name"], *levels(tiers)]
            for (item, territory), tiers in sorted(spear_catches.items())
        ]
    return result


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "ffxiv_new_char"
    for label in ("arr", "hw", "sb", "shb", "ew", "dt"):
        (destination / f"{label}_production.json").write_text(
            json.dumps(build(Path(sys.argv[1]), label), ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8")
