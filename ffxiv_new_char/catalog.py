"""ARR milestone and duty catalog. Numeric Archipelago IDs remain stable."""

from .dawntrail import DT_CLEAR_PROVES_EARLIER, DT_DUTIES, DT_SOURCES, QUEEN_DUTY, dt_overworld
from .endwalker import EW_CLEAR_PROVES_EARLIER, EW_CRITERION_DUTIES, EW_DUTIES, EW_SOURCES, EW_VARIANT_DUTIES, ew_overworld
from .heavensward import HW_DUTIES, HW_SOURCES, THORDAN_DUTY, hw_overworld
from .overworld import fate_checks, overworld_checks
from .optional_duties import LEVELING_DUNGEONS, OPTIONAL_DUTIES, optional_duty_rows
from .production import production_permit_items
from .quest_catalog import CLASS_UPGRADES, JOB_BASE, JOB_TRACKS, START_ROUTES, quest_check_id
from .shadowbringers import HADES_DUTY, SHB_CLEAR_PROVES_EARLIER, SHB_DUTIES, SHB_SOURCES, shb_overworld
from .stormblood import SB_CLEAR_PROVES_EARLIER, SB_DUTIES, SB_SOURCES, SHINRYU_DUTY, sb_overworld

BASE_ID = 0xFF1400
CAP = "MRD / WAR +5 Levels"
WEST = "Western La Noscea"
SASTASHA = "Sastasha"
CUL = "Culinarian (Level 5)"
FILLER = "Sailor's Token"
TRAPS = {
    "Moogle Paperwork Ambush": "A moogle has rejected your Adventurer Permit. Please initial all 47 pages, kupo.",
    "Chocobo Union Break": "Your chocobo has filed for a mandatory snack break. Compensation is one Gysahl Green.",
    "Spriggan Tax Audit": "A spriggan has assessed your rocks. It insists all of them are suspiciously round.",
    "Duty Finder Hold Music": "Estimated wait time: eleven seconds, or roughly three Astral Eras.",
}
COPPERBELL = "Copperbell Mines"
HAUKKE = "Haukke Manor"
JOB_QUEST = BASE_ID + 4
DUTY_ACCESS = BASE_ID + 8
GOAL = BASE_ID + 62
ULTIMA_GOAL = BASE_ID + 161
VISHAP_GOAL = BASE_ID + 190
QUEEN_GOAL = BASE_ID + 0xA000 + QUEEN_DUTY * 16 + 1
THORDAN_GOAL = BASE_ID + 0xA000 + THORDAN_DUTY * 16 + 1
SHINRYU_GOAL = BASE_ID + 0xA000 + SHINRYU_DUTY * 16 + 1
HADES_GOAL = BASE_ID + 0xA000 + HADES_DUTY * 16 + 1

# Location offset, duty name, ContentFinderCondition ID, InstanceContent ID,
# minimum level, entrance zone, and encounters in game order.
# Repeated NameIds specify cumulative kills of separate actors within one instance.
COPPERBELL_DUNGEON = (80, COPPERBELL, 3, 3, 17, "Western Thanalan",
                      (("Kottos", [548]), ("Ichorous Ire", [554]), ("Gyges the Great", [])))
HAUKKE_DUNGEON = (90, HAUKKE, 6, 6, 28, "Central Shroud",
                  (("Manor Claviger", [423]), ("Manor Steward and Manor Jester", [427, 426]),
                   ("Lady Amandine", [])))
