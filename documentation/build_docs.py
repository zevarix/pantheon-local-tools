#!/usr/bin/env python3
"""Build a version-pinned, nonpublishing documentation candidate."""
import argparse
import hashlib
from html.parser import HTMLParser
import json
import re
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


def load_guides(source, pages, released_names):
    # Guides may explain a released CLI without changing the release tag.
    # Each guide must be explicitly named and re-reviewed when the pin moves.
    declared = source.get("guides", {})
    if not isinstance(declared, dict):
        raise ValueError("Invalid release-reviewed guide mapping")
    directory = DOCS / "guides"
    if directory.is_symlink():
        raise ValueError("Unsafe guide directory")
    if directory.exists() and not directory.is_dir():
        raise ValueError("Invalid guide directory")
    actual = {path.name for path in directory.iterdir()} if directory.is_dir() else set()
    if actual != set(declared):
        raise ValueError("Guide directory differs from declared release-reviewed guides")
    documents = {}
    for name, reviewed_commit in declared.items():
        if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.md", name)
                or name == "index.md" or name in released_names or name not in pages):
            raise ValueError("Guide must have a unique declared navigation path: " + name)
        if reviewed_commit != source["commit"]:
            raise ValueError("Guide must be reviewed against the pinned release: " + name)
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Unsafe guide file: " + name)
        documents[name] = path.read_bytes()
    return documents


def load_diagrams(source):
    """Copy only explicitly release-reviewed, self-contained static SVGs."""
    declared = source.get("diagrams", {})
    if not isinstance(declared, dict):
        raise ValueError("Invalid release-reviewed diagram mapping")
    directory = DOCS / "diagrams"
    if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
        raise ValueError("Unsafe diagram directory")
    actual = {path.name for path in directory.iterdir()} if directory.is_dir() else set()
    if actual != set(declared):
        raise ValueError("Diagram directory differs from declared release-reviewed diagrams")
    documents = {}
    for name, reviewed_commit in declared.items():
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*\.svg", name):
            raise ValueError("Invalid diagram name: " + name)
        if reviewed_commit != source["commit"]:
            raise ValueError("Diagram must be reviewed against the pinned release: " + name)
        path = directory / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("Unsafe diagram file: " + name)
        if path.stat().st_size > 65536:
            raise ValueError("Diagram exceeds static SVG size limit: " + name)
        data = path.read_bytes()
        validate_diagram(data, name)
        documents[name] = data
    return documents


def validate_diagram(data, name):
    # The authored diagrams need only geometric shapes and text. Keep the
    # published SVGs independent of scripts, CSS, references and remote assets.
    if len(data) > 65536:
        raise ValueError("Diagram exceeds static SVG size limit: " + name)
    try:
        text = data.decode("utf-8")
        if "<!" in text or "<?" in text:
            raise ValueError("SVG declarations are not supported: " + name)
        root = ET.fromstring(text)
    except (UnicodeError, ET.ParseError) as error:
        raise ValueError("Invalid diagram SVG: " + name) from error
    namespace = "{http://www.w3.org/2000/svg}"
    allowed_tags = {"svg", "title", "desc", "g", "rect", "path", "text"}
    allowed_attrs = {
        "id", "viewBox", "width", "height", "role", "aria-labelledby",
        "x", "y", "rx", "d", "fill", "stroke", "stroke-width",
        "stroke-linecap", "stroke-linejoin", "stroke-dasharray",
        "font-family", "font-size", "font-weight",
    }
    if root.tag != namespace + "svg":
        raise ValueError("Invalid diagram SVG root: " + name)
    for element in root.iter():
        if (not element.tag.startswith(namespace)
                or element.tag[len(namespace):] not in allowed_tags
                or (element is not root and element.tag == namespace + "svg")
                or not set(element.attrib) <= allowed_attrs):
            raise ValueError("Unsupported static SVG content: " + name)
        for attribute in ("fill", "stroke"):
            if attribute in element.attrib and not re.fullmatch(
                    r"none|#[0-9A-Fa-f]{6}", element.attrib[attribute]):
                raise ValueError("Unsupported static SVG paint: " + name)
    width = root.get("width", "")
    height = root.get("height", "")
    if (not re.fullmatch(r"[1-9][0-9]{0,3}", width)
            or not re.fullmatch(r"[1-9][0-9]{0,3}", height)
            or not (1 <= int(width) <= 2048 and 1 <= int(height) <= 2048)
            or root.get("viewBox") != "0 0 " + width + " " + height):
        raise ValueError("Invalid diagram dimensions: " + name)
    if root.get("role") != "img" or root.get("aria-labelledby") != "title desc":
        raise ValueError("Diagram requires an accessible title and description: " + name)
    for tag in ("title", "desc"):
        labels = root.findall(namespace + tag)
        if (len(labels) != 1 or labels[0].get("id") != tag
                or not (labels[0].text or "").strip()):
            raise ValueError("Diagram requires an accessible title and description: " + name)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# Zensical UI 0.0.45, src/assets/javascripts/{bundle,browser/request/index}.ts.
