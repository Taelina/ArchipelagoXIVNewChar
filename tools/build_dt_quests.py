"""Export Dawntrail story, job, role, and Wachumeqimeqi checks."""
import csv
import json
import sys
from pathlib import Path

from build_ew_quests import ROLE_JOBS, STUDIUM_JOBS

ROLES = {genre + 6: jobs + {224: ("VPR",), 226: ("PCT",)}.get(genre, ())
         for genre, jobs in ROLE_JOBS.items()}
DELIVERIES = {genre + 6: jobs for genre, jobs in STUDIUM_JOBS.items()}
INSTANCES = {
    70415: (94,), 70427: (92,), 70430: (20093,), 70445: (96,), 70462: (97,),
    70481: (93, 20096), 70495: (95, 20095), 70782: (100,), 70840: (101, 20100),
    70907: (102, 20104), 70964: (103,), 70969: (20106,), 71007: (104,), 71008: (20108,),
}


def build(source):
    def sheet(name):
        with (source / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
            return {int(row["#"]): row for row in csv.DictReader(stream) if row["#"].isdigit()}

    places = sheet("PlaceName")
    patches = json.loads((source / "QuestPatches.json").read_text(encoding="utf-8-sig"))
    for key, quest in sheet("Quest").items():
        genre = int(quest["JournalGenre"])
        patch = patches.get(str(key), 999)
        jobs = ROLES.get(genre) or DELIVERIES.get(genre)
        job = {195: "VPR", 196: "PCT", 197: "BLU", 198: "BST"}.get(genre)
        if key != 70289 and (not 95 <= patch <= 108 or not (jobs or job or genre in (13, 14, 15, 216, 233))):
            continue
        if key in (71013, 71014):
            continue
        previous = [int(value) for index in range(3)
                    if (value := quest[f"PreviousQuest[{index}]"]) not in ("0", "")]
        row = dict(id=key, name=quest["Name"], zone=places[int(quest["PlaceName"])]["Name"],
                   level=int(quest["ClassJobLevel[0]"]), previous=previous, any=quest["PreviousQuestJoin"] == "2",
                   instances=INSTANCES.get(key, ()), story=11 if patch <= 95 else 12)
        if job and key not in (70384, 70390, 71026):
            row.update(job=job, track=job)
        if jobs:
            row["jobs"] = jobs
        if genre == 215 or key == 70503:
            row["fishing_required"] = True
        if key == 70503:
            row.update(previous=(*previous, 70531, 70538, 70495),
                       jobs=tuple(job for group in DELIVERIES.values() for job in group))
        if key == 70724:
            row["previous"] = (*previous, 70377, 70383, 70495)
        if key == 71012:
            row["name"] += " — Thrall Subjugator"
        yield row


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "ffxiv_new_char" / "dt_quests.json"
    path.write_text("[\n" + ",\n".join(json.dumps(row, ensure_ascii=False, separators=(",", ":"))
                                       for row in build(Path(sys.argv[1]))) + "\n]\n", encoding="utf-8")
