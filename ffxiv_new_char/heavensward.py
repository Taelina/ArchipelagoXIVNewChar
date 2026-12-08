"""Heavensward Duty Finder entries and overworld checks."""

from dataclasses import dataclass

from .quest_catalog import quest_check_id


ISHGARD_ENTRY = 67116
HEAVENSWARD_TURN_IN = 67205
GRYNEWAHT_QUEST = 67894
THORDAN_DUTY = 90
HW_JOB_START = {"DRK": 30, "MCH": 30, "AST": 30}
HW_JOB_UNLOCK_QUEST = {"DRK": 67589, "MCH": 67232, "AST": 67548}

HW_SOURCES = {
    "Ishgard": "Coerthas Central Highlands",
    "Fortemps Manor": "Ishgard",
    "Coerthas Western Highlands": "Ishgard",
    "The Sea of Clouds": "Ishgard",
    "The Dravanian Forelands": "Coerthas Western Highlands",
    "The Churning Mists": "The Dravanian Forelands",
    "The Dravanian Hinterlands": "The Dravanian Forelands",
    "Idyllshire": "The Dravanian Hinterlands",
    "Matoya's Cave": "The Dravanian Hinterlands",
    "Azys Lla": "Ishgard",
}

# For repeatable activities, use the MSQ checkpoint preceding the first native visit.
HW_FIELD_ZONES = {
    "Coerthas Western Highlands": (397, 67119, 50),
    "The Sea of Clouds": (401, 67127, 50),
    "The Dravanian Forelands": (398, 67145, 52),
    "The Churning Mists": (400, 67153, 54),
    "The Dravanian Hinterlands": (399, 67190, 58),
    "Azys Lla": (402, 67199, 59),
}
HW_AETHERYTES = (
    (70, 418, "Ishgard", "Foundation"),
    (71, 397, "Coerthas Western Highlands", "Falcon's Nest"),
    (72, 401, "The Sea of Clouds", "Camp Cloudtop"),
    (73, 401, "The Sea of Clouds", "Ok' Zundu"),
    (74, 402, "Azys Lla", "Helix"),
    (75, 478, "Idyllshire", "Idyllshire"),
    (76, 398, "The Dravanian Forelands", "Tailfeather"),
    (77, 398, "The Dravanian Forelands", "Anyx Trine"),
    (78, 400, "The Churning Mists", "Moghome"),
    (79, 400, "The Churning Mists", "Zenith"),
)


@dataclass(frozen=True)
class Duty:
    id: int
    title: str
    instance: int
    level: int
    zone: str
    bosses: tuple
    start_quest: int
    previous_duty: int = 0

    @property
    def offset(self):
        return 0xA000 + self.id * 16


# The leading native quest is the last MSQ milestone before registration is possible.
HW_STORY_DUTIES = (
    Duty(86, "Thok ast Thok (Hard)", 20031, 53, "The Dravanian Forelands",
         (("Ravana", ()),), 67151),
    Duty(37, "Sohm Al", 37, 53, "The Dravanian Forelands",
         (("Raskovnik", (3791,)), ("Myath", (3793,)), ("Tioman", ())), 67152),
    Duty(39, "The Aery", 39, 55, "Ishgard",
         (("Rangda", (3452,)), ("Gyascutus", (3455,)), ("Nidhogg", ())), 67169),
    Duty(34, "The Vault", 34, 57, "Ishgard",
         (("Ser Adelphel", (3634,)), ("Ser Grinnaux", (3639,)), ("Ser Charibert", ())), 67175),
    Duty(88, "The Limitless Blue (Hard)", 20033, 57, "The Sea of Clouds",
         (("Bismarck", ()),), 67182),
    Duty(31, "The Great Gubal Library", 31, 59, "Matoya's Cave",
         (("Demon Tome", (3923,)), ("Byblos", (3925,)), ("The Everliving Bibliotaph", ())), 67195),
    Duty(38, "The Aetherochemical Research Facility", 38, 60, "Azys Lla",
         (("Regula van Hydrus", (3818,)), ("Harmachis", (3821,)),
          ("Lahabrea and Igeyorhm", (2143, 3822)), ("Ascian Prime", ())), 67204),
    Duty(90, "The Singularity Reactor", 20035, 60, "Azys Lla", (("King Thordan", ()),), 67204, 38),
)
HW_PATCH_STORY_DUTIES = (
    Duty(141, "The Antitower", 43, 60, "The Rising Stones",
         (("Zuro Roggo", (4805,)), ("Ziggy", (4808,)), ("Calcabrina", ())), 67767),
    Duty(171, "Sohr Khai", 44, 60, "The Dravanian Forelands",
         (("Chieftain Moglin", (4943,)), ("Poqhiraj", (4952,)), ("Hraesvelgr", ())), 67779),
    Duty(169, "The Final Steps of Faith", 20039, 60, "The Churning Mists", (("Nidhogg", ()),), 67780),
    Duty(182, "Xelphatol", 46, 60, "Fortemps Manor",
         (("Nuzal Hueloc", (5265,)), ("Dotoli Ciloc", (5269,)), ("Tozol Huatotl", ())), 67877),
    Duty(219, "Baelsar's Wall", 48, 60, "Mor Dhona",
         (("Magitek Predator", (5560,)), ("Armored Weapon", (5562,)), ("The Griffin", ())), 67889),
)

