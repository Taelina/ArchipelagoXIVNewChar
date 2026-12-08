"""Export Stormblood MSQ and class/job checks using the current Quest sheet."""

import csv
import json
import sys
from pathlib import Path

from build_hw_quests import JOB_GENRES, UPGRADES


JOB_INTROS = {68095, 68112, 68728}
# Some quest scripts reference unrelated instances for NPC displays or cutscenes.
STORY_INSTANCES = {
    68005: (52,), 68025: (20046,), 68043: (53,), 68060: (54,),
    68068: (20048,), 68080: (55,), 68089: (56, 20045),
    68500: (58,), 68610: (20055,), 68680: (63,), 68719: (64,),
}


def build(source):
    def sheet(name):
        with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return {int(row["#"]): row for row in csv.DictReader(stream) if row["#"].isdigit()}

    places = sheet("PlaceName")
    result = []
    for key, quest in sheet("Quest").items():
        genre = int(quest["JournalGenre"])
        level = int(quest["ClassJobLevel[0]"])
        base = key in (67895, 68458) or genre == 6 or (
            156 <= genre <= 190 and quest["Expansion"] == "2" and level <= 70)
        patch = (genre == 7 and int(quest["SortKey"]) <= 40) or 68728 <= key <= 68735 or key == 68167
        if not base and not patch:
            continue
        zone = "Shirogane" if key == 68167 else places[int(quest["PlaceName"])]["Name"]
        row = dict(id=key, name=quest["Name"], zone=zone, level=level,
                   previous=[int(value) for index in range(3)
                             if (value := quest[f"PreviousQuest[{index}]"]) not in ("0", "")],
                   any=quest["PreviousQuestJoin"] == "2", instances=STORY_INSTANCES.get(key, ()),
                   story=6 if patch else 5)
        if key not in JOB_INTROS and (156 <= genre <= 190 or 68729 <= key <= 68735):
            job = "BLU" if 68729 <= key <= 68735 else (JOB_GENRES + ("SAM", "RDM"))[genre - 156]
            row.update(job=job, track=UPGRADES.get(job, job))
        if key == 68458:
            row.update(job="FSH", track="FSH")
        if key == 68721:
            row["name"] += " — Elidibus"
        result.append(row)
    return result


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "ffxiv_new_char" / "sb_quests.json"
    rows = build(Path(sys.argv[1]))
    destination.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                                                for row in rows) + "\n]\n", encoding="utf-8")
