#!/usr/bin/env python3
"""Build a version-pinned, nonpublishing documentation candidate."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET
import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "documentation"
ORIGIN = "https://plt.zevarix.com"
BASE = ORIGIN + "/docs/"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def pinned_blob(commit, path):
    return git("cat-file", "blob", commit + ":" + path)


def source_pages(nav):
    if isinstance(nav, list):
        for item in nav:
            yield from source_pages(item)
    elif isinstance(nav, dict):
        for item in nav.values():
            yield from source_pages(item)
    elif isinstance(nav, str):
        yield nav
    else:
        raise ValueError("Invalid documentation navigation entry")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# Zensical UI 0.0.45, src/assets/javascripts/{bundle,browser/request/index}.ts.
# Remove this compatibility patch once the upstream search loader no longer
# reads a Blob during page teardown (PLT #188). Never patch an unknown bundle.
SEARCH_BUNDLE = "6e080b7b7df8477b49ae576df2832c21685ffa5ad67fd218b80554e0db44b846"
TEXT_BUNDLE = "9550ecb2b181517f0d99178b02b844380e499ab15d3e887674cd32e867b53f65"


def fix_search_loader(site):
    """Use XHR text for search only, retaining status checks and JSON errors."""
    scripts = site / "assets/javascripts"
    original = scripts / f"bundle.{SEARCH_BUNDLE[:8]}.min.js"
    data = original.read_bytes() if original.is_file() else b""
    if sha256(data) != SEARCH_BUNDLE:
        raise ValueError("Review the Zensical search fix for the new UI bundle")

    # jo is request(), m is map() and ee is shareReplay(). Keep the default
    # Blob response for every other caller, including HTML and XML requests.
    edits = (
        (b'function jo(e,t){', b'function jo(e,t,asText=false){'),
        (b'n.responseType="blob"', b'n.responseType=asText?"text":"blob"'),
        (b'Ye(new URL("search.json",zn.base))',
         b'jo(new URL("search.json",zn.base),void 0,true).pipe(m(r=>JSON.parse(r)),ee(1))'),
    )
    for before, after in edits:
        if data.count(before) != 1:
            raise ValueError("Unexpected Zensical search loader")
        data = data.replace(before, after)
    if sha256(data) != TEXT_BUNDLE:
        raise ValueError("Unexpected patched Zensical search bundle")

    # A new URL prevents clients from reusing the original cached script.
    updated = scripts / f"bundle.{TEXT_BUNDLE[:8]}.min.js"
    with updated.open("xb") as out:
        out.write(data)
    old = f'assets/javascripts/{original.name}"></script>'.encode()
    new = f'assets/javascripts/{updated.name}"></script>'.encode()
    for page in site.rglob("*.html"):
        html = page.read_bytes()
        if html.count(old) != 1:
            raise ValueError("Unexpected Zensical bundle reference in " + page.name)
        page.write_bytes(html.replace(old, new))
    original.unlink()


def verify_theme():
    directory = DOCS / "theme"
    manifest = json.loads((directory / "manifest.json").read_text())
    if (manifest["target"] != "zensical" or manifest["targetVersion"] != "0.1.6"
            or manifest["modes"] != ["light", "dark"]):
        raise ValueError("Unexpected theme adapter identity")
    wanted = {"theme.css", "LICENSE", "CREDITS.md", "SOURCE-CREDITS.md",
              "mode-control.css", "zensical-mode-control.css", "zensical-mode-control.js",
              "README.md", "zensical-config.yml"}
    if {record["path"] for record in manifest["files"]} != wanted:
        raise ValueError("Unexpected theme export files")
    if {path.name for path in directory.iterdir()} != wanted | {"manifest.json"}:
        raise ValueError("Theme export contains unexpected files")
    if len(manifest["files"]) != len(wanted):
        raise ValueError("Duplicate theme file record")
    for record in manifest["files"]:
        path = directory / record["path"]
        data = path.read_bytes()
        if path.is_symlink() or len(data) != record["bytes"] or sha256(data) != record["sha256"]:
            raise ValueError("Theme export differs from pinned manifest: " + record["path"])
    return manifest


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.canonicals = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs.get("href"))
        if tag in {"a", "link", "script", "img", "source"}:
            value = attrs.get("href") or attrs.get("src")
            if value:
                self.links.append(value)


def check_site(site, expected_count):
    site = site.resolve(strict=True)
    pages = {path: Page(path) for path in site.rglob("*.html")}
    canonical = set()
    count = 0
    for path, page in pages.items():
        if path.name == "404.html":
            continue
        relative = path.relative_to(site).as_posix()
        if not relative.endswith("index.html"):
            raise ValueError("Unexpected documentation page: " + relative)
        url = BASE + relative.removesuffix("index.html")
        canonical.add(url)
        if page.canonicals != [url]:
            raise ValueError("Incorrect canonical for " + relative)
        for href in page.links:
            target = urlsplit(urljoin(url, href))
            if target.netloc != "plt.zevarix.com" or not target.path.startswith("/docs/"):
                continue
            if target.scheme != "https":
                raise ValueError("Insecure internal link: " + href)
            file = (site / unquote(target.path[len("/docs/"):])).resolve()
            if file.is_dir():
                file /= "index.html"
            if site not in file.parents or not file.is_file():
                raise ValueError("Broken documentation link: " + relative + " -> " + href)
            if target.fragment and file in pages and unquote(target.fragment) not in pages[file].ids:
                raise ValueError("Broken documentation anchor: " + relative + " -> " + href)
            count += 1
    entries = [element.text for element in ET.parse(site / "sitemap.xml").iter()
               if element.tag.endswith("}loc")]
    if len(entries) != expected_count or len(set(entries)) != expected_count or set(entries) != canonical:
        raise ValueError("Sitemap differs from canonical documentation pages")
    print(f"Verified {expected_count} canonical pages and {count} local links/assets/anchors")


def build(output):
    source = json.loads((DOCS / "source.json").read_text())
    version = source["version"]
    commit = source["commit"]
    tag_commit = git("rev-parse", "--verify", "refs/tags/v" + version + "^{commit}").decode().strip()
    if tag_commit != commit or pinned_blob(commit, "VERSION").decode().strip() != version:
        raise ValueError("Stable documentation source does not match the pinned release")
    config = json.loads((DOCS / "mkdocs.yml").read_text())
    if config["site_url"] != BASE or config["site_name"] != "Pantheon Local Tools · v" + version:
        raise ValueError("Documentation configuration disagrees with the selected release")
    pages = list(source_pages(config["nav"]))
    if len(pages) != len(set(pages)) or "index.md" not in pages:
        raise ValueError("Duplicate or missing documentation home")
    theme = verify_theme()
    fragment = yaml.safe_load((DOCS / "theme/zensical-config.yml").read_text())
    if set(fragment) != {"theme", "extra_css", "extra_javascript"}:
        raise ValueError("Unexpected adapter configuration keys")
    if fragment["extra_css"] != ["stylesheets/theme.css", "stylesheets/mode-control.css",
                                "stylesheets/zensical-mode-control.css"]:
        raise ValueError("Unexpected adapter styles")
    if fragment["extra_javascript"] != ["javascripts/zensical-mode-control.js"]:
        raise ValueError("Unexpected adapter scripts")
    # Keep the host navigation/content config; the verified adapter owns the
    # native palette, its media defaults and its optional bridge assets.
    config["theme"].update(fragment["theme"])
    config["extra_css"] = fragment["extra_css"]
    config["extra_javascript"] = fragment["extra_javascript"]
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("Choose a new documentation output directory outside the checkout")
    # Read and validate all required release documents before creating outputs.
    documents = {"index.md": (DOCS / "index.md").read_bytes()}
    for name in pages:
        if name == "index.md":
            continue
        path = PurePosixPath(name)
        if path.name != name or path.suffix != ".md":
            raise ValueError("Only explicitly named release Markdown pages are supported")
        data = pinned_blob(commit, "docs/" + name)
        if name == "apt-repository.md":
            # The installer is repository source, not a docs route.
            old = b"](../install-apt.sh)"
            if data.count(old) != 1:
                raise ValueError("Released installer source link changed; review it")
            data = data.replace(old, b"](https://github.com/zevarix/pantheon-local-tools/blob/"
                                + commit.encode() + b"/install-apt.sh)")
        documents[name] = data
    output.mkdir(parents=False, exist_ok=False)
    docdir = output / "docs"
    docdir.mkdir()
    for name, data in documents.items():
        (docdir / name).write_bytes(data)
    styles = docdir / "stylesheets"
    styles.mkdir()
    for filename in ("theme.css", "mode-control.css", "zensical-mode-control.css"):
        shutil.copyfile(DOCS / "theme" / filename, styles / filename)
    scripts = docdir / "javascripts"
    scripts.mkdir()
    shutil.copyfile(DOCS / "theme/zensical-mode-control.js", scripts / "zensical-mode-control.js")
    provenance = docdir / "theme-provenance"
    provenance.mkdir()
    for filename in ("LICENSE", "CREDITS.md", "SOURCE-CREDITS.md"):
        shutil.copyfile(DOCS / "theme" / filename, provenance / (filename.removesuffix(".md") + ".txt"))
    shutil.copyfile(DOCS / "theme/manifest.json", provenance / "manifest.json")
    (output / "mkdocs.yml").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    executable = Path(sys.executable).parent / "zensical"
    subprocess.run([str(executable), "build", "--strict", "--clean"], cwd=output, check=True)
    fix_search_loader(output / "site")
    check_site(output / "site", len(pages))
    print(f"Release v{version} ({commit}); Themes {theme['sourceCommit']}; local candidate only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    build(args.output)


if __name__ == "__main__":
    main()