HW_DUSK_VIGIL = Duty(36, "The Dusk Vigil", 36, 51, "Coerthas Western Highlands",
                     (("Towering Oliphant", (3405,)), ("Ser Yuhelmeric", (3406,)), ("Opinicus", ())), 67142)
HW_OPTIONAL_DUNGEONS = (
    HW_DUSK_VIGIL,
    Duty(33, "Neverreap", 33, 60, "The Sea of Clouds",
         (("Nunyenunc", (3726,)), ("Canu Vanu", (3734,)), ("Waukkeon", ())), 67205),
    Duty(35, "The Fractal Continuum", 35, 60, "Ishgard",
         (("Phantom Ray", (3428,)), ("Minotaur", (3429,)), ("The Curator", ())), 67205),
    Duty(40, "Pharos Sirius (Hard)", 40, 60, "Limsa Lominsa",
         (("Ghrah Luminary", (4567,)), ("8th Order Patriarch Be Gu", (4571,)), ("Progenitrix", ())), 67205, 17),
    Duty(41, "Saint Mocianne's Arboretum", 41, 60, "The Dravanian Hinterlands",
         (("Rose Garden", (4653,)), ("Queen Hawk", (4656,)), ("Belladonna", ())), 67205),
    Duty(140, "The Lost City of Amdapor (Hard)", 42, 60, "Gridania",
         (("Achamoth", (4744,)), ("Winged Lion", (4745,)), ("Kuribu", ())), 67205, 22),
    Duty(172, "Hullbreaker Isle (Hard)", 45, 60, "Limsa Lominsa",
         (("Sanguine Sirens", (4907, 4908, 4909)), ("Ymir", (4911,)), ("Grand Storm Marshal Slafyrsyn", ())),
         67205, 23),
    Duty(196, "The Great Gubal Library (Hard)", 47, 60, "Idyllshire",
         (("Demon of the Tome", (5216,)), ("Liquid Flame", (5218,)), ("Strix", ())), 67205, 31),
    Duty(221, "Sohm Al (Hard)", 49, 60, "Idyllshire",
         (("The Leightonward", (5529,)), ("Gowrow", (5530,)), ("Lava Scorpion", ())), 67205, 37),
)
HW_OPTIONAL_TRIALS = (
    Duty(87, "Thok ast Thok (Extreme)", 20032, 60, "The Rising Stones", (("Ravana", ()),), 67205, 86),
    Duty(89, "The Limitless Blue (Extreme)", 20034, 60, "The Rising Stones", (("Bismarck", ()),), 67205, 88),
    Duty(91, "The Minstrel's Ballad: Thordan's Reign", 20036, 60, "Mor Dhona", (("King Thordan", ()),), 67205, 90),
    Duty(134, "Containment Bay S1T7", 20037, 60, "The Rising Stones", (("Sephirot", ()),), 67699),
    Duty(135, "Containment Bay S1T7 (Extreme)", 20038, 60, "The Rising Stones", (("Sephirot", ()),), 67699, 134),
    Duty(170, "The Minstrel's Ballad: Nidhogg's Rage", 20040, 60, "Mor Dhona", (("Nidhogg", ()),), 67783, 169),
    Duty(183, "Containment Bay P1T6", 20041, 60, "The Rising Stones", (("Sophia", ()),), 67699, 134),
    Duty(184, "Containment Bay P1T6 (Extreme)", 20042, 60, "The Rising Stones", (("Sophia", ()),), 67699, 183),
    Duty(223, "Containment Bay Z1T9", 20043, 60, "The Rising Stones", (("Zurvan", ()),), 67699, 183),
    Duty(224, "Containment Bay Z1T9 (Extreme)", 20044, 60, "The Rising Stones", (("Zurvan", ()),), 67699, 223),
)

