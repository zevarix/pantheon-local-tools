"""Focused checks for the isolated documentation candidate builder."""
from importlib.metadata import distribution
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


class SearchLoaderTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name)
        scripts = self.site / "assets/javascripts"
        scripts.mkdir(parents=True)
        self.original = scripts / f"bundle.{build_docs.SEARCH_BUNDLE[:8]}.min.js"
        self.updated = scripts / f"bundle.{build_docs.TEXT_BUNDLE[:8]}.min.js"
        # Test against the actual Python dependency pinned in the build lock.
        bundle = distribution("zensical-ui").locate_file(
            "zensical_ui/templates/assets/javascripts/" + self.original.name)
        shutil.copyfile(bundle, self.original)
        self.pages = {}
        for path, prefix in (("index.html", "./"), ("doctor/index.html", "../"),
                             ("404.html", "/docs/")):
            page = self.site / path
            page.parent.mkdir(exist_ok=True)
            template = '<script src="' + prefix + 'assets/javascripts/{}"></script>'
            page.write_text(template.format(self.original.name))
            self.pages[page] = template.format(self.updated.name)

    def test_search_only_uses_text_and_refreshes_all_script_urls(self):
        build_docs.fix_search_loader(self.site)
        self.assertFalse(self.original.exists())
        script = self.updated.read_bytes()
        self.assertEqual(build_docs.sha256(script), build_docs.TEXT_BUNDLE)
        self.assertIn(b'asText?"text":"blob"', script)
        self.assertIn(b'"search.json",zn.base),void 0,true).pipe(m(r=>JSON.parse(r))', script)
        for page, expected in self.pages.items():
            self.assertEqual(page.read_text(), expected)

    def test_unreviewed_bundle_is_rejected_before_writing(self):
        self.original.write_bytes(self.original.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "new UI bundle"):
            build_docs.fix_search_loader(self.site)
        self.assertFalse(self.updated.exists())

    def test_unexpected_reference_count_is_rejected(self):
        page = self.site / "404.html"
        original = page.read_text()
        for count in (0, 2):
            with self.subTest(count=count), tempfile.TemporaryDirectory() as tmp:
                site = Path(tmp) / "site"
                shutil.copytree(self.site, site)
                (site / page.name).write_text(original * count)
                with self.assertRaisesRegex(ValueError, "bundle reference"):
                    build_docs.fix_search_loader(site)


if __name__ == "__main__":
    unittest.main()
