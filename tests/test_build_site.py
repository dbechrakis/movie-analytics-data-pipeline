import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_site", ROOT / "scripts" / "build_site.py")
build_site = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_site)


class BuildSiteTests(unittest.TestCase):
    def test_a_date_with_one_profile_is_left_out(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("2026-01-01_revenue", "2026-01-01_stratified_year", "2026-02-01_revenue"):
                Path(folder, f"{name}.json").write_text(json.dumps({"name": name}))
            self.assertEqual(list(build_site.snapshots(Path(folder))), ["2026-01-01"])

    def test_no_complete_date_is_an_error(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
            build_site.snapshots(Path(folder))

    def test_the_site_holds_every_committed_date(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder, "site")
            build_site.build(target)
            data = (target / "data.js").read_text(encoding="utf-8")
            found = json.loads(data.removeprefix("const SNAPSHOTS = ").removesuffix(";\n"))
            self.assertEqual(set(found), {p.name[:10] for p in (ROOT / "snapshots").glob("*_revenue.json")})
            for name in ("index.html", "app.js", "style.css", "tmdb-logo.svg", "preview.png"):
                self.assertTrue((target / name).exists(), name)


if __name__ == "__main__":
    unittest.main()
