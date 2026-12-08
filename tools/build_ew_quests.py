"""Export Endwalker MSQ, role, job, and Studium quests from the game sheets."""

import csv
import json
import sys
from pathlib import Path


ROLE_JOBS = {
    222: ("PLD", "WAR", "DRK", "GNB"), 223: ("WHM", "SCH", "AST", "SGE"),
    224: ("MNK", "DRG", "NIN", "SAM", "RPR"), 225: ("BRD", "MCH", "DNC"), 226: ("BLM", "SMN", "RDM"),
}
STUDIUM_JOBS = {
    205: ("BSM", "ARM", "GSM"), 206: ("CRP", "LTW", "WVR"), 207: ("ALC", "CUL"),
    208: ("MIN", "BTN"), 209: ("FSH",),
}
STORY_INSTANCES = {
    69913: (78,), 69931: (80,), 69934: (20080,), 69945: (83,), 69973: (82,), 69985: (81, 20077),
    70000: (84, 20079), 70065: (87,), 70128: (88,), 70133: (20084,), 70210: (89,),
    70213: (20086,), 70272: (90,), 70278: (20089,), 70284: (91, 20091),
}


def build(source):
    def sheet(name):
        with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return {int(row["#"]): row for row in csv.DictReader(stream) if row["#"].isdigit()}

    places = sheet("PlaceName")
    patches = json.loads((source / "QuestPatches.json").read_text(encoding="utf-8-sig"))
    result = []
    for key, quest in sheet("Quest").items():
        genre = int(quest["JournalGenre"])
        patch = patches.get(str(key), 999)
        if not 77 <= patch <= 93 or quest["Expansion"] != "4" and genre != 197 and key != 69708:
            continue
        job = {193: "SGE", 194: "RPR", 197: "BLU"}.get(genre)
        jobs = ROLE_JOBS.get(genre) or STUDIUM_JOBS.get(genre)
        if not (job or jobs or genre in (11, 12, 210, 227) or key == 69708) or key == 70289:
            continue
        previous = [int(value) for index in range(3)
                    if (value := quest[f"PreviousQuest[{index}]"]) not in ("0", "")]
        row = dict(id=key, name=quest["Name"], zone=places[int(quest["PlaceName"])]["Name"],
                   level=int(quest["ClassJobLevel[0]"]), previous=previous, any=quest["PreviousQuestJoin"] == "2",
                   instances=STORY_INSTANCES.get(key, ()), story=9 if patch == 77 else 10)
        if key == 70211:
            row["zone"] = "Garlemald"
        elif key == 69708:
            row["zone"] = "Empyreum"
        if job and key not in (69603, 69609):
            row.update(job=job, track=job)
        if jobs:
            row["jobs"] = jobs
        if genre == 209:
            row["fishing_required"] = True
        if key == 70010:
            row.update(previous=(*previous, 69695, 69702, 70000), fishing_required=True,
                       jobs=tuple(job for group in STUDIUM_JOBS.values() for job in group))
        if key == 70115:
            row["previous"] = (*previous, 69661, 69667, 70000)
        if key == 70000:
            row["name"] += " — Zenos viator Galvus"
        elif key == 70288:
            row["name"] += " — Giant Colibri"
        result.append(row)
    return result


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "ffxiv_new_char" / "ew_quests.json"
    rows = build(Path(sys.argv[1]))
    destination.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                                                for row in rows) + "\n]\n", encoding="utf-8")
