#!/usr/bin/env python3
"""Generate library.json for a TaleWeaver adventure repository.

Put this file at the root of the repository, then:

    python make_library.py                  rebuild library.json from the adventure folders
    python make_library.py my-export.adz    first replace avalon-bay/ with the export, then rebuild

Everything written to library.json (title, version, age rating...) is read from
each <folder>/adventure.adv. Standard library only.
"""

import json
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ADVENTURE_DIR = "avalon-bay"  # folder that receives the .adz export


def unpack(bundle):
    """Replace adventure.adv and assets/ with the export; README.md is kept."""
    with zipfile.ZipFile(bundle) as archive:
        names = [n for n in archive.namelist() if not n.endswith("/")]
        for name in names:
            parts = name.split("/")
            ok = name == "adventure.adv" or (len(parts) > 1 and parts[0] == "assets")
            if not ok or ".." in parts or "\\" in name or ":" in name:
                sys.exit(f"Unexpected file in the export: {name}")
        if "adventure.adv" not in names:
            sys.exit("No adventure.adv in the export.")
        target = ROOT / ADVENTURE_DIR
        shutil.rmtree(target / "assets", ignore_errors=True)
        target.mkdir(exist_ok=True)
        archive.extractall(target, members=names)


def entry(folder):
    data = json.loads((folder / "adventure.adv").read_text(encoding="utf-8"))
    adventure = data["adventure"]
    assets = sorted(
        p.relative_to(folder).as_posix() for p in (folder / "assets").rglob("*") if p.is_file()
    )
    files = ["adventure.adv", *assets]
    cover = adventure.get("image_url")
    result = {
        "id": adventure["origin_id"],
        "slug": folder.name,
        "title": adventure["title"],
        "teaser": adventure.get("teaser") or "",
        "version": adventure["version"],
        "author": adventure.get("creator") or adventure.get("author") or "",
        "language": adventure.get("language") or "",
        "license": adventure.get("license") or "",
        "cover": cover if cover in files else None,
        "size_bytes": sum((folder / f).stat().st_size for f in files),
        "format_version": data.get("version"),
        "age_rating": adventure.get("age_rating"),
        "content_warnings": adventure.get("content_warnings") or [],
        "files": files,
    }
    print(f"{folder.name}: version {result['version']}, age rating {result['age_rating']}, {len(files)} files")
    if result["age_rating"] is None:
        print("  WARNING: no age rating. TaleWeaver hides unrated adventures by default.")
        print("  Set it in TaleWeaver, export again and rerun this script.")
    return result


def main():
    if len(sys.argv) > 1:
        unpack(sys.argv[1])
    folders = sorted(p.parent for p in ROOT.glob("*/adventure.adv"))
    if not folders:
        sys.exit("No adventure found. Is the script at the root of the repository?")
    index = {"schema": 1, "adventures": [entry(f) for f in folders]}
    text = json.dumps(index, indent=2, ensure_ascii=False) + "\n"
    (ROOT / "library.json").write_text(text, encoding="utf-8", newline="\n")
    print("library.json written. Now commit and push.")


if __name__ == "__main__":
    main()
