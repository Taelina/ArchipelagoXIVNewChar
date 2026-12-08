"""Dawntrail duty and overworld checks."""
import json
from importlib.resources import files

from .heavensward import Duty
from .quest_catalog import quest_check_id

DT_ENTRY = 70396
QUEEN_DUTY = 984
THRALL_QUEST = 71012
DT_JOB_START = {"VPR": 80, "PCT": 80}
DT_JOB_UNLOCK_QUEST = {"VPR": 70384, "PCT": 70390}

DT_SOURCES = {
    "Tuliyollal": "Old Sharlayan", "Kozama'uka": "Tuliyollal", "Urqopacha": "Tuliyollal",
    "Yak T'el": "Tuliyollal", "Shaaloani": "Tuliyollal", "Heritage Found": "Shaaloani",
    "Solution Nine": "Heritage Found", "Living Memory": "Heritage Found", "Sunperch": "Tuliyollal",
    "Earthen Sky Hideout": "Heritage Found", "The Backroom": "Solution Nine",
    "Shrouded Laboratory": "Heritage Found", "Break Room": "Solution Nine",
    "Throne Room": "Solution Nine", "Containment Complex 10-29": "Heritage Found",
    "Alexandria Crater": "Heritage Found", "Treno": "Alexandria Crater",
    "Unmoored Isle": "Mare Lamentorum",
}
DT_FIELD_ZONES = {
    "Urqopacha": (1187, 70407, 90), "Kozama'uka": (1188, 70401, 90),
    "Yak T'el": (1189, 70433, 94), "Shaaloani": (1190, 70448, 95),
    "Heritage Found": (1191, 70462, 97), "Living Memory": (1192, 70484, 99),
}
# Main teleport crystals, with their earliest modeled story checkpoint.
DT_AETHERYTES = (
    (200, 1187, "Urqopacha", "Wachunpelo", 70407),
    (201, 1187, "Urqopacha", "Worlar's Echo", 70425),
    (202, 1188, "Kozama'uka", "Ok'hanu", 70401),
    (203, 1188, "Kozama'uka", "Many Fires", 70415),
    (204, 1188, "Kozama'uka", "Earthenshire", 70416),
    (205, 1189, "Yak T'el", "Iq Br'aax", 70433),
    (206, 1189, "Yak T'el", "Mamook", 70439),
    (207, 1190, "Shaaloani", "Hhusatahwi", 70448),
    (208, 1190, "Shaaloani", "Sheshenewezi Springs", 70451),
    (209, 1190, "Shaaloani", "Mehwahhetsoan", 70453),
    (210, 1191, "Heritage Found", "Yyasulani Station", 70462),
    (211, 1191, "Heritage Found", "The Outskirts", 70464),
    (212, 1191, "Heritage Found", "Electrope Strike", 70468),
    (213, 1192, "Living Memory", "Leynode Mnemo", 70484),
    (214, 1192, "Living Memory", "Leynode Pyro", 70487),
    (215, 1192, "Living Memory", "Leynode Aero", 70490),
    (216, 1185, "Tuliyollal", "Tuliyollal", DT_ENTRY),
    (217, 1186, "Solution Nine", "Solution Nine", 70469),
    (238, 1188, "Kozama'uka", "Dock Poga", 70418),
)

_data = json.loads(files(__package__).joinpath("dt_duties.json").read_text(encoding="utf-8"))
DT_STORY_DUTIES, DT_PATCH_STORY_DUTIES, DT_OPTIONAL_DUNGEONS, DT_OPTIONAL_TRIALS, DT_OPTIONAL_RAIDS = (
    tuple(Duty(*row) for row in group) for group in _data
)
DT_BASE_OPTIONALS = DT_OPTIONAL_DUNGEONS[:2] + DT_OPTIONAL_TRIALS[:2]
DT_OPTIONAL_DUTIES = DT_OPTIONAL_DUNGEONS + DT_OPTIONAL_TRIALS + DT_OPTIONAL_RAIDS
DT_DUTIES = DT_STORY_DUTIES + DT_PATCH_STORY_DUTIES + DT_OPTIONAL_DUTIES
DT_CLEAR_PROVES_EARLIER = {duty.id for duty in DT_DUTIES if len(duty.bosses) > 1 and duty.id != 1066}


def dt_overworld(row, fate_count, post_dt):
    for crystal, territory, zone, label, quest in DT_AETHERYTES:
        if crystal == 238 and not post_dt:
            continue
        yield row(0x4100 + crystal, f"{label} Aetheryte", "attunement", zone, 90,
                  checks=(quest_check_id(quest),), aetheryte_id=crystal, territory_id=territory)
    for index, (zone, (territory, quest, level)) in enumerate(DT_FIELD_ZONES.items()):
        for number in range(1, fate_count + 1):
            yield row(0x5700 + index * 20 + number, f"{zone} FATE {number}", "fate", zone, level,
                      checks=(quest_check_id(quest),), territory_id=territory)
