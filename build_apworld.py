"""Build the installable FFXIV world using Python's standard library."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
destination = root / "dist" / "ffxiv_new_char.apworld"
destination.parent.mkdir(exist_ok=True)
with ZipFile(destination, "w", ZIP_DEFLATED) as archive:
    for source in sorted((root / "ffxiv_new_char").iterdir()):
        if source.suffix not in (".py", ".json"):
            continue
        archive.write(source, source.relative_to(root))
    archive.writestr("archipelago.json", json.dumps({
        "game": "FFXIV New Character",
        "world_version": "0.19.19",
        "minimum_ap_version": "0.6.8",
        "version": 7,
        "compatible_version": 7,
    }))
print(destination)
