"""FFXIV journal rows and the route rules that select playable variants."""

import json
from collections import Counter
from dataclasses import dataclass
from importlib.resources import files

_DATA = json.loads(files(__package__).joinpath("arr_quests.json").read_text(encoding="utf-8"))
ARR_QUESTS = _DATA["quests"]
HW_QUESTS = json.loads(files(__package__).joinpath("hw_quests.json").read_text(encoding="utf-8"))
SB_QUESTS = json.loads(files(__package__).joinpath("sb_quests.json").read_text(encoding="utf-8"))
SHB_QUESTS = json.loads(files(__package__).joinpath("shb_quests.json").read_text(encoding="utf-8"))
EW_QUESTS = json.loads(files(__package__).joinpath("ew_quests.json").read_text(encoding="utf-8"))
DT_QUESTS = json.loads(files(__package__).joinpath("dt_quests.json").read_text(encoding="utf-8"))
QUESTS = ARR_QUESTS + HW_QUESTS + SB_QUESTS + SHB_QUESTS + EW_QUESTS + DT_QUESTS
CANONICAL = {q["id"]: q.get("canonical", q["id"]) for q in QUESTS}
ARR_TITLES = {}
for _quest in ARR_QUESTS:
    ARR_TITLES.setdefault(_quest["name"], set()).add(CANONICAL[_quest["id"]])
HW_TITLES = Counter(q["name"] for q in HW_QUESTS)
SB_TITLES = Counter(q["name"] for q in SB_QUESTS)
SHB_TITLES = Counter(q["name"] for q in SHB_QUESTS)
EW_TITLES = Counter(q["name"] for q in EW_QUESTS)
DT_TITLES = Counter(q["name"] for q in DT_QUESTS)
JOB_TITLE_COUNTS = Counter((q["name"], q.get("job")) for q in ARR_QUESTS if "canonical" not in q)
GUILDS = (_DATA["guilds"] | dict.fromkeys(("DRK", "MCH", "AST"), "Ishgard")
          | {"SAM": "Ul'dah", "RDM": "Ul'dah", "BLU": "Limsa Lominsa",
             "GNB": "Gridania", "DNC": "Limsa Lominsa", "SGE": "Limsa Lominsa", "RPR": "Ul'dah", "VPR": "Ul'dah",
             "PCT": "Gridania", "BST": "Gridania"})
QUEST_BASE = 0xFF2000
JOB_BASE = 0xFF1C00
LEGACY_IDS = {65998: 0xFF1401, 65849: 0xFF1403, 65850: 0xFF1404,
              70057: 0xFF1400 + 195, 70127: 0xFF1400 + 190}


def quest_check_id(quest_id):
    canonical = CANONICAL.get(quest_id, quest_id)
    return LEGACY_IDS.get(canonical, QUEST_BASE + canonical - 65536)


@dataclass(frozen=True)
class StartRoute:
    job: str
    capital: str
    field: str
    intro: int
    envoy: int
    armory: int

    @property
    def open_regions(self):
        return frozenset((self.capital, self.field))


START_ROUTES = {
    "marauder": StartRoute("MRD", "Limsa Lominsa", "Middle La Noscea", 65643, 66082, 65850),
    "arcanist": StartRoute("ACN", "Limsa Lominsa", "Middle La Noscea", 65643, 66082, 65992),
    "lancer": StartRoute("LNC", "Gridania", "Central Shroud", 65575, 66043, 65571),
    "archer": StartRoute("ARC", "Gridania", "Central Shroud", 65575, 66043, 65603),
    "conjurer": StartRoute("CNJ", "Gridania", "Central Shroud", 65575, 66043, 65627),
    "gladiator": StartRoute("GLA", "Ul'dah", "Central Thanalan", 66130, 66064, 65797),
    "pugilist": StartRoute("PGL", "Ul'dah", "Central Thanalan", 66130, 66064, 66091),
    "thaumaturge": StartRoute("THM", "Ul'dah", "Central Thanalan", 66130, 66064, 65884),
}
COMPANY_BRANCHES = (
    frozenset((66216, 66219)),
    frozenset((66217, 66220)),
    frozenset((66218, 66221)),
)
CLASS_UPGRADES = {
    "GLA": ("PLD",), "PGL": ("MNK",), "MRD": ("WAR",), "LNC": ("DRG",), "ARC": ("BRD",),
    "CNJ": ("WHM",), "THM": ("BLM",), "ACN": ("SMN", "SCH"), "ROG": ("NIN",),
}
CRAFTING_JOBS = frozenset(("CRP", "BSM", "ARM", "GSM", "LTW", "WVR", "ALC", "CUL"))
GATHERING_JOBS = frozenset(("MIN", "BTN"))
# Append tracks instead of reordering them once IDs have shipped.
JOB_TRACKS = ("ACN", "ALC", "ARC", "ARM", "BSM", "BTN", "CNJ", "CRP", "FSH",
              "GLA", "GSM", "LNC", "LTW", "MIN", "PGL", "ROG", "THM", "WVR", "DRK", "MCH", "AST",
              "SAM", "RDM", "BLU", "GNB", "DNC", "SGE", "RPR", "VPR", "PCT", "BST")
JOB_ALIASES = {
    **{job: job for job in (*JOB_TRACKS, "MRD", "CUL")},
    **{job: base for base, jobs in CLASS_UPGRADES.items() for job in jobs},
}


