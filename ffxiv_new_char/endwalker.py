"""Endwalker duty encounters, starting checkpoints, and overworld checks."""

from .heavensward import Duty
from .quest_catalog import quest_check_id


EW_ENTRY = 69893
ZENOS_QUEST = 70000
COLIBRI_QUEST = 70288
EW_JOB_START = {"SGE": 70, "RPR": 70}
EW_JOB_UNLOCK_QUEST = {"SGE": 69603, "RPR": 69609}

EW_SOURCES = {
    "Old Sharlayan": "The Rising Stones",
    "Empyreum": "Ishgard",
    "Labyrinthos": "Old Sharlayan",
    "Thavnair": "Old Sharlayan",
    "Radz-at-Han": "Thavnair",
    "Garlemald": "The Lochs",
    "The Nethergate": "Garlemald",
    "Mare Lamentorum": "The Nethergate",
    "Elpis": "The Crystarium",
    "Ultima Thule": "Old Sharlayan",
    "Weaver's Warding": "Radz-at-Han",
    "Hydromantic Terraces": "Radz-at-Han",
    "Carcere IV": "Hydromantic Terraces",
    "Troia Keep": "Carcere IV",
    "Zero's Domain": "Troia Keep",
    "Estinien's Chambers": "Radz-at-Han",
    "The Red Moon": "Mare Lamentorum",
}

EW_FIELD_ZONES = {
    "Labyrinthos": (956, 69897, 80),
    "Thavnair": (957, 69904, 80),
    "Garlemald": (958, 69919, 82),
    "Mare Lamentorum": (959, 69932, 83),
    "Elpis": (961, 69956, 86),
    "Ultima Thule": (960, 69988, 89),
}

EW_AETHERYTES = (
    (166, 956, "Labyrinthos", "The Archeion", 69897),
    (167, 956, "Labyrinthos", "Sharlayan Hamlet", 69977),
    (168, 956, "Labyrinthos", "Aporia", 69979),
    (169, 957, "Thavnair", "Yedlihmad", 69904),
    (170, 957, "Thavnair", "The Great Work", 69907),
    (171, 957, "Thavnair", "Palaka's Stand", 69950),
    (172, 958, "Garlemald", "Camp Broken Glass", 69923),
    (173, 958, "Garlemald", "Tertium", 69925),
    (174, 959, "Mare Lamentorum", "Sinus Lacrimarum", 69932),
    (175, 959, "Mare Lamentorum", "Bestways Burrow", 69936),
    (176, 961, "Elpis", "Anagnorisis", 69956),
    (177, 961, "Elpis", "The Twelve Wonders", 69964),
    (178, 961, "Elpis", "Poieten Oikos", 69969),
    (179, 960, "Ultima Thule", "Reah Tahra", 69988),
    (180, 960, "Ultima Thule", "Abode of the Ea", 69992),
    (181, 960, "Ultima Thule", "Base Omicron", 69993),
    (182, 962, "Old Sharlayan", "Old Sharlayan", EW_ENTRY),
    (183, 963, "Radz-at-Han", "Radz-at-Han", 69945),
)

EW_STORY_DUTIES = (
    Duty(783, "The Tower of Zot", 78, 81, "Thavnair",
         (("Minduruva", (10256,)), ("Sanduruva", (10257,)), ("The Magus Sisters", ())), 69912),
    Duty(785, "The Tower of Babil", 80, 83, "Garlemald",
         (("Barnabas", (10279,)), ("Lugae", (10281,)), ("Anima", ())), 69930),
    Duty(802, "The Dark Inside", 20080, 83, "Mare Lamentorum", (("Zodiark", ()),), 69933),
    Duty(789, "Vanaspati", 83, 85, "Thavnair",
         (("Terminus Snatcher", (10717,)), ("Terminus Wrecker", (10718,)), ("Svarbhanu", ())), 69944),
    Duty(787, "Ktisis Hyperboreia", 82, 87, "Elpis",
         (("Lyssa", (10396,)), ("Ladon Lord", (10398,)), ("Hermes", ())), 69972),
    Duty(786, "The Aitiascope", 81, 89, "Labyrinthos",
         (("Livia the Undeterred", (10290,)), ("Rhitahtyn the Unshakable", (10292,)), ("Amon the Undying", ())), 69984),
    Duty(790, "The Mothercrystal", 20077, 89, "Labyrinthos", (("Hydaelyn", ()),), 69984, 786),
    Duty(792, "The Dead Ends", 84, 90, "Ultima Thule",
         (("Caustic Grebuloff", (10313,)), ("Peacekeeper", (10315,)), ("Ra-la", ())), 69999),
    Duty(796, "The Final Day", 20079, 90, "Ultima Thule", (("Endsinger", ()),), 69999, 792),
)