DUNGEONS = (COPPERBELL_DUNGEON, HAUKKE_DUNGEON)  # Legacy prototype sampling order.
BASE_DUNGEONS = (
    (70, "The Tam-Tara Deepcroft", 2, 2, 16, "Central Shroud",
     (("Void Soulcounter I", [455]), ("Void Soulcounter II", [455, 455]),
      ("Void Soulcounter III", [455, 455, 455]), ("Galvanth the Dominator", []))),
    COPPERBELL_DUNGEON,
    (100, "The Thousand Maws of Toto-Rak", 1, 1, 24, "South Shroud",
     (("Coeurl o' Nine Tails I", [442]), ("Coeurl o' Nine Tails II", [442, 442]), ("Graffias", []))),
    HAUKKE_DUNGEON,
    (110, "Brayflox's Longstop", 8, 8, 32, "Eastern La Noscea",
     (("Great Yellow Pelican", [1280]), ("Inferno Drake", [1284]), ("Hellbender", [1286]), ("Aiatar", []))),
    (120, "The Stone Vigil", 11, 11, 41, "Coerthas Central Highlands",
     (("Chudo-Yudo", [1677]), ("Koshchei", [1678]), ("Isgebind", []))),
    (130, "Castrum Meridianum", 15, 15, 50, "Northern Thanalan",
     (("The Black Eft", [557]), ("Magitek Vanguard F-1", [2116]), ("Livia sas Junius", []))),
    (140, "The Praetorium", 16, 86, 50, "Northern Thanalan",
     (("Mark II Magitek Colossus", [2134]), ("Nero tol Scaeva", [2135]), ("Gaius van Baelsar", []))),
    (160, "The Porta Decumana", 830, 20082, 50, "Northern Thanalan", (("Ultima Weapon", []),)),
)
PATCH_DUNGEONS = (
    (170, "Snowcloak", 27, 27, 50, "Coerthas Central Highlands",
     (("Wandil", [3038]), ("Yeti", [3040]), ("Fenrir", []))),
    (180, "The Keeper of the Lake", 32, 32, 50, "Mor Dhona",
     (("Einhander", [3369]), ("Magitek Gunship", [3373]), ("Midgardsormr", []))),
)
# Current Duty Finder trials and raid encounters, ordered along the ARR route.
BASE_TRIALS = (
    (200, "The Bowl of Embers", 56, 20001, 20, "Southern Thanalan", (("Ifrit", []),)),
    (210, "The Navel", 57, 20002, 34, "Outer La Noscea", (("Titan", []),)),
    (220, "The Howling Eye", 58, 20003, 44, "Coerthas Central Highlands", (("Garuda", []),)),
)
PATCH_TRIALS = (
    (230, "Thornmarch (Hard)", 66, 20011, 50, "East Shroud", (("Good King Moggle Mog XII", []),)),
    (240, "The Whorleater (Hard)", 72, 20017, 50, "Lower La Noscea", (("Leviathan", []),)),
    (250, "The Striking Tree (Hard)", 77, 20022, 50, "East Shroud", (("Ramuh", []),)),
    (260, "Akh Afah Amphitheatre (Hard)", 79, 20024, 50, "Coerthas Central Highlands", (("Shiva", []),)),
    (270, "The Bowl of Embers (Hard)", 59, 20004, 50, "Western Thanalan", (("Ifrit", []),)),
    (280, "The Howling Eye (Hard)", 61, 20006, 50, "Western Thanalan", (("Garuda", []),)),
    (290, "The Navel (Hard)", 60, 20005, 50, "Western Thanalan", (("Titan", []),)),
    (300, "The Chrysalis", 84, 20029, 50, "The Rising Stones", (("Nabriales", []),)),
)
CRYSTAL_TOWER = (
    (310, "The Labyrinth of the Ancients", 92, 30001, 50, "Mor Dhona",
     (("Bone Dragon", [706]), ("Atomos", [1872]), ("Thanatos", [710]), ("Allagan Bomb", [1873]),
      ("King Behemoth", [727]), ("Phlegethon", []))),
    (320, "Syrcus Tower", 102, 30011, 50, "Mor Dhona",
     (("Scylla", [2809]), ("Glasya Labolas", [2815]), ("Amon", [2821]), ("Xande", []))),
    (330, "The World of Darkness", 111, 30020, 50, "Mor Dhona",
     (("Angra Mainyu", [3231]), ("Five-headed Dragon", [3227]), ("Atomos Prime", [3251]),
      ("Cerberus", [3234]), ("Cloud of Darkness", []))),
)
BASE_DUTIES = (
    *BASE_DUNGEONS[:2], BASE_TRIALS[0], *BASE_DUNGEONS[2:5], BASE_TRIALS[1],
    BASE_DUNGEONS[5], BASE_TRIALS[2], *BASE_DUNGEONS[6:],
)
PATCH_DUTIES = (
    *PATCH_TRIALS[:3], PATCH_DUNGEONS[0], PATCH_TRIALS[3], *PATCH_TRIALS[4:7],
    PATCH_DUNGEONS[1], PATCH_TRIALS[7], *CRYSTAL_TOWER,
)
ALL_DUTIES = BASE_DUTIES + PATCH_DUTIES
START_REGIONS = frozenset(("Limsa Lominsa", "Middle La Noscea"))
REGION_NAMES = (
    WEST, "Central Shroud", "Western Thanalan", "Southern Thanalan", "South Shroud",
    "Eastern La Noscea", "Outer La Noscea", "Coerthas Central Highlands", "Northern Thanalan",
    "East Shroud", "Lower La Noscea", "Mor Dhona", "The Rising Stones",
    "Central Thanalan", "Eastern Thanalan", "Gridania", "Intercessory", "North Shroud",
    "The Waking Sands", "Ul'dah", "Upper La Noscea",
    "Limsa Lominsa", "Middle La Noscea",
    "Wolves' Den Pier", "The Gold Saucer", "Mist", "The Lavender Beds", "The Goblet",
    *HW_SOURCES, *SB_SOURCES, *SHB_SOURCES, *EW_SOURCES, *DT_SOURCES,
)
CAPE_WESTWIND = BASE_ID + 195
ITEMS = {name: BASE_ID + index for index, name in enumerate(
    (CAP, WEST, SASTASHA, CUL, FILLER, COPPERBELL, HAUKKE)
)}
ITEMS.update({name: BASE_ID + 0x100 + offset for offset, name, *_ in ALL_DUTIES if name not in ITEMS})
ITEMS.update({name: BASE_ID + offset for offset, name, *_ in optional_duty_rows(OPTIONAL_DUTIES)})
ITEMS.update({duty.title: BASE_ID + duty.offset for duty in HW_DUTIES + SB_DUTIES + SHB_DUTIES + EW_DUTIES + DT_DUTIES})
ITEMS.update({zone: BASE_ID + 0x300 + index for index, zone in enumerate(REGION_NAMES) if zone not in ITEMS})
JOB_ITEMS = {"MRD": CAP, "CUL": CUL, **{
    job: f'{" / ".join((job, *CLASS_UPGRADES.get(job, ())))} +5 Levels' for job in JOB_TRACKS
}}
ITEMS.update({JOB_ITEMS[job]: JOB_BASE + index for index, job in enumerate(JOB_TRACKS)})
ITEMS.update(production_permit_items(BASE_ID))
ITEMS.update({name: BASE_ID + 0x9100 + index for index, name in enumerate(TRAPS)})
NATIVE_REQUIREMENTS = {
    SASTASHA: (DUTY_ACCESS, "Sastasha's native Duty Finder unlock"),
    **{name: (BASE_ID + offset, f"{name}'s native Duty Finder unlock")
       for offset, name, *_ in ALL_DUTIES},
    **{name: (BASE_ID + offset, f"{name}'s native Duty Finder unlock")
       for offset, name, *_ in optional_duty_rows(OPTIONAL_DUTIES)},
    **{duty.title: (BASE_ID + duty.offset, f"{duty.title}'s native Duty Finder unlock")
       for duty in HW_DUTIES + SB_DUTIES + SHB_DUTIES + EW_DUTIES + DT_DUTIES},
}


