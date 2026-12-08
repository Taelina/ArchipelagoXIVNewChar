"""Stormblood story, optional duties, and overworld check data."""

from .heavensward import Duty
from .quest_catalog import quest_check_id


STORMBLOOD_ENTRY = 67982
STORMBLOOD_TURN_IN = 68089
ELIDIBUS_QUEST = 68721
SHINRYU_DUTY = 239
SB_JOB_START = {"SAM": 50, "RDM": 50, "BLU": 1}
SB_JOB_UNLOCK_QUEST = {"SAM": 68095, "RDM": 68112, "BLU": 68728}
# Blue Mage can be unlocked in Limsa Lominsa as soon as the ARR finale is turned in.
BLUE_MAGE_AVAILABLE_QUEST = 70058

SB_SOURCES = {
    "The Fringes": "The Rising Stones",
    "Rhalgr's Reach": "The Fringes",
    "The Peaks": "Rhalgr's Reach",
    "The Lochs": "The Peaks",
    "Kugane": "Limsa Lominsa",
    "Ruby Bazaar Offices": "Kugane",
    "Shirogane": "Kugane",
    "The Ruby Sea": "Kugane",
    "Yanxia": "The Ruby Sea",
    "The Azim Steppe": "Yanxia",
    "The Doman Enclave": "Yanxia",
    "Kienkan": "The Doman Enclave",
    "Alliance Headquarters": "The Lochs",
    "The Interdimensional Rift": "Rhalgr's Reach",
}
SB_FIELD_ZONES = {
    "The Fringes": (612, 67982, 60),
    "The Peaks": (620, 67991, 60),
    "The Lochs": (621, 68084, 69),
    "The Ruby Sea": (613, 68012, 62),
    "Yanxia": (614, 68027, 64),
    "The Azim Steppe": (622, 68035, 65),
}
SB_AETHERYTES = (
    (98, 612, "The Fringes", "Castrum Oriens", 67982),
    (99, 612, "The Fringes", "The Peering Stones", 68063),
    (100, 620, "The Peaks", "Ala Gannha", 67991),
    (101, 620, "The Peaks", "Ala Ghiri", 68070),
    (102, 621, "The Lochs", "Porta Praetoria", 68084),
    (103, 621, "The Lochs", "The Ala Mhigan Quarter", STORMBLOOD_TURN_IN),
    (104, 635, "Rhalgr's Reach", "Rhalgr's Reach", 67983),
    (105, 613, "The Ruby Sea", "Tamamizu", 68019),
    (106, 613, "The Ruby Sea", "Onokoro", 68012),
    (107, 614, "Yanxia", "Namai", 68027),
    (108, 614, "Yanxia", "The House of the Fierce", 68027),
    (109, 622, "The Azim Steppe", "Reunion", 68035),
    (110, 622, "The Azim Steppe", "The Dawn Throne", 68051),
    (111, 628, "Kugane", "Kugane", 68005),
    (127, 759, "The Doman Enclave", "The Doman Enclave", 68606),
    (128, 622, "The Azim Steppe", "Dhoro Iloh", STORMBLOOD_TURN_IN),
)

SB_STORY_DUTIES = (
    Duty(238, "The Sirensong Sea", 52, 61, "Limsa Lominsa",
         (("Lugat", (6071,)), ("The Governor", (6072,)), ("Lorelei", ())), 68004),
    Duty(243, "The Pool of Tribute", 20046, 63, "The Ruby Sea", (("Susano", ()),), 68024),
    Duty(240, "Bardam's Mettle", 53, 65, "The Azim Steppe",
         (("Garula", (6173,)), ("Bardam's trial", (6177,)), ("Yol", ())), 68042),
    Duty(241, "Doma Castle", 54, 67, "Yanxia",
         (("Magitek Rearguard", (6200,)), ("Magitek Hexadrone", (6203,)), ("Hypertuned Grynewaht", ())), 68059),
    Duty(263, "Emanation", 20048, 67, "The Fringes", (("Lakshmi", ()),), 68067),
    Duty(242, "Castrum Abania", 55, 69, "The Peaks",
         (("Magna Roader", (6263,)), ("Number XXIV", (6267,)), ("Inferno", ())), 68079),
    Duty(247, "Ala Mhigo", 56, 70, "The Lochs",
         (("Magitek Scorpion", (6037,)), ("Aulus mal Asina", (6038,)), ("Zenos yae Galvus", ())), 68088),
    Duty(SHINRYU_DUTY, "The Royal Menagerie", 20045, 70, "The Lochs", (("Shinryu", ()),), 68088, 247),
)
SB_PATCH_STORY_DUTIES = (
    Duty(279, "The Drowned City of Skalla", 58, 70, "The Lochs",
         (("Kelpie", (6907,)), ("The Old One", (6908,)), ("Hrodric Poisontongue", ())), 68499),
    Duty(537, "Castrum Fluminis", 20055, 70, "Kienkan", (("Tsukuyomi", ()),), 68609),
    Duty(585, "The Burn", 63, 70, "Kienkan",
         (("Hedetet", (7667,)), ("Defective Drone", (7669,)), ("Mist Dragon", ())), 68679),
    Duty(611, "The Ghimlyt Dark", 64, 70, "Alliance Headquarters",
         (("Mark III-B Magitek Colossus", (7855,)), ("Prometheus", (7856,)), ("Annia and Julia quo Soranus", ())),
         68718),
)

