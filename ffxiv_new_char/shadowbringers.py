"""Shadowbringers duty and overworld checks."""

from .heavensward import Duty
from .quest_catalog import quest_check_id


SHB_ENTRY = 68815
SHB_TURN_IN = 69190
LUNAR_IFRIT_QUEST = 69602
HADES_DUTY = 687
SHB_JOB_START = {"GNB": 60, "DNC": 60}
SHB_JOB_UNLOCK_QUEST = {"GNB": 68797, "DNC": 68785}

SHB_SOURCES = {
    "The Crystarium": "The Rising Stones",
    "The Ocular": "The Crystarium",
    "Lakeland": "The Crystarium",
    "Kholusia": "The Crystarium",
    "Eulmore": "Kholusia",
    "Amh Araeng": "The Crystarium",
    "Il Mheg": "Lakeland",
    "The Rak'tika Greatwood": "Lakeland",
    "The Tempest": "The Crystarium",
    "The Empty": "Amh Araeng",
    "Command Room": "Limsa Lominsa",
    "Lotus Stand": "Gridania",
}

SHB_FIELD_ZONES = {
    "Lakeland": (813, 68816, 70),
    "Kholusia": (814, 68818, 70),
    "Amh Araeng": (815, 68827, 70),
    "Il Mheg": (816, 68841, 72),
    "The Rak'tika Greatwood": (817, 68860, 74),
    "The Tempest": (818, 69183, 79),
}

SHB_AETHERYTES = (
    (132, 813, "Lakeland", "Fort Jobb", 68816),
    (133, 819, "The Crystarium", "The Crystarium", SHB_ENTRY),
    (134, 820, "Eulmore", "Eulmore", 68822),
    (136, 813, "Lakeland", "The Ostall Imperative", 68840),
    (137, 814, "Kholusia", "Stilltide", 68818),
    (138, 814, "Kholusia", "Wright", 68820),
    (139, 814, "Kholusia", "Tomra", 69172),
    (140, 815, "Amh Araeng", "Mord Souq", 68827),
    (141, 815, "Amh Araeng", "Twine", 69146),
    (142, 817, "The Rak'tika Greatwood", "Slitherbough", 68860),
    (143, 817, "The Rak'tika Greatwood", "Fanow", 68869),
    (144, 816, "Il Mheg", "Lydha Lran", 68841),
    (145, 816, "Il Mheg", "Pla Enni", 68848),
    (146, 816, "Il Mheg", "Wolekdorf", 68853),
    (147, 818, "The Tempest", "The Ondo Cups", 69183),
    (148, 818, "The Tempest", "The Macarenses Angle", 69188),
    (161, 815, "Amh Araeng", "The Inn at Journey's Head", 68835),
)

SHB_STORY_DUTIES = (
    Duty(676, "Holminster Switch", 72, 71, "The Ocular",
         (("Forgiven Dissonance", (8299,)), ("Tesleen, the Forgiven", (8300,)), ("Philia", ())), 68835),
    Duty(649, "Dohn Mheg", 65, 73, "Il Mheg",
         (("Aenc Thon, Lord of the Lingering Gaze", (8141,)), ("Griaule", (8143,)),
          ("Aenc Thon, Lord of the Lengthsome Gait", ())), 68847),
    Duty(657, "The Dancing Plague", 20062, 73, "Il Mheg", (("Titania", ()),), 68855),
    Duty(651, "The Qitana Ravel", 66, 75, "The Rak'tika Greatwood",
         (("Lozatl", (8231,)), ("Batsquatch", (8232,)), ("Eros", ())), 68875),
    Duty(656, "Malikah's Well", 69, 77, "Amh Araeng",
         (("Greater Armadillo", (8252,)), ("Amphibious Talos", (8250,)), ("Storge", ())), 69156),
    Duty(659, "Mt. Gulg", 70, 79, "Kholusia",
         (("Forgiven Cruelty", (8260,)), ("Forgiven Whimsy", (8261,)), ("Forgiven Obscenity", ())), 69178),
    Duty(666, "The Crown of the Immaculate", 20064, 79, "Kholusia", (("Innocence", ()),), 69178, 659),
    Duty(652, "Amaurot", 67, 80, "The Tempest",
         (("The First Beast", (8201,)), ("Terminus Bellwether", (8202,)), ("Therion", ())), 69189),
    Duty(HADES_DUTY, "The Dying Gasp", 20066, 80, "The Tempest", (("Hades", ()),), 69189, 652),
)

