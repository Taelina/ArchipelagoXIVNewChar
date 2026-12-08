"""Export Heavensward story and class/job checks from the game-data CSVs."""

import csv
import json
import sys
from pathlib import Path


JOB_GENRES = ("GLA", "PGL", "MRD", "LNC", "ARC", "ROG", "CNJ", "THM", "ACN", "CRP",
              "BSM", "ARM", "GSM", "LTW", "WVR", "ALC", "CUL", "MIN", "BTN", "FSH",
              "PLD", "MNK", "WAR", "DRG", "BRD", "NIN", "WHM", "BLM", "SMN", "SCH",
              "DRK", "MCH", "AST")
UPGRADES = dict(zip(JOB_GENRES[20:30], JOB_GENRES[:9] + ("ACN",), strict=True))
STANDALONE_INTROS = {67646, 67645, 67659, 67589, 67232, 67548}
STORY_INSTANCES = {31, 34, 37, 38, 39, 43, 44, 46, 48, 20031, 20033, 20035, 20039}


def build(source):
    def sheet(name):
        with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return {int(row["#"]): row for row in csv.DictReader(stream) if row["#"].isdigit()}

    places = sheet("PlaceName")
    quests = sheet("Quest")
    result = []
    for key, quest in quests.items():
        genre = int(quest["JournalGenre"])
        sort = int(quest["SortKey"])
        level = int(quest["ClassJobLevel[0]"])
        story = (genre == 2 and 92 <= sort <= 100) or genre == 3 or genre == 4 or (
            genre == 5 and sort <= 18)
        job = genre in range(156, 189) and quest["Expansion"] == "1" and level <= 60
        if not story and not job and key not in STANDALONE_INTROS:
            continue
        zone = places[int(quest["PlaceName"])]["Name"]
        row = dict(id=key, name=quest["Name"], zone=zone, level=level,
                   previous=[int(quest[f"PreviousQuest[{i}]"]) for i in range(3)
                             if quest[f"PreviousQuest[{i}]"] not in ("0", "")],
                   any=quest["PreviousQuestJoin"] == "2",
                   instances=[int(value) for index in range(50)
                              if quest[f"QuestParams[{index}].ScriptInstruction"].startswith("INSTANCEDUNGEON")
                              and (value := quest[f"QuestParams[{index}].ScriptArg"]).isdigit()
                              and int(value) in STORY_INSTANCES] if story else [],
                   story=4 if genre in (4, 5) else 3)
        if job and key not in STANDALONE_INTROS:
            code = JOB_GENRES[genre - 156]
            row.update(job=code, track=UPGRADES.get(code, code))
        if key in STANDALONE_INTROS:
            row.update(zone="Ishgard", level=50)
        if key == 67116:
            # The journal lists Intercessory, but entry and the hand-in are in Ishgard.
            row["zone"] = "Ishgard"
        if key == 67894:
            row["name"] += " — Grynewaht"
        result.append(row)
    return result


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "ffxiv_new_char" / "hw_quests.json"
    rows = build(Path(sys.argv[1]))
    destination.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                                                for row in rows) + "\n]\n", encoding="utf-8")