SB_SHISUI = Duty(235, "Shisui of the Violet Tides", 50, 63, "The Ruby Sea",
                  (("Amikiri", (6237,)), ("Ruby Princess", (6241,)), ("Shisui Yohi", ())), 68019)
SB_OPTIONAL_DUNGEONS = (
    SB_SHISUI,
    Duty(236, "The Temple of the Fist", 51, 70, "Rhalgr's Reach",
         (("Coeurl Sruti and Coeurl Smriti", (6119, 6120)), ("Arbuda", (6118,)), ("Ivon Coeurlfist", ())), 68089),
    Duty(262, "Kugane Castle", 57, 70, "Kugane",
         (("Zuiko-maru", (6085,)), ("Dojun-maru", (6087,)), ("Yojimbo", ())), 68089),
    Duty(284, "Hells' Lid", 59, 70, "The Ruby Sea",
         (("Otake-maru", (6994,)), ("Kamaitachi", (6995,)), ("Genbu", ())), 68089),
    Duty(285, "The Fractal Continuum (Hard)", 60, 70, "Ishgard",
         (("The Ultima Warrior", (7055,)), ("Motherbit", (7056,)), ("The Ultima Beast", ())), 68089, 35),
    Duty(536, "The Swallow's Compass", 61, 70, "The Ruby Sea",
         (("Otengu", (7200,)), ("Daidarabotchi", (7202,)), ("Qitian Dasheng", ())), 68089, 290),
    Duty(584, "Saint Mocianne's Arboretum (Hard)", 62, 70, "Idyllshire",
         (("Nullchu", (7659,)), ("Lakhamu", (7660,)), ("Tokkapchi", ())), 68089, 41),
)
SB_OPTIONAL_TRIALS = (
    Duty(244, "The Pool of Tribute (Extreme)", 20047, 70, "Kugane", (("Susano", ()),), 68089, 243),
    Duty(264, "Emanation (Extreme)", 20049, 70, "Kugane", (("Lakshmi", ()),), 68089, 263),
    Duty(278, "The Minstrel's Ballad: Shinryu's Domain", 20050, 70, "Kugane", (("Shinryu", ()),), 68089, 239),
    Duty(290, "The Jade Stoa", 20051, 70, "The Ruby Sea", (("Byakko", ()),), 68089, 284),
    Duty(291, "The Jade Stoa (Extreme)", 20052, 70, "Kugane", (("Byakko", ()),), 68089, 290),
    Duty(474, "The Great Hunt", 20053, 70, "Kugane", (("Rathalos", ()),), 68089),
    Duty(475, "The Great Hunt (Extreme)", 20054, 70, "Kugane", (("Rathalos", ()),), 68089, 474),
    Duty(538, "The Minstrel's Ballad: Tsukuyomi's Pain", 20056, 70, "Kugane", (("Tsukuyomi", ()),), 68610, 537),
    Duty(595, "Kugane Ohashi", 20059, 70, "Kugane", (("Yojimbo", ()),), 68089),
    Duty(596, "Hells' Kier", 20057, 70, "The Ruby Sea", (("Suzaku", ()),), 68089, 536),
    Duty(597, "Hells' Kier (Extreme)", 20058, 70, "Kugane", (("Suzaku", ()),), 68089, 596),
    Duty(637, "The Wreath of Snakes", 20060, 70, "The Ruby Sea", (("Seiryu", ()),), 68089, 596),
    Duty(638, "The Wreath of Snakes (Extreme)", 20061, 70, "Kugane", (("Seiryu", ()),), 68089, 637),
)