SHB_PATCH_STORY_DUTIES = (
    Duty(692, "The Grand Cosmos", 73, 80, "The Ocular",
         (("Seeker of Solitude", (9041,)), ("Leannan Sith", (9044,)), ("Lugus", ())), 69209),
    Duty(714, "Anamnesis Anyder", 74, 80, "The Tempest",
         (("Unknown", (9260, 9261)), ("Kyklops", (9263,)), ("Rukshs Dheem", ())), 69304),
    Duty(737, "The Heroes' Gauntlet", 75, 80, "Kholusia",
         (("Spectral Thief", (9505,)), ("Spectral Necromancer", (9508,)), ("Spectral Berserker", ())), 69312),
    Duty(738, "The Seat of Sacrifice", 20071, 80, "The Crystarium",
         (("Warrior of Light", ()),), 69313),
    Duty(746, "Matoya's Relict", 76, 80, "The Dravanian Hinterlands",
         (("Mudman", (9735,)), ("Nixie", (9738,)), ("Mother Porxie", ())), 69546),
    Duty(777, "Paglth'an", 77, 80, "Southern Thanalan",
         (("Amhuluk", (10075,)), ("Magitek Core", (10076,)), ("Lunar Bahamut", ())), 69597),
)

SHB_OPTIONAL_DUNGEONS = (
    Duty(655, "The Twinning", 68, 80, "The Crystarium",
         (("Alpha Zaghnal", (8162,)), ("Mithridates", (8165,)), ("The Tycoon", ())), SHB_TURN_IN),
    Duty(661, "Akadaemia Anyder", 71, 80, "Eulmore",
         (("Cladoselache and Doliodus", (8235, 8236)), ("Marquis Morbol", (8272,)),
          ("Quetzalcoatl", ())), SHB_TURN_IN),
)

SHB_OPTIONAL_TRIALS = (
    Duty(658, "The Dancing Plague (Extreme)", 20063, 80, "The Crystarium", (("Titania", ()),), SHB_TURN_IN, 657),
    Duty(667, "The Crown of the Immaculate (Extreme)", 20065, 80, "The Crystarium",
         (("Innocence", ()),), SHB_TURN_IN, 666),
    Duty(693, "The Minstrel's Ballad: Hades's Elegy", 20067, 80, "The Crystarium",
         (("Hades", ()),), SHB_TURN_IN, HADES_DUTY),
    Duty(717, "Cinder Drift", 20068, 80, "The Lochs", (("Ruby Weapon", ()),), 69297),
    Duty(718, "Cinder Drift (Extreme)", 20069, 80, "The Lochs", (("Ruby Weapon", ()),), 69297, 717),
    Duty(725, "Memoria Misera (Extreme)", 20070, 80, "Rhalgr's Reach", (("Varis yae Galvus", ()),), SHB_TURN_IN, 636),
    Duty(739, "The Seat of Sacrifice (Extreme)", 20072, 80, "The Crystarium",
         (("Warrior of Light", ()),), 69314, 738),
    Duty(762, "Castrum Marinum", 20073, 80, "The Lochs", (("Emerald Weapon", ()),), 69306, 717),
    Duty(763, "Castrum Marinum (Extreme)", 20074, 80, "The Lochs", (("Emerald Weapon", ()),), 69306, 762),
    Duty(781, "The Cloud Deck", 20075, 80, "The Lochs", (("Diamond Weapon", ()),), 69552, 762),
    Duty(782, "The Cloud Deck (Extreme)", 20076, 80, "The Lochs", (("Diamond Weapon", ()),), 69552, 781),
)

