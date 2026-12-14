"""Focused checks for the isolated documentation candidate builder."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

import build_docs


class ThemeExportTests(unittest.TestCase):
    def test_reviewed_export_matches_manifest(self):
        manifest = build_docs.verify_theme()
        self.assertEqual(manifest["target"], "zensical")
        self.assertEqual(manifest["modes"], ["light", "dark"])

    def test_modified_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(build_docs.DOCS / "theme", root / "theme")
            with (root / "theme/theme.css").open("ab") as file:
                file.write(b"\n/* changed */\n")
            with patch.object(build_docs, "DOCS", root):
                with self.assertRaisesRegex(ValueError, "differs from pinned manifest"):
                    build_docs.verify_theme()

    def test_duplicate_manifest_record_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(build_docs.DOCS / "theme", root / "theme")
            path = root / "theme/manifest.json"
            manifest = json.loads(path.read_text())
            manifest["files"].append(manifest["files"][0])
            path.write_text(json.dumps(manifest))
            with patch.object(build_docs, "DOCS", root):
                with self.assertRaisesRegex(ValueError, "Duplicate theme file"):
                    build_docs.verify_theme()


class SiteValidationTests(unittest.TestCase):
    def test_broken_anchor_and_sitemap_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            homepage = ('<link rel="canonical" href="https://plt.zevarix.com/docs/">'
                        '<h1 id="home">Documentation</h1>')
            sitemap = ('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                       '<url><loc>https://plt.zevarix.com/docs/</loc></url></urlset>')
            (root / "index.html").write_text(homepage + '<a href="#home">Home</a>')
            (root / "sitemap.xml").write_text(sitemap)
            build_docs.check_site(root, 1)
            (root / "index.html").write_text(homepage + '<a href="#missing">Broken</a>')
            with self.assertRaisesRegex(ValueError, "Broken documentation anchor"):
                build_docs.check_site(root, 1)
            (root / "index.html").write_text(homepage)
            (root / "sitemap.xml").write_text(sitemap.replace("/docs/", "/"))
            with self.assertRaisesRegex(ValueError, "Sitemap differs"):
                build_docs.check_site(root, 1)


if __name__ == "__main__":
    unittest.main()