_ALEXANDER = (
    (112, 30021, 116, 30025, "Father", 0, (
        ("Fist", "Oppressor"), ("Cuff", "Gobwalker gauntlet"),
        ("Arm", "Living Liquid"), ("Burden", "The Manipulator"))),
    (136, 30030, 147, 30034, "Son", 115, (
        ("Fist", "Ratfinx Twinkledinks"), ("Cuff", "Vortexer"),
        ("Arm", "Quickthinx Allthoughts"), ("Burden", "Brute Justice"))),
    (186, 30039, 190, 30043, "Creator", 139, (
        ("Eyes", "Refurbisher 0"), ("Breath", "Lamebrix Strikebocks"),
        ("Heart", "Cruise Chaser"), ("Soul", "Alexander Prime"))),
)
_CUFF_OF_THE_SON = (("Blaster", (4699,)), ("Brawler", (4703,)),
                    ("Swindler", (4705,)), ("Vortexer", ()))
HW_OPTIONAL_RAIDS = (
    Duty(120, "The Void Ark", 30029, 60, "The Sea of Clouds",
         (("Cetus", (4613,)), ("Irminsul and Sawtooth", (4623, 4624)), ("Cuchulainn", (4626,)),
          ("Echidna", ())), 67205),
    Duty(168, "The Weeping City of Mhach", 30038, 60, "The Sea of Clouds",
         (("Arachne Eve", (4871,)), ("Forgall", (4878,)), ("Ozma", (4896,)), ("Calofisteri", ())), 67205, 120),
    Duty(220, "Dun Scaith", 30047, 60, "The Sea of Clouds",
         (("Deathgaze Hollow", (5507,)), ("Ferdiad Hollow", (5509,)), ("Scathach", (5515,)),
          ("Diabolos Hollow", ())), 67205, 168),
    *(Duty(first + index, f"Alexander - The {turn} of the {wing}{suffix}", instance + index, 60,
           "Mor Dhona" if suffix else "The Dravanian Hinterlands",
           _CUFF_OF_THE_SON if first + index in (137, 148) else ((boss, ()),), 67205,
           first + index - 1 if index else previous)
      for normal, norm_instance, savage, sav_instance, wing, prior, turns in _ALEXANDER
      for first, instance, suffix, previous in ((normal, norm_instance, "", prior),
                                                (savage, sav_instance, " (Savage)", normal + 3))
      for index, (turn, boss) in enumerate(turns)),
)
HW_OPTIONAL_DUTIES = HW_OPTIONAL_DUNGEONS + HW_OPTIONAL_TRIALS + HW_OPTIONAL_RAIDS
HW_DUTIES = HW_STORY_DUTIES + HW_PATCH_STORY_DUTIES + HW_OPTIONAL_DUTIES


def hw_overworld(row, fate_count):
    for crystal, territory, zone, label in HW_AETHERYTES:
        _, quest, level = HW_FIELD_ZONES.get(zone, (territory, 67192 if zone == "Idyllshire" else ISHGARD_ENTRY, 50))
        yield row(0x4100 + crystal, f"{label} Aetheryte", "attunement", zone, level,
                  checks=(quest_check_id(quest),), aetheryte_id=crystal, territory_id=territory)
    for index, (zone, (territory, quest, level)) in enumerate(HW_FIELD_ZONES.items()):
        for number in range(1, fate_count + 1):
            yield row(0x5300 + index * 20 + number, f"{zone} FATE {number}", "fate", zone, level,
                      checks=(quest_check_id(quest),), territory_id=territory)