EW_PATCH_STORY_DUTIES = (
    Duty(844, "Alzadaal's Legacy", 87, 90, "Thavnair",
         (("Ambujam", (11241,)), ("Armored Chariot", (11239,)), ("Kapikulu", ())), 70064),
    Duty(869, "The Fell Court of Troia", 88, 90, "Radz-at-Han",
         (("Evil Dreamer", (11382,)), ("Beatrice", (11384,)), ("Scarmiglione", ())), 70071),
    Duty(870, "Storm's Crown", 20084, 90, "Zero's Domain", (("Barbariccia", ()),), 70132),
    Duty(896, "Lapis Manalis", 89, 90, "Garlemald",
         (("Albion", (11992,)), ("Galatea Magna", (10308,)), ("Cagnazzo", ())), 70209),
    Duty(886, "Mount Ordeals", 20086, 90, "Thavnair", (("Rubicante", ()),), 70212),
    Duty(822, "The Aetherfont", 90, 90, "Old Sharlayan",
         (("Lyngbakr", (12336,)), ("Arkas", (12337,)), ("Octomammoth", ())), 70271),
    Duty(949, "The Voidcast Dais", 20089, 90, "The Red Moon", (("Golbez", ()),), 70277),
    Duty(823, "The Lunar Subterrane", 91, 90, "The Red Moon",
         (("Dark Elf", (12500,)), ("Damcyan Antlion", (12484,)), ("Durante", ())), 70283),
    Duty(964, "The Abyssal Fracture", 20091, 90, "The Red Moon", (("Zeromus", ()),), 70283, 823),
)

EW_OPTIONAL_TRIALS = (
    Duty(791, "The Minstrel's Ballad: Hydaelyn's Call", 20078, 90, "Old Sharlayan", (("Hydaelyn", ()),), ZENOS_QUEST, 790),
    Duty(803, "The Minstrel's Ballad: Zodiark's Fall", 20081, 90, "Old Sharlayan", (("Zodiark", ()),), ZENOS_QUEST, 802),
    Duty(846, "The Minstrel's Ballad: Endsinger's Aria", 20083, 90, "Old Sharlayan", (("Endsinger", ()),), ZENOS_QUEST, 796),
    Duty(871, "Storm's Crown (Extreme)", 20085, 90, "Old Sharlayan", (("Barbariccia", ()),), 70133, 870),
    Duty(924, "Mount Ordeals (Extreme)", 20087, 90, "Old Sharlayan", (("Rubicante", ()),), 70213, 886),
    Duty(950, "The Voidcast Dais (Extreme)", 20090, 90, "Old Sharlayan", (("Golbez", ()),), 70278, 949),
    Duty(965, "The Abyssal Fracture (Extreme)", 20092, 90, "Old Sharlayan", (("Zeromus", ()),), 70284, 964),
    Duty(944, "The Gilded Araya", 20088, 90, "Thavnair", (("Asura", ()),), ZENOS_QUEST, 595),
)

EW_BASE_DUNGEONS = (
    Duty(784, "The Stigma Dreamscape", 79, 90, "Old Sharlayan",
         (("Proto-Omega", (10401,)), ("Arch-Lambda", (10403,)), ("Stigma-4", ())), ZENOS_QUEST),
    Duty(794, "Smileton", 85, 90, "Old Sharlayan",
         (("Face", (10331,)), ("Frameworker", (10333,)), ("The Big Cheese", ())), ZENOS_QUEST),
)

_VARIANTS = (
    (868, 878, "The Sil'dihn Subterrane", "Another Sil'dihn Subterrane", 36001, 37001, ZENOS_QUEST,
     (("Geryon the Steer", (11442,)), ("Silkie", (11369,)), ("Gladiator of Sil'dih", (11387,)),
      ("Shadowcaster Zeless Gah", (11393,)), ("Thorne Knight", (11419,))), (1, 2, 3)),
    (945, 946, "Mount Rokkon", "Another Mount Rokkon", 36002, 37003, ZENOS_QUEST,
     (("Yozakura the Fleeting", (12325,)), ("Moko the Restless", (12357,)), ("Gorai the Uncaged", (12373,)),
      ("Shishio", (12428,)), ("Enenra", (12393,))), (1, 2, 3)),
    (961, 979, "Aloalo Island", "Another Aloalo Island", 36003, 37005, 70071,
     (("Quaqua", (12527,)), ("Ketuduke", (12605,)), ("Lala", (12639,)),
      ("Statice", (12506,)), ("Loquloqui", (12636,))), (1, 2, 3)),
)

EW_VARIANT_DUTIES = {branch for branch, *_ in _VARIANTS}
EW_CRITERION_DUTIES = {criterion: branch for branch, criterion, *_ in _VARIANTS}
EW_OPTIONAL_DUNGEONS = EW_BASE_DUNGEONS + (
    *(Duty(branch, title, instance, 90, "Old Sharlayan", bosses, milestone)
      for branch, _, title, _, instance, _, milestone, bosses, _ in _VARIANTS),
    *(Duty(criterion + savage, title + (" (Savage)" if savage else ""), instance + savage, 90, "Old Sharlayan",
           tuple(bosses[index] if position < len(order) - 1 else (bosses[index][0], ())
                 for position, index in enumerate(order)), milestone, criterion if savage else 0)
      for _, criterion, _, title, _, instance, milestone, bosses, order in _VARIANTS
      for savage in (False, True)),
)

