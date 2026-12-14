"""Publication boundaries, without signing or changing an installed APT client."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

import compose_site as site


class CompositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.apt = self.root / "apt"
        self.docs = self.root / "docs"
        self.apt.mkdir()
        self.docs.mkdir()
        for name in site.ROOT_FILES:
            (self.apt / name).write_text("existing " + name)
        (self.apt / "index.html").write_bytes(b"<main>" + site.README_LINK + b"</main>")
        self.write_map(self.apt, [site.ORIGIN + "/"])
        (self.docs / "index.html").write_text("<p>Stable release v0.2.5.</p>")
        (self.docs / "doctor").mkdir()
        (self.docs / "doctor/index.html").write_text("<h1>Doctor</h1>")
        self.write_map(self.docs, [site.ORIGIN + "/docs/", site.ORIGIN + "/docs/doctor/"])
        # These tests exercise composition independently of GPG. The publisher
        # PR also runs the real signature/index/package checks on signed inputs.
        self.verify = patch.object(site, "verify_archive", return_value={})
        self.verify.start()
        self.addCleanup(self.verify.stop)

    def write_map(self, root, urls):
        (root / "sitemap.xml").write_text(
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            + "".join("<url><loc>" + url + "</loc></url>" for url in urls)
            + "</urlset>"
        )

    def compose(self, output="output", version="0.2.5", docs_version="0.2.5"):
        site.compose(self.apt, self.docs, self.root / output, version, docs_version)
        return self.root / output

    def test_only_homepage_link_and_sitemap_change_and_composition_repeats(self):
        before, docs_before = site.inventory(self.apt), site.inventory(self.docs)
        out = self.compose()
        actual = site.inventory(out)
        self.assertEqual(set(actual), set(before) | {"docs/" + path for path in docs_before})
        for path, value in before.items():
            if path not in {"index.html", "sitemap.xml"}:
                self.assertEqual(actual[path], value)
        for path, value in docs_before.items():
            self.assertEqual(actual["docs/" + path], value)
        self.assertEqual(set(site.sitemap(out / "sitemap.xml")),
                         {site.ORIGIN + "/", site.ORIGIN + "/docs/", site.ORIGIN + "/docs/doctor/"})
        self.assertEqual((out / "index.html").read_bytes(), b"<main>" + site.DOCS_LINK + b"</main>")
        self.assertEqual(before, site.inventory(self.apt))
        self.assertEqual(docs_before, site.inventory(self.docs))
        self.assertEqual(actual, site.inventory(self.compose("repeat")))

    def test_existing_documentation_routes_and_link_are_replaced(self):
        self.write_map(self.apt, [site.ORIGIN + "/", site.ORIGIN + "/docs/old/"])
        (self.apt / "index.html").write_bytes(b"<main>" + site.DOCS_LINK + b"</main>")
        out = self.compose()
        self.assertNotIn(site.ORIGIN + "/docs/old/", site.sitemap(out / "sitemap.xml"))
        self.assertEqual((out / "index.html").read_bytes(), (self.apt / "index.html").read_bytes())

    def test_homepage_link_must_be_unambiguous(self):
        for data in (b"<main>No recognized link</main>", site.README_LINK * 2,
                     site.DOCS_LINK * 2, site.README_LINK + site.DOCS_LINK):
            with self.subTest(data=data):
                (self.apt / "index.html").write_bytes(data)
                with self.assertRaisesRegex(ValueError, "recognized homepage"):
                    self.compose()
                self.assertFalse((self.root / "output").exists())

    def test_rollback_restores_original_link_and_keeps_other_bytes(self):
        self.write_map(self.apt, [site.ORIGIN + "/", site.ORIGIN + "/docs/old/"])
        (self.apt / "index.html").write_bytes(b"<main>" + site.DOCS_LINK + b"</main>")
        before = site.inventory(self.apt)
        out = self.root / "rollback"
        site.restore_apt_only(self.apt, out, "0.2.5")
        after = site.inventory(out)
        self.assertEqual(set(before), set(after))
        for name in before:
            if name not in {"index.html", "sitemap.xml"}:
                self.assertEqual(before[name], after[name])
        self.assertEqual((out / "index.html").read_bytes(), b"<main>" + site.README_LINK + b"</main>")
        self.assertEqual(set(site.sitemap(out / "sitemap.xml")), {site.ORIGIN + "/"})
        self.assertFalse((out / "docs").exists())
        self.assertEqual(site.inventory(self.apt), before)
        with self.assertRaisesRegex(ValueError, "new output"):
            site.restore_apt_only(self.apt, out, "0.2.5")

    def test_reserved_path_and_existing_output_rejected(self):
        (self.apt / "DOCS").mkdir()
        with self.assertRaisesRegex(ValueError, "Reserved"):
            self.compose()
        (self.apt / "DOCS").rmdir()
        self.compose()
        with self.assertRaisesRegex(ValueError, "new output"):
            self.compose()

    def test_invalid_sitemaps_rejected_before_copy(self):
        for urls in ([site.ORIGIN + "/docs/"], [site.ORIGIN + "/", site.ORIGIN + "/other/"],
                     [site.ORIGIN + "/", site.ORIGIN + "/"]):
            with self.subTest(urls=urls):
                self.write_map(self.apt, urls)
                with self.assertRaises(ValueError):
                    self.compose()
        self.write_map(self.apt, [site.ORIGIN + "/"])
        self.write_map(self.docs, ["https://example.invalid/docs/"])
        with self.assertRaisesRegex(ValueError, "Invalid or duplicate"):
            self.compose()
        self.write_map(self.docs, [site.ORIGIN + "/docs/"])
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            self.compose()

    def test_version_label_and_pin_guard(self):
        with self.assertRaisesRegex(ValueError, "newer release"):
            self.compose(version="0.2.4")
        (self.docs / "index.html").write_text("wrong version")
        with self.assertRaisesRegex(ValueError, "release label"):
            self.compose()

    def test_symlink_case_collision_and_nested_output_rejected(self):
        (self.docs / "linked").symlink_to(self.docs / "index.html")
        with self.assertRaisesRegex(ValueError, "Unsafe"):
            self.compose()
        (self.docs / "linked").unlink()
        (self.docs / "INDEX.HTML").write_text("collision")
        with self.assertRaisesRegex(ValueError, "colliding"):
            self.compose()
        (self.docs / "INDEX.HTML").unlink()
        linked_root = self.root / "linked-root"
        linked_root.symlink_to(self.docs, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Unsafe artifact root"):
            site.compose(self.apt, linked_root, self.root / "output", "0.2.5", "0.2.5")
        with self.assertRaisesRegex(ValueError, "separate"):
            site.compose(self.apt, self.docs, self.docs / "nested", "0.2.5", "0.2.5")


class ArchiveTests(unittest.TestCase):
    def test_debian_records_and_numeric_versions(self):
        self.assertEqual(site.records("Name: a\nDescription: hi\n long\n\nName: b\n"),
                         [{"Name": "a", "Description": "hi\nlong"}, {"Name": "b"}])
        for invalid in ("Name: a\nName: b", " orphan", "invalid"):
            with self.assertRaises(ValueError):
                site.records(invalid)
        self.assertGreater(site.version_key("0.10.0"), site.version_key("0.2.5"))
        for invalid in ("../x", "0.2.5-rc1", "01.2.3"):
            with self.assertRaises(ValueError):
                site.version_key(invalid)

    def test_tampered_signed_file_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "package"
            path.write_bytes(b"data")
            digest = site.digest(path)
            site.check_bytes(path, 4, digest)
            path.write_bytes(b"dAta")
            with self.assertRaisesRegex(ValueError, "Signed content mismatch"):
                site.check_bytes(path, 4, digest)

    def test_redirect_only_accepts_exact_public_paths(self):
        allowed = {site.ORIGIN + "/index.html", site.LEGACY + "/index.html"}
        handler = site.PublicRedirect(allowed)
        from urllib.request import Request
        request = Request(site.ORIGIN + "/index.html")
        for target in ("http://plt.zevarix.com/index.html",
                       "https://example.invalid/index.html", site.ORIGIN + "/other"):
            with self.assertRaisesRegex(ValueError, "Unexpected public archive redirect"):
                handler.redirect_request(request, None, 302, "", {}, target)


class PublisherGateTests(unittest.TestCase):
    def test_optional_job_skips_cannot_suppress_qualified_deployment(self):
        path = site.SOURCE_ROOT / ".github/workflows/publish-apt-repository.yml"
        workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        jobs = workflow["jobs"]
        # A status function replaces the implicit transitive success() gate.
        # A successful composition remains the required prerequisite.
        self.assertEqual(jobs["deploy"]["needs"], "compose")
        self.assertEqual(jobs["deploy"]["if"],
                         "!cancelled() && github.event_name != 'pull_request' && "
                         "needs.compose.result == 'success'")
        self.assertEqual(jobs["publication-result"]["needs"], ["compose", "deploy"])
        self.assertEqual(jobs["publication-result"]["if"],
                         "!cancelled() && needs.compose.result == 'success'")

    def test_outcome_assertion_fails_on_silent_production_skip(self):
        import os
        import subprocess

        path = site.SOURCE_ROOT / ".github/workflows/publish-apt-repository.yml"
        workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)
        step = workflow["jobs"]["publication-result"]["steps"][0]
        for event, actual, expected in (
            ("pull_request", "skipped", True),
            ("pull_request", "success", False),
            ("workflow_dispatch", "success", True),
            ("workflow_dispatch", "skipped", False),
            ("workflow_dispatch", "failure", False),
            ("workflow_dispatch", "cancelled", False),
            ("release", "success", True),
            ("push", "skipped", False),
        ):
            with self.subTest(event=event, actual=actual):
                result = subprocess.run(
                    ["bash", "-c", step["run"]],
                    env=dict(os.environ, EVENT_NAME=event, DEPLOY_RESULT=actual),
                    capture_output=True, text=True, check=False,
                )
                self.assertEqual(result.returncode == 0, expected)


if __name__ == "__main__":
    unittest.main()
