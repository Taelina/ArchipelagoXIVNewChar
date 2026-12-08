"""Export Shadowbringers story, job, role, and Crystalline Mean quests."""

import csv
import json
import sys
from pathlib import Path

from build_hw_quests import JOB_GENRES, UPGRADES


JOBS = JOB_GENRES + ("SAM", "RDM", "GNB", "DNC")
ROLE_FINALES = (68784, 68808, 68814, 69164)
FACET_FINALES = (68765, 68768, 68771, 68774, 68777)
ROLE_JOBS = {
    217: ("PLD", "WAR", "DRK", "GNB"),
    218: ("WHM", "SCH", "AST"),
    219: ("MNK", "DRG", "NIN", "SAM", "BRD", "MCH", "DNC"),
    220: ("BLM", "SMN", "RDM"),
}
FACET_JOBS = {
    199: ("BSM", "ARM", "GSM"), 200: ("CRP", "LTW", "WVR"), 201: ("ALC", "CUL"),
    202: ("MIN", "BTN"), 203: ("FSH",),
}
STORY_INSTANCES = {
    68836: (72,), 68848: (65,), 68856: (20062,), 68876: (66,), 69157: (69,),
    69179: (70, 20064), 69190: (67, 20066), 69210: (73,), 69305: (74,),
    69313: (75,), 69314: (20071,), 69547: (76,), 69598: (77,),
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
        if not 58 <= patch <= 76 or quest["Expansion"] != "3" and genre != 197:
            continue
        job_quest = 156 <= genre <= 192 or genre == 197
        if not (genre in (8, 9, 10, 204, 221) or genre in ROLE_JOBS or genre in FACET_JOBS or job_quest):
            continue
        level = int(quest["ClassJobLevel[0]"])
        previous = [int(value) for index in range(3)
                    if (value := quest[f"PreviousQuest[{index}]"]) not in ("0", "")]
        row = dict(id=key, name=quest["Name"], zone=places[int(quest["PlaceName"])]["Name"],
                   level=level, previous=previous, any=quest["PreviousQuestJoin"] == "2",
                   instances=STORY_INSTANCES.get(key, ()), story=7 if patch == 58 else 8)
        if job_quest and key not in (68785, 68797):
            job = "BLU" if genre == 197 else JOBS[genre - 156]
            row.update(job=job, track=UPGRADES.get(job, job))
        if jobs := ROLE_JOBS.get(genre) or FACET_JOBS.get(genre):
            row["jobs"] = jobs
        if genre == 203:
            row["fishing_required"] = True
        if key == 69569:
            # The 5.0 Summoner capstone was reissued with a new quest ID.
            row.update(story=7, aliases=[68753])
        if key == 69186:
            row["extra_any"] = ROLE_FINALES
        if key == 69165:
            row["previous"] = (*ROLE_FINALES, 69190)
        if key == 68778:
            row.update(previous=FACET_FINALES, jobs=tuple(job for group in FACET_JOBS.values() for job in group),
                       fishing_required=True)
        if key == 69602:
            row["name"] += " — Lunar Ifrit"
        result.append(row)
    return result


if __name__ == "__main__":
    destination = Path(__file__).resolve().parents[1] / "ffxiv_new_char" / "shb_quests.json"
    rows = build(Path(sys.argv[1]))
    destination.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                                                for row in rows) + "\n]\n", encoding="utf-8")