def catalog(fates, dungeons=(), vishap=False, route=START_ROUTES["marauder"], prototype=False, company=1,
            optional_duties=(), hw_duties=(), heavensward=False, sb_duties=(), post_sb=False, shb_duties=(),
            ew_duties=(), dt_duties=(), post_dt=False):
    def row(offset, name, kind, zone, level=1, job=route.job, items=(), checks=(), **game_data):
        return dict(id=BASE_ID + offset, name=name, kind=kind, zone=zone, level=level,
                    job=job, items=[ITEMS[item] for item in items], checks=list(checks), **game_data)

    rows = [
        row(1, "On to Summerford", "quest", "Middle La Noscea", 4, quest_id=65998),
        row(3, "Axe in the Stone", "quest", "Middle La Noscea", 5, job="MRD", quest_id=65849),
        row(4, "Wake of Destruction", "quest", "Middle La Noscea", 10, job="MRD", checks=(BASE_ID + 3,),
            quest_id=65850 if route.job == "MRD" else 65851),
        row(7, "Craft Table Salt", "craft", "Limsa Lominsa", job="CUL", items=(CUL,), checks=(quest_check_id(route.armory),),
            item_id=4847),
        row(8, "Unlock Sastasha in Duty Finder", "duty_access", WEST, 15, items=(WEST,), duty_id=4),
        row(60, "Sastasha — Chopper", "boss", SASTASHA, 15, items=(WEST, SASTASHA),
            checks=(DUTY_ACCESS,), duty_id=4, enemies=[1204]),
        row(61, "Sastasha — Captain Madison", "boss", SASTASHA, 15, items=(WEST, SASTASHA),
            checks=(BASE_ID + 60,), duty_id=4, encounter_object=2000255),
        row(62, "Sastasha — Denn the Orcatoothed", "boss", SASTASHA, 15, items=(WEST, SASTASHA),
            checks=(BASE_ID + 61,), duty_id=4, final_boss=True),
    ]
    if route.capital != "Limsa Lominsa":
        rows = [check for check in rows if check["id"] != BASE_ID + 1]
    if prototype and route.job != "MRD":
        rows = [check for check in rows if check["id"] not in (BASE_ID + 3, JOB_QUEST)]
    rows.extend(overworld_checks(row, route, vishap, prototype, company))
    if not prototype:
        rows.extend(fate_checks(BASE_ID, fates, route.job))
    previous = GOAL
    for offset, name, duty_id, instance_id, level, entrance, bosses in dungeons:
        if duty_id == 15:
            rows.append(row(195, "Cape Westwind ? Rhitahtyn sas Arvina", "quest", "Western Thanalan",
                            49, checks=(previous,), quest_id=70057))
            previous = CAPE_WESTWIND
        rows.append(row(offset, f"Unlock {name} in Duty Finder", "duty_access", entrance, level,
                        checks=(previous,), duty_id=duty_id, instance_id=instance_id))
        previous = BASE_ID + offset
        for index, (boss, enemies) in enumerate(bosses, 1):
            rows.append(row(offset + index, f"{name} — {boss}", "boss", name, level, items=(name,),
                            checks=(previous,), duty_id=duty_id, enemies=enemies, final_boss=not enemies,
                            successor_enemy=710 if duty_id == 92 and boss == "Atomos" else 0))
            previous = BASE_ID + offset + index
    if vishap:
        # The old Duty Finder trial was replaced by the solo battle in this reissued quest.
        rows.append(row(190, "The Steps of Faith — Vishap", "quest", "Coerthas Central Highlands", 50,
                        checks=(previous,), quest_id=70127))
    selected = tuple(optional_duty_rows(optional_duties))
    final_bosses = {check["duty_id"]: check["id"] for check in rows if check.get("final_boss")}
    final_bosses.update({duty: BASE_ID + offset + len(bosses)
                         for offset, _, duty, _, _, _, bosses, _ in selected})
    for offset, name, duty, instance, level, zone, bosses, prerequisite in selected:
        while prerequisite in OPTIONAL_DUTIES and prerequisite not in final_bosses:
            prerequisite = OPTIONAL_DUTIES[prerequisite][2]
        checks = [final_bosses[prerequisite]] if prerequisite in final_bosses else []
        if duty not in LEVELING_DUNGEONS:
            checks.append(quest_check_id(70058))  # The Ultimate Weapon turn-in.
        elif zone not in route.open_regions:
            checks.append(quest_check_id(route.envoy))
        rows.append(row(offset, f"Unlock {name} in Duty Finder", "duty_access", zone, level,
                        checks=checks, duty_id=duty, instance_id=instance))
        for index, (boss, enemies) in enumerate(bosses, 1):
            rows.append(row(offset + index, f"{name} — {boss}", "boss", name, level, items=(name,),
                            checks=(BASE_ID + offset + index - 1,), duty_id=duty, enemies=enemies,
                            final_boss=index == len(bosses), duty_clear_proves_boss=duty < 56))
    if heavensward:
        rows.extend(hw_overworld(row, fates))
    if sb_duties:
        rows.extend(sb_overworld(row, fates, post_sb))
    if shb_duties:
        rows.extend(shb_overworld(row, fates))
    if ew_duties:
        rows.extend(ew_overworld(row, fates))
    if dt_duties:
        rows.extend(dt_overworld(row, fates, post_dt))
    expansion_duties = hw_duties + sb_duties + shb_duties + ew_duties + dt_duties
    if expansion_duties:
        final_bosses.update({duty.id: BASE_ID + duty.offset + len(duty.bosses) for duty in expansion_duties
                             if duty.id not in EW_VARIANT_DUTIES and duty.id != 1066})
        variants = {duty.id: [BASE_ID + duty.offset + index for index in range(2, len(duty.bosses) + 1)]
                    for duty in ew_duties if duty.id in EW_VARIANT_DUTIES}
        variants.update({duty.id: [BASE_ID + duty.offset + index for index in range(3, len(duty.bosses) + 1)]
                         for duty in dt_duties if duty.id == 1066})
        for duty in expansion_duties:
            prerequisites = [quest_check_id(duty.start_quest)]
            if duty.previous_duty in final_bosses:
                prerequisites.append(final_bosses[duty.previous_duty])
            access = row(duty.offset, f"Unlock {duty.title} in Duty Finder", "duty_access", duty.zone,
                         duty.level, checks=prerequisites, duty_id=duty.id, instance_id=duty.instance)
            if (variant := EW_CRITERION_DUTIES.get(duty.id, 1066 if duty.id == 1084 else None)) in variants:
                access["any_checks"] = variants[variant]
            rows.append(access)
            for index, (boss, enemies) in enumerate(duty.bosses, 1):
                multiple_openers = duty.id == 1066
                branching = duty.id in EW_VARIANT_DUTIES or multiple_openers
                previous = min(index - 1, 1) if branching else index - 1
                rows.append(row(duty.offset + index, f"{duty.title} — {boss}", "boss", duty.title,
                                duty.level, items=(duty.title,), checks=(BASE_ID + duty.offset + (0 if multiple_openers else previous),),
                                **({"any_checks": [BASE_ID + duty.offset + opener for opener in (1, 2)]}
                                   if multiple_openers and index > 2 else {}),
                                duty_id=duty.id, enemies=enemies, final_boss=not branching and index == len(duty.bosses),
                                duty_clear_proves_boss=duty.instance < 100 or duty.id in (137, 148)
                                or duty.id in SB_CLEAR_PROVES_EARLIER or duty.id in SHB_CLEAR_PROVES_EARLIER
                                or duty.id in EW_CLEAR_PROVES_EARLIER or duty.id in DT_CLEAR_PROVES_EARLIER))
    return rows