def add_quests(checks, story, company, fishing, route, opening_only=False, blue_mage=False, beastmaster=False,
               disabled_jobs=frozenset()):
    if not fishing:
        disabled_jobs = disabled_jobs | {"FSH"}
    excluded = set().union(*(branch for index, branch in enumerate(COMPANY_BRANCHES) if index != company))
    selected = []
    for q in QUESTS:
        track = q.get("track")
        variant = q.get("class_route")
        jobs = q.get("jobs", ())
        if track in disabled_jobs or q.get("job") in disabled_jobs or (jobs and disabled_jobs.issuperset(jobs)):
            continue
        # Faculty finales marked fishing_required need all their preceding production lines.
        if q.get("fishing_required") and (not fishing or disabled_jobs.intersection(jobs)):
            continue
        if (not beastmaster or "BST" in disabled_jobs) and (track == "BST" or q["id"] == 71026):
            continue
        if (not blue_mage or "BLU" in disabled_jobs) and (track == "BLU" or q["id"] == 68728):
            continue
        if (q["id"] in excluded or q["story"] > story
                or q.get("opening") and route.intro not in q["opening"]
                or variant == "starter" and track != route.job or variant == "guild" and track == route.job):
            continue
        if opening_only and not (q.get("opening") or track == route.job and q["level"] <= 15):
            continue
        selected.append(q)
    armory = quest_check_id(route.armory)
    envoy = quest_check_id(route.envoy)
    existing = {check["id"]: check for check in checks}
    ids = {q["id"]: quest_check_id(q["id"]) for q in selected}
    for q in selected:
        for alias in q.get("aliases", ()):
            ids[alias] = ids[q["id"]]

    duty_access = {check.get("instance_id", check["duty_id"]): check for check in checks
                   if check["kind"] == "duty_access"}
    final_boss = {check["duty_id"]: check["id"] for check in checks if check.get("final_boss")}
    titan_hard = final_boss.get(60)
    for q in selected:
        quest_id = q["id"]
        check = existing.get(ids[quest_id])
        if check is None:
            title = q["name"]
            if q["story"] >= 11 and (title in ARR_TITLES or title in HW_TITLES or title in SB_TITLES
                                      or title in SHB_TITLES or title in EW_TITLES or DT_TITLES[title] > 1):
                title = f"{title} ({quest_id})"
            elif 9 <= q["story"] <= 10 and (title in ARR_TITLES or title in HW_TITLES or title in SB_TITLES
                                     or title in SHB_TITLES or EW_TITLES[title] > 1):
                title = f"{title} ({quest_id})"
            elif 7 <= q["story"] <= 8 and (title in ARR_TITLES or title in HW_TITLES or title in SB_TITLES
                                     or SHB_TITLES[title] > 1):
                title = f"{title} ({quest_id})"
            elif 5 <= q["story"] <= 6 and (title in ARR_TITLES or title in HW_TITLES or SB_TITLES[title] > 1):
                title = f"{title} ({quest_id})"
            elif 3 <= q["story"] <= 4 and (title in ARR_TITLES or HW_TITLES[title] > 1):
                title = f"{title} ({quest_id})"
            elif len(ARR_TITLES.get(title, ())) > 1 and q["story"] < 3:
                job = q.get("job")
                tag = job if job and JOB_TITLE_COUNTS[title, job] == 1 else CANONICAL[quest_id]
                title = f"{title} ({tag})"
            check = dict(id=ids[quest_id], name=title, kind="quest", zone=q["zone"],
                         level=q["level"], job=q.get("track", route.job), items=[], checks=[])
            checks.append(check)
        check["quest_id"] = quest_id
        if q.get("track") == "BLU" or quest_id == 68728:
            check["blue_mage"] = True
        if q.get("track") == "BST" or quest_id == 71026:
            check["beastmaster"] = True
        if jobs := q.get("jobs"):
            jobs = [job for job in jobs if job not in disabled_jobs]
            check["active_jobs"] = jobs
            check["job_tracks"] = list(dict.fromkeys(JOB_ALIASES.get(job, job) for job in jobs))
            check["job"] = check["job_tracks"][0]
        elif job := q.get("job"):
            check["active_jobs"] = [job]
        if q.get("aliases"):
            check["quest_aliases"] = q["aliases"]
        previous = list(dict.fromkeys(ids[p] for p in q["previous"] if p in ids))
        if q["any"] and len(previous) > 1:
            check["any_checks"] = previous
        else:
            check["checks"].extend(previous)
        if extra_any := q.get("extra_any"):
            check["any_checks"] = [ids[parent] for parent in extra_any if parent in ids]
        if titan_hard is not None and (quest_id == 65899 or 66241 in q["previous"]):
            check["checks"].append(titan_hard)
        if quest_id == route.envoy:
            check["checks"].append(armory)
        track = q.get("track")
        if track and track != route.job:
            check["checks"].append(armory)
            if GUILDS[track] != route.capital:
                check["checks"].append(envoy)
            check["guild_region"] = GUILDS[track]
        for instance in q["instances"]:
            if (access := duty_access.get(instance)) is not None:
                # Job quests such as A Relic Reborn use duties that unlock independently.
                if not q.get("track") and not q.get("jobs"):
                    access["checks"].extend(previous)
                check["checks"].append(final_boss[access["duty_id"]])
        check["checks"] = list(dict.fromkeys(check["checks"]))
    if opening_only:
        duty_access[4]["checks"].append(quest_check_id(66210))
    if route.capital != "Limsa Lominsa":
        duty_access[4]["guild_region"] = "Limsa Lominsa"
    return checks