# Reassess the loader (#188) and search panel styles (#96) independently
# on upgrade. Never patch an unknown bundle.
SEARCH_BUNDLE = "6e080b7b7df8477b49ae576df2832c21685ffa5ad67fd218b80554e0db44b846"
PATCHED_BUNDLE = "c7b191f86dbae4d9a73bbd067c1b041cf20a7e698e163d9cb5d3fb8749cf4477"


def patch_search_bundle(site):
    """Load the index as text and keep page content out of search results."""
    scripts = site / "assets/javascripts"
    original = scripts / f"bundle.{SEARCH_BUNDLE[:8]}.min.js"
    data = original.read_bytes() if original.is_file() else b""
    if sha256(data) != SEARCH_BUNDLE:
        raise ValueError("Review the Zensical search fix for the new UI bundle")

    # jo is request(), m is map() and ee is shareReplay(). Keep the default
    # Blob response for every other caller, including HTML and XML requests.
    blur = b'-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);'
    edits = (
        (b'function jo(e,t){', b'function jo(e,t,asText=false){'),
        (b'n.responseType="blob"', b'n.responseType=asText?"text":"blob"'),
        (b'Ye(new URL("search.json",zn.base))',
         b'jo(new URL("search.json",zn.base),void 0,true).pipe(m(r=>JSON.parse(r)),ee(1))'),
        # The results and compact filter panels have their own shadow styles.
        # Leave the surrounding backdrop and secondary text alpha unchanged.
        (b'background-color:rgba(var(--color-background)/var(--alpha-light));' + blur,
         b'background-color:rgb(var(--color-background));'),
        (b'background-color:rgba(var(--color-background-subtle)/var(--alpha-light));' + blur,
         b'background-color:rgb(var(--color-background-subtle));'),
    )
    for before, after in edits:
        if data.count(before) != 1:
            raise ValueError("Unexpected Zensical search bundle")
        data = data.replace(before, after)
    if sha256(data) != PATCHED_BUNDLE:
        raise ValueError("Unexpected patched Zensical search bundle")

    # A new URL prevents clients from reusing the original cached script.
    updated = scripts / f"bundle.{PATCHED_BUNDLE[:8]}.min.js"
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
    released_names = set(git("ls-tree", "--name-only", commit + ":docs").decode().splitlines())
    guides = load_guides(source, pages, released_names)
    diagrams = load_diagrams(source)
    documents = {"index.md": (DOCS / "index.md").read_bytes(), **guides}
    for name in pages:
        if name in documents:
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
    if diagrams:
        diagram_dir = docdir / "diagrams"
        diagram_dir.mkdir()
        for name, data in diagrams.items():
            (diagram_dir / name).write_bytes(data)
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
    patch_search_bundle(output / "site")
    check_site(output / "site", len(pages))
    print(f"Release v{version} ({commit}); Themes {theme['sourceCommit']}; local candidate only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    build(args.output)


if __name__ == "__main__":
    main()
