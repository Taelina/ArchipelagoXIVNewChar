"""Minimum entry levels and travel prerequisites for region rewards."""

from .dawntrail import DT_FIELD_ZONES
from .endwalker import EW_ENTRY, EW_FIELD_ZONES
from .heavensward import HW_FIELD_ZONES
from .quest_catalog import START_ROUTES, quest_check_id
from .shadowbringers import SHB_ENTRY, SHB_FIELD_ZONES
from .stormblood import SB_FIELD_ZONES

# Use the first playable part of a field zone, even when later areas in
# the same zone have higher-level enemies and quests.
ARR_TRAVEL = {
    "Lower La Noscea": (5, "Limsa Lominsa"),
    "Western La Noscea": (10, "Middle La Noscea"),
    "Eastern La Noscea": (30, "Lower La Noscea"),
    "Upper La Noscea": (20, "Western La Noscea"),
    "Outer La Noscea": (30, "Upper La Noscea"),
    "Western Thanalan": (5, "Ul'dah"),
    "Eastern Thanalan": (15, "Central Thanalan"),
    "Southern Thanalan": (20, "Eastern Thanalan"),
    "Northern Thanalan": (40, "Mor Dhona"),
    "East Shroud": (10, "Central Shroud"),
    "South Shroud": (20, "Central Shroud"),
    "North Shroud": (5, "Gridania"),
    "Coerthas Central Highlands": (35, "North Shroud"),
    "Mor Dhona": (45, "Coerthas Central Highlands"),
    "The Waking Sands": (15, "Limsa Lominsa"),
    "The Rising Stones": (50, "Mor Dhona"),
    "Intercessory": (50, "Coerthas Central Highlands"),
    "Wolves' Den Pier": (30, "Lower La Noscea"),
    "The Gold Saucer": (15, "Ul'dah"),
    "Mist": (5, "Lower La Noscea"),
    "The Lavender Beds": (10, "Central Shroud"),
    "The Goblet": (5, "Western Thanalan"),
}
CAPITALS = {route.capital for route in START_ROUTES.values()}
START_FIELDS = {route.field: route.capital for route in START_ROUTES.values()}

# These are the quests at the departure side of the transition. A quest
# that already takes place inside the destination cannot unlock that zone.
STORY_TRAVEL = {
    zone: (level, quest)
    for fields in (HW_FIELD_ZONES, SB_FIELD_ZONES, SHB_FIELD_ZONES, EW_FIELD_ZONES, DT_FIELD_ZONES)
    for zone, (_, quest, level) in fields.items()
} | {
    "The Waking Sands": (15, 66196),
    "The Rising Stones": (50, 66728),
    "Intercessory": (50, 65908),
    "Ishgard": (50, 65964),
    "Fortemps Manor": (50, 67116),
    "The Sea of Clouds": (50, 67126),
    "The Churning Mists": (53, 67153),
    "The Dravanian Hinterlands": (58, 67190),
    "Idyllshire": (58, 67191),
    "Matoya's Cave": (59, 67195),
    "Rhalgr's Reach": (60, 67983),
    "Kugane": (61, 68005),
    "Ruby Bazaar Offices": (70, 68565),
    "Shirogane": (61, 68008),
    "The Doman Enclave": (70, 68562),
    "Kienkan": (70, 68564),
    "Alliance Headquarters": (70, 68718),
    "The Interdimensional Rift": (70, 68089),
    "The Crystarium": (70, SHB_ENTRY),
    "The Ocular": (70, 68817),
    "Eulmore": (70, 68822),
    "The Empty": (80, 69190),
    "Command Room": (80, 69550),
    "Lotus Stand": (80, 69601),
    "Old Sharlayan": (80, EW_ENTRY),
    "Empyreum": (60, 67783),
    "Radz-at-Han": (81, 69914),
    "The Nethergate": (83, 69931),
    "Weaver's Warding": (90, 70065),
    "Hydromantic Terraces": (90, 70128),
    "Carcere IV": (90, 70129),
    "Troia Keep": (90, 70130),
    "Zero's Domain": (90, 70131),
    "Estinien's Chambers": (90, 70271),
    "The Red Moon": (90, 70277),
    "Tuliyollal": (90, 70289),  # The Coming Dawn, before boarding in Old Sharlayan.
    "Sunperch": (96, 70455),
    "Earthen Sky Hideout": (97, 70466),
    "Solution Nine": (97, 70469),
    "The Backroom": (98, 70473),
    "Shrouded Laboratory": (100, 70782),
    "Break Room": (100, 70835),
    "Throne Room": (100, 70840),
    "Containment Complex 10-29": (100, 70904),
    "Alexandria Crater": (100, 70963),
    "Treno": (100, 70964),
    "Unmoored Isle": (100, 71011),
}

# The listed source for some repeatable checks is a teleport hub rather
# than the route used on the first story visit.
DEPARTURE_REGIONS = {
    "The Lochs": "Rhalgr's Reach",
    "Il Mheg": "The Crystarium",
    "Living Memory": "Tuliyollal",
}

# The modeled quest begins in the Forelands and takes the player through
# the Hinterlands to the gates of Idyllshire.
QUEST_TRAVEL = {quest_check_id(67191): "The Dravanian Hinterlands"}


def region_access(zone, sources, route, company, checks):
    if zone in CAPITALS:
        return 14, route.capital, quest_check_id(route.envoy)
    if zone in START_FIELDS:
        return 14, START_FIELDS[zone], quest_check_id(route.envoy)
    level, parent = ARR_TRAVEL.get(zone, (1, sources.get(zone)))
    milestone = None
    if zone in STORY_TRAVEL:
        level, quest = STORY_TRAVEL[zone]
        milestone = quest_check_id(quest)
    elif zone == "Wolves' Den Pier":
        milestone = quest_check_id((66219, 66220, 66221)[company])
    elif zone == "The Gold Saucer":
        milestone = quest_check_id(route.envoy)
    return level, DEPARTURE_REGIONS.get(zone, parent), milestone if milestone in checks else None