_OMEGA = (
    ("Deltascape", 252, 30049, 256, 30053, 0,
     ("Alte Roite", "Catastrophe", "Halicarnassus", "Exdeath"), (("Exdeath", (6052,)), ("Neo Exdeath", ()))),
    ("Sigmascape", 286, 30059, 292, 30063, 255,
     ("Phantom Train", "Demon Chadarnook", "Guardian", "Kefka"), (("Kefka", (7131,)), ("God Kefka", ()))),
    ("Alphascape", 587, 30069, 591, 30073, 289,
     ("Chaos", "Midgardsormr", "Omega", "Omega-M and Omega-F"),
     (("Omega-M and Omega-F", (7633, 7634)), ("Final Omega", ()))),
)
SB_OPTIONAL_RAIDS = (
    Duty(281, "The Royal City of Rabanastre", 30058, 70, "Kugane",
         (("Mateus, the Corrupt", (6929,)), ("Hashmal, Bringer of Order", (6922,)),
          ("Rofocale", (6941,)), ("Argath Thadalfus", ())), 68089),
    Duty(550, "The Ridorana Lighthouse", 30068, 70, "Kugane",
         (("Famfrit, the Darkening Cloud", (7245,)), ("Belias, the Gigas", (7223,)),
          ("Construct 7", (7237,)), ("Yiazmat", ())), 68089, 281),
    Duty(636, "The Orbonne Monastery", 30077, 70, "Kugane",
         (("Mustadio", (7915,)), ("Agrias", (7916,)), ("The Thunder God", (7917,)),
          ("Ultima, the High Seraph", ())), 68089, 550),
    *(Duty(first + index, f"{wing} V{index + 1}.0{suffix}", instance + index, 70,
           "Kugane" if suffix else "The Interdimensional Rift",
           savage_final if suffix and index == 3 else ((boss, ()),), 68089,
           first + index - 1 if index else previous)
      for wing, normal, norm_instance, savage, sav_instance, prior, turns, savage_final in _OMEGA
      for first, instance, suffix, previous in ((normal, norm_instance, "", prior),
                                                (savage, sav_instance, " (Savage)", normal + 3))
      for index, boss in enumerate(turns)),
    Duty(280, "The Unending Coil of Bahamut (Ultimate)", 30057, 70, "Kugane",
         (("Twintania", (1482,)), ("Nael deus Darnus", (2612,)), ("Bahamut Prime", (3210,)),
          ("Golden Bahamut", ())), 68089, 259),
    Duty(539, "The Weapon's Refrain (Ultimate)", 30067, 70, "Kugane",
         (("Garuda", (1644,)), ("Ifrit", (1185,)), ("Titan", (1801,)), ("Ultima Weapon", ())), 68089, 295),
)
SB_OPTIONAL_DUTIES = SB_OPTIONAL_DUNGEONS + SB_OPTIONAL_TRIALS + SB_OPTIONAL_RAIDS
SB_DUTIES = SB_STORY_DUTIES + SB_PATCH_STORY_DUTIES + SB_OPTIONAL_DUTIES
SB_CLEAR_PROVES_EARLIER = {259, 280, 295, 539, 594}


def sb_overworld(row, fate_count, post_sb):
    for crystal, territory, zone, label, quest in SB_AETHERYTES:
        if not post_sb and crystal in (127, 128):
            continue
        yield row(0x4100 + crystal, f"{label} Aetheryte", "attunement", zone, 60,
                  checks=(quest_check_id(quest),), aetheryte_id=crystal, territory_id=territory)
    for index, (zone, (territory, quest, level)) in enumerate(SB_FIELD_ZONES.items()):
        for number in range(1, fate_count + 1):
            yield row(0x5400 + index * 20 + number, f"{zone} FATE {number}", "fate", zone, level,
                      checks=(quest_check_id(quest),), territory_id=territory)