_PANDEMONIUM = (
    ("Asphodelos", (808, 810, 806, 800), (30111, 30113, 30109, 30107), 0,
     ("Erichthonios", "Hippokampos", "Phoinix", "Hesperos"), (), ZENOS_QUEST),
    ("Abyssos", (872, 880, 876, 883), (30116, 30120, 30118, 30122), 800,
     ("Proto-Carbuncle", "Hegemone", "Agdistis", "Hephaistos"), (11399,), 70071),
    ("Anabaseios", (936, 938, 940, 942), (30126, 30128, 30130, 30132), 883,
     ("Kokytos", "Pandaemonium", "Themis", "Athena"), (12377,), 70214),
)
_CIRCLES = ("First", "Second", "Third", "Fourth", "Fifth", "Sixth",
            "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh", "Twelfth")

EW_OPTIONAL_RAIDS = (
    Duty(866, "Aglaia", 30115, 90, "Old Sharlayan",
         (("Byregot", (11281,)), ("Rhalgr", (11273,)), ("Azeyma", (11277,)), ("Nald'thal", ())), ZENOS_QUEST),
    Duty(911, "Euphrosyne", 30125, 90, "Old Sharlayan",
         (("Nophica", (12065,)), ("Althyk and Nymeia", (12062, 12061)), ("Halone", (12064,)), ("Menphina", ())), 70071, 866),
    Duty(962, "Thaleia", 30134, 90, "Old Sharlayan",
         (("Thaliak", (11298,)), ("Llymlaen", (11299,)), ("Oschon", (11300,)), ("Eulogia", ())), 70279, 911),
    Duty(788, "Dragonsong's Reprise (Ultimate)", 30106, 90, "Old Sharlayan",
         (("Sers Adelphel, Grinnaux, and Charibert", (3634, 3639, 3642)), ("King Thordan", (3632,)),
          ("Nidhogg", (3458,)), ("Eyes of Nidhogg", (11317, 11318)), ("King Thordan (Reprise)", (3632, 3632)),
          ("Nidhogg and Hraesvelgr", (3458, 3458, 4954)), ("Dragon-king Thordan", ())), ZENOS_QUEST, 801),
    Duty(908, "The Omega Protocol (Ultimate)", 30124, 90, "Old Sharlayan",
         (("Omega", (7635,)), ("Omega-M and Omega-F", (12257, 12258)), ("Final Omega", ()),
          ("Omega Reconfigured", ()), ("Run: Dynamis", (12257, 12257, 12258, 12258)),
          ("Alpha Omega", ())), 70071, 884),
    *(Duty(ids[index] + savage, f"{tier}: The {_CIRCLES[tier_index * 4 + index]} Circle"
           + (" (Savage)" if savage else ""), instances[index] + savage, 90, "Labyrinthos",
           ((boss, phases), ("Pallas Athena" if tier_index == 2 else "Hephaistos Transformed", ()))
           if savage and index == 3 and phases else ((boss, ()),),
           milestone, ids[index - 1] + savage if index else ids[-1] if savage else prior)
      for tier_index, (tier, ids, instances, prior, bosses, phases, milestone) in enumerate(_PANDEMONIUM)
      for savage in (False, True)
      for index, boss in enumerate(bosses)),
)

EW_OPTIONAL_DUTIES = EW_OPTIONAL_DUNGEONS + EW_OPTIONAL_TRIALS + EW_OPTIONAL_RAIDS
EW_BASE_OPTIONALS = EW_BASE_DUNGEONS + EW_OPTIONAL_TRIALS[:2]
EW_DUTIES = EW_STORY_DUTIES + EW_PATCH_STORY_DUTIES + EW_OPTIONAL_DUTIES
EW_CLEAR_PROVES_EARLIER = {788, 866, 884, 908, 911, 943, 962, *EW_CRITERION_DUTIES,
                           *(duty + 1 for duty in EW_CRITERION_DUTIES)}


def ew_overworld(row, fate_count):
    for crystal, territory, zone, label, quest in EW_AETHERYTES:
        yield row(0x4100 + crystal, f"{label} Aetheryte", "attunement", zone, 80,
                  checks=(quest_check_id(quest),), aetheryte_id=crystal, territory_id=territory)
    for index, (zone, (territory, quest, level)) in enumerate(EW_FIELD_ZONES.items()):
        for number in range(1, fate_count + 1):
            yield row(0x5600 + index * 20 + number, f"{zone} FATE {number}", "fate", zone, level,
                      checks=(quest_check_id(quest),), territory_id=territory)
