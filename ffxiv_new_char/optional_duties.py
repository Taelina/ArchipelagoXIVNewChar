"""Optional Duty Finder entries, keyed by ContentFinderCondition row ID."""

# Duty Finder ID: (title, unlock region, earlier duty ID, encounter names and BNpcName IDs).
# A final encounter is credited by the instance completion event. Empty prereqs are
# reserved for leveling dungeons that can be unlocked before Ultima Weapon.
LEVELING_DUNGEONS = {
    5: ("The Aurum Vale", "Western Thanalan", 0,
        (("Locksmith", (1534,)), ("Coincounter", (1533,)), ("Miser's Mistress", ()))),
    7: ("Halatali", "Western Thanalan", 4,
        (("Firemane", (1194,)), ("Thunderclap Guivre", (1196,)), ("Tangata", ()))),
    9: ("The Sunken Temple of Qarn", "Western Thanalan", 0,
        (("Teratotaur", (1567,)), ("Temple Guardian", (1569,)), ("Adjudicator", ()))),
    12: ("Cutter's Cry", "Ul'dah", 0,
         (("Myrmidon Princess", (1585,)), ("Giant Tunnel Worm", (1589,)), ("Chimera", ()))),
    13: ("Dzemael Darkhold", "Coerthas Central Highlands", 0,
         (("All-seeing Eye", (1397,)), ("Taulurd", (1415,)), ("Batraal", ()))),
    10: ("The Wanderer's Palace", "Western Thanalan", 0,
         (("Keeper of Halidom", (1548,)), ("Giant Bavarois", (1549,)), ("Tonberry King", ()))),
}

PATCH_DUNGEONS = {
    14: ("Amdapor Keep", "Western Thanalan", 830,
         (("Psycheflayer", (1689,)), ("Demon Wall", (1694,)), ("Anantaboga", ()))),
    17: ("Pharos Sirius", "Western La Noscea", 830,
         (("Symond the Unsinkable", (2259,)), ("Zu", (2261,)), ("Tyrant", (2264,)), ("Siren", ()))),
    18: ("Copperbell Mines (Hard)", "Mor Dhona", 830,
         (("Hecatoncheir Mastermind", (2282,)), ("Gogmagolem", (2285,)), ("Ouranos", ()))),
    19: ("Haukke Manor (Hard)", "Mor Dhona", 830,
         (("Manor Jester", (426,)), ("Ash", (2341,)), ("Halicarnassus", ()))),
    20: ("Brayflox's Longstop (Hard)", "Mor Dhona", 830,
         (("Illuminati Commander", (2548,)), ("Magitek Vangob G-III", (2549,)), ("Gobmachine G-VI", ()))),
    21: ("Halatali (Hard)", "Mor Dhona", 830,
         (("Pyracmon", (2597,)), ("Catoblepas", (2598,)), ("Mumuepo the Beholden and Narasimha", ()))),
    22: ("The Lost City of Amdapor", "Gridania", 830,
         (("Decaying Gourmand", (2556,)), ("Arioch", (2560,)), ("Diabolos", ()))),
    23: ("Hullbreaker Isle", "Mor Dhona", 830,
         (("Sasquatch", (2901,)), ("Sjoorm", (2903,)), ("Kraken", ()))),
    24: ("The Tam-Tara Deepcroft (Hard)", "Ul'dah", 830,
         (("Liavinne", (2852,)), ("Spare Body", (2855,)), ("Avere Bravearm", ()))),
    25: ("The Stone Vigil (Hard)", "Mor Dhona", 830,
         (("Gorynich", (2778,)), ("Cuca Fera", (2775,)), ("Giruveganaus", ()))),
    26: ("The Sunken Temple of Qarn (Hard)", "Mor Dhona", 830,
         (("Damaged Adjudicator", (3065,)), ("Sabotender Emperatriz", (3071,)),
          ("Vicegerent to the Warden", ()))),
    28: ("Sastasha (Hard)", "Mor Dhona", 830,
         (("Karlabos", (3014,)), ("Captain Madison", (3015,)), ("Kraken", ()))),
    29: ("Amdapor Keep (Hard)", "Mor Dhona", 14,
         (("Anchag", (3272,)), ("Boogyman", (3275,)), ("Ferdiad", ()))),
    30: ("The Wanderer's Palace (Hard)", "Mor Dhona", 10,
         (("Frumious Koheel Ja", (3091,)), ("Slithy Zolool Ja", (3093,)), ("Manxome Molaa Ja Ja", ()))),
}

