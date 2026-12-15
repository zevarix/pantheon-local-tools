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


class GuideSourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.directory = self.root / "guides"
        self.directory.mkdir()
        self.name = "first-site.md"
        self.commit = "a" * 40
        self.source = {"commit": self.commit, "guides": {self.name: self.commit}}
        self.pages = ["index.md", self.name, "checkout.md"]
        self.released = {"checkout.md"}
        (self.directory / self.name).write_text("# Guide\n", encoding="utf-8")
        mocked = patch.object(build_docs, "DOCS", self.root)
        mocked.start()
        self.addCleanup(mocked.stop)

    def load(self):
        return build_docs.load_guides(self.source, self.pages, self.released)

    def test_declared_guide_is_read_without_overriding_released_reference(self):
        self.assertEqual(self.load(), {self.name: b"# Guide\n"})

    def test_release_pin_change_requires_guide_review(self):
        self.source["commit"] = "b" * 40
        with self.assertRaisesRegex(ValueError, "reviewed against the pinned release"):
            self.load()

    def test_undeclared_or_missing_guide_rejected(self):
        extra = self.directory / "extra.md"
        extra.write_text("# Extra\n")
        with self.assertRaisesRegex(ValueError, "differs from declared"):
            self.load()
        extra.unlink()
        (self.directory / self.name).unlink()
        with self.assertRaisesRegex(ValueError, "differs from declared"):
            self.load()

    def test_guide_cannot_shadow_reference_or_be_hidden_from_navigation(self):
        self.released.add(self.name)
        with self.assertRaisesRegex(ValueError, "unique declared navigation"):
            self.load()
        self.released.remove(self.name)
        self.pages.remove(self.name)
        with self.assertRaisesRegex(ValueError, "unique declared navigation"):
            self.load()

    def test_unsafe_name_and_symbolic_link_rejected(self):
        guide = self.directory / self.name
        guide.unlink()
        target = self.root / "outside.md"
        target.write_text("# Outside\n")
        guide.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "Unsafe guide file"):
            self.load()
        guide.unlink()
        invalid = "Unexpected Name.md"
        (self.directory / invalid).write_text("# Bad name\n")
        self.source["guides"] = {invalid: self.commit}
        self.pages.append(invalid)
        with self.assertRaisesRegex(ValueError, "unique declared navigation"):
            self.load()


class DiagramSourceTests(unittest.TestCase):
    VALID = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 520 565" '
             b'width="520" height="565" role="img" aria-labelledby="title desc">'
             b'<title id="title">Authority</title><desc id="desc">Delegation</desc>'
             b'<rect x="1" y="1" width="518" height="563" fill="#FFFFFF"/>'
             b'<text x="20" y="30">PLT</text></svg>')

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.directory = self.root / "diagrams"
        self.directory.mkdir()
        self.name = "authority.svg"
        self.commit = "a" * 40
        self.source = {"commit": self.commit, "diagrams": {self.name: self.commit}}
        (self.directory / self.name).write_bytes(self.VALID)
        mocked = patch.object(build_docs, "DOCS", self.root)
        mocked.start()
        self.addCleanup(mocked.stop)

    def test_declared_svg_copied_without_modification(self):
        self.assertEqual(build_docs.load_diagrams(self.source), {self.name: self.VALID})

    def test_release_pin_and_inventory(self):
        self.source["commit"] = "b" * 40
        with self.assertRaisesRegex(ValueError, "reviewed against the pinned release"):
            build_docs.load_diagrams(self.source)
        self.source["commit"] = self.commit
        extra = self.directory / "extra.svg"
        extra.write_bytes(self.VALID)
        with self.assertRaisesRegex(ValueError, "differs from declared"):
            build_docs.load_diagrams(self.source)
        extra.unlink()
        (self.directory / self.name).unlink()
        with self.assertRaisesRegex(ValueError, "differs from declared"):
            build_docs.load_diagrams(self.source)

    def test_name_and_symlink(self):
        path = self.directory / self.name
        path.unlink()
        other = self.root / "outside.svg"
        other.write_bytes(self.VALID)
        path.symlink_to(other)
        with self.assertRaisesRegex(ValueError, "Unsafe diagram file"):
            build_docs.load_diagrams(self.source)
        path.unlink()
        invalid = "unexpected.html"
        (self.directory / invalid).write_bytes(self.VALID)
        self.source["diagrams"] = {invalid: self.commit}
        with self.assertRaisesRegex(ValueError, "Invalid diagram name"):
            build_docs.load_diagrams(self.source)

    def test_unsafe_or_active_svg_content_rejected(self):
        for payload in (b'<script>alert(1)</script>',
                        b'<image href="https://example.invalid/image"/>',
                        b'<foreignObject/>', b'<style>text {fill: red}</style>',
                        b'<rect onclick="alert(1)"/>',
                        b'<rect fill="url(https://example.invalid/paint)"/>'):
            with self.subTest(payload=payload):
                (self.directory / self.name).write_bytes(
                    self.VALID.replace(b'</svg>', payload + b'</svg>'))
                with self.assertRaisesRegex(ValueError, "Unsupported static SVG"):
                    build_docs.load_diagrams(self.source)

    def test_invalid_xml_and_missing_accessible_labels(self):
        for invalid, message in (
            (b'<svg>', "Invalid diagram SVG"),
            (b'<!DOCTYPE svg>' + self.VALID, "SVG declarations"),
            (self.VALID.replace(b'<desc id="desc">Delegation</desc>', b''),
             "accessible title and description"),
            (self.VALID.replace(b'width="520"', b'width="9999"'),
             "Invalid diagram dimensions"),
        ):
            with self.subTest(message=message):
                (self.directory / self.name).write_bytes(invalid)
                with self.assertRaisesRegex(ValueError, message):
                    build_docs.load_diagrams(self.source)

    def test_size_limit(self):
        (self.directory / self.name).write_bytes(self.VALID + b" " * 65536)
        with self.assertRaisesRegex(ValueError, "size limit"):
            build_docs.load_diagrams(self.source)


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


class SearchBundleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.site = Path(temporary.name)
        scripts = self.site / "assets/javascripts"
        scripts.mkdir(parents=True)
        self.original = scripts / f"bundle.{build_docs.SEARCH_BUNDLE[:8]}.min.js"
        self.updated = scripts / f"bundle.{build_docs.PATCHED_BUNDLE[:8]}.min.js"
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
        build_docs.patch_search_bundle(self.site)
        self.assertFalse(self.original.exists())
        script = self.updated.read_bytes()
        self.assertEqual(build_docs.sha256(script), build_docs.PATCHED_BUNDLE)
        self.assertIn(b'asText?"text":"blob"', script)
        self.assertIn(b'"search.json",zn.base),void 0,true).pipe(m(r=>JSON.parse(r))', script)
        for page, expected in self.pages.items():
            self.assertEqual(page.read_text(), expected)

    def test_opaque_results_and_compact_filters_keep_their_palette(self):
        build_docs.patch_search_bundle(self.site)
        script = self.updated.read_bytes()
        for color in (b'--color-background', b'--color-background-subtle'):
            self.assertIn(b'background-color:rgb(var(' + color + b'));', script)
            self.assertNotIn(b'background-color:rgba(var(' + color + b')/var(--alpha-light))', script)

    def test_unreviewed_bundle_is_rejected_before_writing(self):
        self.original.write_bytes(self.original.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "new UI bundle"):
            build_docs.patch_search_bundle(self.site)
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
                    build_docs.patch_search_bundle(site)


if __name__ == "__main__":
    unittest.main()
