"""Build the public page in _site/ from site/ and the committed snapshot summaries.

    python scripts/build_site.py

The dbt docs are added under _site/dbt/ when dbt/target/static_index.html exists
(`dbt docs generate --static`).
"""

import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
PROFILES = {"revenue", "stratified_year"}


def snapshots(folder: Path) -> dict:
    """Summaries by date. A date counts only when both sampling profiles were saved."""
    dates = {}
    for path in sorted(folder.glob("*.json")):
        date, _, profile = path.stem.partition("_")
        dates.setdefault(date, {})[profile] = json.loads(path.read_text(encoding="utf-8"))
    complete = {date: found for date, found in dates.items() if set(found) == PROFILES}
    if not complete:
        raise ValueError(f"No date in {folder} has both profiles")
    return complete


def build(target: Path) -> None:
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(ROOT / "site", target)
    shutil.copy(ROOT / "docs" / "tmdb-logo.svg", target)
    data = json.dumps(snapshots(ROOT / "snapshots"), separators=(",", ":"))
    (target / "data.js").write_text(f"const SNAPSHOTS = {data};\n", encoding="utf-8")
    docs = ROOT / "dbt" / "target" / "static_index.html"
    if docs.exists():
        (target / "dbt").mkdir()
        shutil.copy(docs, target / "dbt" / "index.html")
    print(f"Built {target}, dbt docs {'included' if docs.exists() else 'missing'}")


if __name__ == "__main__":
    build(ROOT / "_site")