OPTIONAL_TRIALS = {
    63: ("The Bowl of Embers (Extreme)", "Western Thanalan", 64, (("Ifrit", ()),)),
    64: ("The Navel (Extreme)", "Western Thanalan", 65, (("Titan", ()),)),
    65: ("The Howling Eye (Extreme)", "Western Thanalan", 60, (("Garuda", ()),)),
    67: ("Thornmarch (Extreme)", "The Waking Sands", 66, (("Good King Moggle Mog XII", ()),)),
    68: ("The Minstrel's Ballad: Ultima's Bane", "Mor Dhona", 830, (("Ultima Weapon", ()),)),
    73: ("The Whorleater (Extreme)", "The Waking Sands", 72, (("Leviathan", ()),)),
    74: ("A Relic Reborn: The Chimera", "Coerthas Central Highlands", 830, (("Dhorme Chimera", ()),)),
    75: ("A Relic Reborn: The Hydra", "Eastern Thanalan", 74, (("Hydra", ()),)),
    76: ("Battle on the Big Bridge", "Eastern Thanalan", 830, (("Gilgamesh", ()),)),
    78: ("The Striking Tree (Extreme)", "East Shroud", 77, (("Ramuh", ()),)),
    80: ("Akh Afah Amphitheatre (Extreme)", "Coerthas Central Highlands", 79, (("Shiva", ()),)),
    81: ("The Dragon's Neck", "Ul'dah", 76, (("Ultros and Typhon", ()),)),
    82: ("Urth's Fount", "Gridania", 830, (("Odin", ()),)),
    85: ("Battle in the Big Keep", "Mor Dhona", 81, (("Enkidu", (3304,)), ("Gilgamesh", ()))),
}

_COILS = (
    (93, "The Binding Coil of Bahamut", 60, (
        (("ADS", (1459,)), ("Caduceus", ())), (("ADS", ()),),
        (("Ragnarok Shaft traversal", ()),), (("Clockwork gauntlet", ()),), (("Twintania", ()),))),
    (98, "The Second Coil of Bahamut", 97, (
        (("Rafflesia", ()),), (("Melusine", ()),), (("The Avatar", ()),), (("Nael deus Darnus", ()),))),
    (103, "The Second Coil of Bahamut (Savage)", 101, (
        (("Rafflesia", ()),), (("Melusine", ()),), (("The Avatar", ()),), (("Nael deus Darnus", ()),))),
    (107, "The Final Coil of Bahamut", 101, (
        (("Imdugud", ()),), (("Kaliya", ()),), (("Phoenix", ()),), (("Bahamut Prime", ()),))),
)
OPTIONAL_RAIDS = {
    first + index: (f"{title} - Turn {index + 1}", "Mor Dhona" if first == 103 else "The Waking Sands",
                    first + index - 1 if index else prerequisite, encounters)
    for first, title, prerequisite, turns in _COILS
    for index, encounters in enumerate(turns)
}

OPTIONAL_DUTIES = LEVELING_DUNGEONS | PATCH_DUNGEONS | OPTIONAL_TRIALS | OPTIONAL_RAIDS
OPTIONAL_DUTY_NAMES = {row[0]: duty for duty, row in OPTIONAL_DUTIES.items()}
OPTIONAL_PRESETS = {
    "none": (),
    "dungeons": (*LEVELING_DUNGEONS, *PATCH_DUNGEONS),
    "trials": OPTIONAL_TRIALS,
    "raids": OPTIONAL_RAIDS,
    "all": OPTIONAL_DUTIES,
}


def optional_duty_rows(selected):
    for duty, (title, zone, prerequisite, bosses) in OPTIONAL_DUTIES.items():
        if duty not in selected:
            continue
        instance = duty if duty < 56 else duty + (19945 if duty < 92 else 29909)
        level = {5: 47, 7: 20, 9: 35, 12: 38, 13: 44}.get(duty, 50)
        yield 0x7000 + duty * 8, title, duty, instance, level, zone, bosses, prerequisite