# Normal and Savage floors share their encounter names except for the final Savage phase.
_EDEN = (
    ("Eden's Gate", (653, 684, 682, 689), (654, 685, 683, 690), (30078, 30082, 30080, 30084),
     ("Resurrection", "Descent", "Inundation", "Sepulture"), ("Eden Prime", "Voidwalker", "Leviathan", "Titan"),
     SHB_TURN_IN, 0, ()),
    ("Eden's Verse", (715, 719, 726, 728), (716, 720, 727, 729), (30088, 30090, 30092, 30094),
     ("Fulmination", "Furor", "Iconoclasm", "Refulgence"), ("Ramuh", "Garuda and Ifrit", "The Idol of Darkness", "Shiva"),
     SHB_TURN_IN, 689, (("Shiva", ()),)),
    ("Eden's Promise", (749, 747, 751, 758), (750, 748, 752, 759), (30097, 30099, 30101, 30103),
     ("Umbra", "Litany", "Anamorphosis", "Eternity"), ("Cloud of Darkness", "Shadowkeeper", "Fatebreaker", "Eden's Promise"),
     69318, 728, (("Eden's Promise", (9813,)), ("Oracle of Darkness", ()))),
)

SHB_OPTIONAL_RAIDS = (
    Duty(700, "The Copied Factory", 30087, 80, "Kholusia",
         (("Serial-jointed Command Model", (9141,)), ("Hobbes", (9143, 9144, 9145)),
          ("Engels", (9147,)), ("9S-operated Walking Fortress", ())), SHB_TURN_IN),
    Duty(736, "The Puppets' Bunker", 30096, 80, "Kholusia",
         (("813P-operated Aegis Unit", (9642,)), ("Superior Flight Units", (9364, 9617, 9618)),
          ("Heavy Artillery Unit", (9656,)), ("Compound 2P", ())), SHB_TURN_IN, 700),
    Duty(779, "The Tower at Paradigm's Breach", 30105, 80, "Kholusia",
         (("Knave of Hearts", (9955,)), ("Hansel and Gretel", (9988, 9989)),
          ("Red Girl", (9950,)), ("Her Inflorescence", ())), 69318, 736),
    Duty(694, "The Epic of Alexander (Ultimate)", 30086, 80, "The Crystarium",
         (("Living Liquid", (9211,)), ("Brute Justice and Cruise Chaser", (9216, 9218)),
          ("Alexander Prime", (9220,)), ("Perfect Alexander", ())), SHB_TURN_IN, 690),
    *(Duty(ids[index], f"{wing}: {floor}{' (Savage)' if savage else ''}",
           instances[index] + savage, 80, "The Empty",
           final if savage and index == 3 and final else ((boss, ()),),
           milestone, ids[index - 1] if index else normal[-1] if savage else prior)
      for wing, normal, hard, instances, floors, bosses, milestone, prior, final in _EDEN
      for ids, savage in ((normal, False), (hard, True))
      for index, (floor, boss) in enumerate(zip(floors, bosses, strict=True))),
)

SHB_OPTIONAL_DUTIES = SHB_OPTIONAL_DUNGEONS + SHB_OPTIONAL_TRIALS + SHB_OPTIONAL_RAIDS
SHB_BASE_OPTIONALS = SHB_OPTIONAL_DUNGEONS + SHB_OPTIONAL_TRIALS[:2]
SHB_DUTIES = SHB_STORY_DUTIES + SHB_PATCH_STORY_DUTIES + SHB_OPTIONAL_DUTIES
SHB_CLEAR_PROVES_EARLIER = {694, 700, 736, 759, 779}


def shb_overworld(row, fate_count):
    for crystal, territory, zone, label, quest in SHB_AETHERYTES:
        yield row(0x4100 + crystal, f"{label} Aetheryte", "attunement", zone, 70,
                  checks=(quest_check_id(quest),), aetheryte_id=crystal, territory_id=territory)
    for index, (zone, (territory, quest, level)) in enumerate(SHB_FIELD_ZONES.items()):
        for number in range(1, fate_count + 1):
            yield row(0x5500 + index * 20 + number, f"{zone} FATE {number}", "fate", zone, level,
                      checks=(quest_check_id(quest),), territory_id=territory)
