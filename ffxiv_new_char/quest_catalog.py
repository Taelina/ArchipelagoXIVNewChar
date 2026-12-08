"""FFXIV ARR journal rows and the route rules that select playable variants."""

import json
from collections import Counter
from dataclasses import dataclass
from importlib.resources import files

_DATA = json.loads(files(__package__).joinpath("arr_quests.json").read_text(encoding="utf-8"))
QUESTS = _DATA["quests"]
CANONICAL = {q["id"]: q.get("canonical", q["id"]) for q in QUESTS}
TITLES = {q["name"]: {CANONICAL[row["id"]] for row in QUESTS if row["name"] == q["name"]}
          for q in QUESTS}
JOB_TITLE_COUNTS = Counter((q["name"], q.get("job")) for q in QUESTS if "canonical" not in q)
GUILDS = _DATA["guilds"]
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
JOB_ALIASES = {row["job"]: row["track"] for row in QUESTS if "job" in row}
# Append tracks instead of reordering them once IDs have shipped.
JOB_TRACKS = ("ACN", "ALC", "ARC", "ARM", "BSM", "BTN", "CNJ", "CRP", "FSH",
              "GLA", "GSM", "LNC", "LTW", "MIN", "PGL", "ROG", "THM", "WVR")


def add_quests(checks, post_arr, company, fishing, route, opening_only=False):
    excluded = set().union(*(branch for index, branch in enumerate(COMPANY_BRANCHES) if index != company))
    selected = []
    for q in QUESTS:
        track = q.get("track")
        variant = q.get("class_route")
        if (q["id"] in excluded or q["story"] == 2 and not post_arr or track == "FSH" and not fishing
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
            if len(TITLES[title]) > 1:
                job = q.get("job")
                tag = job if job and JOB_TITLE_COUNTS[title, job] == 1 else CANONICAL[quest_id]
                title = f"{title} ({tag})"
            check = dict(id=ids[quest_id], name=title, kind="quest", zone=q["zone"],
                         level=q["level"], job=q.get("track", route.job), items=[], checks=[])
            checks.append(check)
        check["quest_id"] = quest_id
        if q.get("aliases"):
            check["quest_aliases"] = q["aliases"]
        previous = list(dict.fromkeys(ids[p] for p in q["previous"] if p in ids))
        if q["any"] and len(previous) > 1:
            check["any_checks"] = previous
        else:
            check["checks"].extend(previous)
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
                access["checks"].extend(previous)
                check["checks"].append(final_boss[access["duty_id"]])
        check["checks"] = list(dict.fromkeys(check["checks"]))
    if opening_only:
        duty_access[4]["checks"].append(quest_check_id(66210))
    if route.capital != "Limsa Lominsa":
        duty_access[4]["guild_region"] = "Limsa Lominsa"
    return checks
