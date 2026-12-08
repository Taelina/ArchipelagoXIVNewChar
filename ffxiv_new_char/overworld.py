"""Main teleport crystals and FATE zones from the ARR game-data sheets."""

from .quest_catalog import quest_check_id

MAX_FATES = 20

# Preserve order: the index is part of each new FATE location ID.
FATE_ZONES = (
    "Middle La Noscea", "Lower La Noscea", "Eastern La Noscea", "Western La Noscea",
    "Upper La Noscea", "Outer La Noscea", "Western Thanalan", "Central Thanalan",
    "Eastern Thanalan", "Southern Thanalan", "Northern Thanalan", "Central Shroud",
    "East Shroud", "South Shroud", "North Shroud", "Coerthas Central Highlands", "Mor Dhona",
)

FATE_TERRITORIES = dict(zip(FATE_ZONES, (
    134, 135, 137, 138, 139, 180, 140, 141, 145, 146, 147, 148, 152, 153, 154, 155, 156,
), strict=True))

# Client Aetheryte and TerritoryType row IDs. Existing checks retain their original
# offsets; new ones use a separate location ID range derived from the crystal ID.
ATTUNEMENTS = (
    (8, 129, "Limsa Lominsa", "Limsa Lominsa", 2),
    (52, 134, "Middle La Noscea", "Summerford Farms", 5),
    (14, 138, "Western La Noscea", "Aleport", 6),
    (2, 132, "Gridania", "Gridania", 31),
    (3, 148, "Central Shroud", "Bentbranch Meadows", 32),
    (9, 130, "Ul'dah", "Ul'dah", 33),
    (53, 141, "Central Thanalan", "Black Brush Station", 34),
    (4, 152, "East Shroud", "The Hawthorne Hut", None),
    (5, 153, "South Shroud", "Quarrymill", None),
    (6, 153, "South Shroud", "Camp Tranquil", None),
    (7, 154, "North Shroud", "Fallgourd Float", None),
    (10, 135, "Lower La Noscea", "Moraby Drydocks", None),
    (11, 137, "Eastern La Noscea", "Costa del Sol", None),
    (12, 137, "Eastern La Noscea", "Wineport", None),
    (13, 138, "Western La Noscea", "Swiftperch", None),
    (15, 139, "Upper La Noscea", "Camp Bronze Lake", None),
    (16, 180, "Outer La Noscea", "Camp Overlook", None),
    (17, 140, "Western Thanalan", "Horizon", None),
    (18, 145, "Eastern Thanalan", "Camp Drybone", None),
    (19, 146, "Southern Thanalan", "Little Ala Mhigo", None),
    (20, 146, "Southern Thanalan", "Forgotten Springs", None),
    (21, 147, "Northern Thanalan", "Camp Bluefog", None),
    (22, 147, "Northern Thanalan", "Ceruleum Processing Plant", None),
    (23, 155, "Coerthas Central Highlands", "Camp Dragonhead", None),
    (24, 156, "Mor Dhona", "Revenant's Toll", None),
)
PATCH_ATTUNEMENTS = (
    (55, 250, "Wolves' Den Pier", "Wolves' Den Pier", None),
    (62, 144, "The Gold Saucer", "The Gold Saucer", None),
)
HOUSING = (
    ("Mist", "Lower La Noscea", 66750, 5),
    ("The Lavender Beds", "Central Shroud", 66748, 10),
    ("The Goblet", "Western Thanalan", 66749, 5),
)


def overworld_checks(row, route, post_arr, prototype, company):
    for aetheryte, territory, zone, label, old_offset in ATTUNEMENTS + (PATCH_ATTUNEMENTS if post_arr else ()):
        if prototype and old_offset not in (2, 5, 6) and zone not in route.open_regions:
            continue
        level, previous, source = 1, (), None
        if aetheryte == 55:
            level, previous, source = 30, (quest_check_id((66219, 66220, 66221)[company]),), "Lower La Noscea"
        elif aetheryte == 62:
            level, previous, source = 15, (quest_check_id(route.envoy),), "Ul'dah"
        yield row(old_offset if old_offset is not None else 0x4000 + aetheryte,
                  f"{label} Aetheryte", "attunement", zone, level=level, checks=previous,
                  aetheryte_id=aetheryte, territory_id=territory, source_region=source)

    if post_arr:
        for index, (zone, source, quest_id, level) in enumerate(HOUSING):
            yield row(0x4080 + index, f"Where the Heart Is ({zone})", "quest", zone,
                      level=level, quest_id=quest_id, source_region=source)


def fate_checks(base_id, count, job, zones=FATE_ZONES):
    for index, zone in enumerate(FATE_ZONES):
        if zone not in zones:
            continue
        for number in range(1, count + 1):
            offset = 10 + number if index == 0 else 0x5000 + index * MAX_FATES + number
            yield dict(id=base_id + offset, name=f"{zone} FATE {number}", kind="fate", zone=zone,
                       level=1, job=job, items=[], checks=[], territory_id=FATE_TERRITORIES[zone])
