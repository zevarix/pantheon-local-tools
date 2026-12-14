#!/usr/bin/env python3
"""Compose and verify a single Pages artifact, without any signing authority."""
import argparse
import gzip
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener
import xml.etree.ElementTree as ET

ORIGIN = "https://plt.zevarix.com"
LEGACY = "https://zevarix.github.io/pantheon-local-tools"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
PUBLIC_FINGERPRINT = "B75C45FA9E87AF56D7677F5785AF0D1C6E64C3F2"
KEY = "pantheon-local-tools-archive-keyring.gpg"
RELEASE = "dists/stable/Release"
INRELEASE = "dists/stable/InRelease"
SIGNATURE = RELEASE + ".gpg"
INDEX = "dists/stable/main/binary-all/Packages"
INDEXES = {INDEX, INDEX + ".gz"}
ROOT_FILES = {
    "index.html", "apt-index.css", "robots.txt", "sitemap.xml",
    "9afcbbbd3f35a9d0829a54311c12ba52.txt",
}
SIGNED_FILES = {KEY, RELEASE, INRELEASE, SIGNATURE} | INDEXES
VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
PACKAGE_PREFIX = "pool/main/p/pantheon-local-tools/pantheon-local-tools_"
MAX_BYTES = 32 * 1024 * 1024
SOURCE_ROOT = Path(__file__).resolve().parent.parent
README_LINK = b'<a class="button button--quiet" href="https://github.com/zevarix/pantheon-local-tools/blob/main/README.md">Read the docs</a>'
DOCS_LINK = b'<a class="button button--quiet" href="https://plt.zevarix.com/docs/">Read the docs</a>'


def version_key(version):
    if not VERSION.fullmatch(version):
        raise ValueError("Expected stable numeric release version")
    return tuple(map(int, version.split(".")))


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def inventory(root):
    files, names = {}, set()
    if root.is_symlink() or not root.is_dir():
        raise ValueError("Expected a regular artifact directory")
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if (path.is_symlink() or not (path.is_dir() or path.is_file())
                or name.casefold() in names or "\\" in name
                or any(part in {".", ".."} or any(ord(c) < 32 for c in part)
                       for part in path.relative_to(root).parts)):
            raise ValueError("Unsafe or colliding artifact path: " + name)
        names.add(name.casefold())
        if path.is_file():
            files[name] = digest(path)
    return files


def new_output(output, *inputs):
    output = output.absolute()
    if output.exists() or output.is_symlink() or not output.parent.is_dir():
        raise ValueError("Choose a new output directory")
    output = output.resolve()
    for root in inputs:
        root = root.resolve(strict=True)
        if output == root or root in output.parents or output in root.parents:
            raise ValueError("Output must be separate from inputs")
    return output


def records(text):
    """Parse the RFC822-style Debian fields, rejecting ambiguous duplicates."""
    result, fields, current = [], {}, None
    for line in text.splitlines() + [""]:
        if not line:
            if fields:
                result.append(fields)
            fields, current = {}, None
        elif line[0].isspace():
            if current is None:
                raise ValueError("Unexpected continuation field")
            fields[current] += "\n" + line.strip()
        else:
            current, separator, value = line.partition(":")
            if not separator or not current or current in fields:
                raise ValueError("Invalid or duplicate Debian field")
            fields[current] = value.strip()
    return result


def check_bytes(path, size, expected, algorithm="sha256"):
    width = 64 if algorithm == "sha256" else 128
    if (not re.fullmatch(r"[0-9a-f]{" + str(width) + "}", expected)
            or size < 1 or size > MAX_BYTES or path.is_symlink()
            or not path.is_file() or path.stat().st_size != size
            or digest(path, algorithm) != expected):
        raise ValueError("Signed content mismatch: " + str(path.name))


def verified_release(root, fingerprint):
    """Verify both signatures bind the *same* Release file."""
    with tempfile.TemporaryDirectory(prefix="plt-public-key-") as directory:
        home = Path(directory)
        public = root / KEY
        info = subprocess.check_output(
            ["gpg", "--batch", "--homedir", directory, "--with-colons",
             "--show-keys", str(public)], text=True,
        )
        lines = [line.split(":") for line in info.splitlines()]
        primaries = [i for i, fields in enumerate(lines) if fields[0] == "pub"]
        if len(primaries) != 1:
            raise ValueError("Expected one archive primary key")
        actual = next(fields[9] for fields in lines[primaries[0]+1:] if fields[0] == "fpr")
        if actual != fingerprint:
            raise ValueError("Archive primary fingerprint mismatch")
        plain = home / "verified-release"
        args = ["gpgv", "--homedir", directory, "--keyring", str(public)]
        subprocess.run(args + ["--output", str(plain), str(root / INRELEASE)], check=True)
        subprocess.run(args + [str(root / SIGNATURE), str(root / RELEASE)], check=True)
        if plain.read_bytes() != (root / RELEASE).read_bytes():
            raise ValueError("InRelease and detached Release disagree")
    fields, = records((root / RELEASE).read_text(encoding="utf-8"))
    if (fields.get("Origin") != "Pantheon Local Tools"
            or fields.get("Suite") != "stable" or fields.get("Codename") != "stable"
            or fields.get("Architectures") != "all" or fields.get("Components") != "main"):
        raise ValueError("Unexpected signed archive identity")
    checks = {}
    for algorithm in ("SHA256", "SHA512"):
        rows = {}
        for row in fields[algorithm].splitlines():
            if not row.strip():
                continue
            expected, count, name = row.split()
            full = "dists/stable/" + name
            if full not in INDEXES or full in rows:
                raise ValueError("Unexpected or duplicate signed index")
            rows[full] = (int(count), expected)
        if set(rows) != INDEXES:
            raise ValueError("Incomplete signed index")
        checks[algorithm.lower()] = rows
    return checks


def verified_packages(root, checks, version):
    for algorithm, rows in checks.items():
        for path, (size, expected) in rows.items():
            check_bytes(root / path, size, expected, algorithm)
    if gzip.decompress((root / (INDEX + ".gz")).read_bytes()) != (root / INDEX).read_bytes():
        raise ValueError("Compressed package index differs")
    packages = {}
    versions = set()
    for fields in records((root / INDEX).read_text(encoding="utf-8")):
        name, package_version = fields["Filename"], fields["Version"]
        version_key(package_version)
        if (fields["Package"] != "pantheon-local-tools" or fields["Architecture"] != "all"
                or name != PACKAGE_PREFIX + package_version + "_all.deb"
                or package_version in versions):
            raise ValueError("Unexpected or duplicate signed package")
        size, expected = int(fields["Size"]), fields["SHA256"]
        if size < 1 or size > MAX_BYTES or not re.fullmatch(r"[0-9a-f]{64}", expected):
            raise ValueError("Invalid signed package digest/size")
        versions.add(package_version)
        packages[name] = (size, expected)
    if not versions or max(versions, key=version_key) != version:
        raise ValueError("Signed archive candidate differs from requested version")
    return packages


def verify_archive(root, version, fingerprint=PUBLIC_FINGERPRINT):
    files = inventory(root)
    packages = verified_packages(root, verified_release(root, fingerprint), version)
    if set(files) != ROOT_FILES | SIGNED_FILES | set(packages):
        raise ValueError("Unexpected archive inventory; review the publisher layout")
    for name, (size, expected) in packages.items():
        check_bytes(root / name, size, expected)
    return packages


def sitemap(path, docs_only=False):
    root = ET.parse(path).getroot()
    if root.tag != NS + "urlset":
        raise ValueError("Invalid sitemap")
    urls = {}
    for item in root:
        nodes = item.findall(NS + "loc")
        if item.tag != NS + "url" or len(nodes) != 1 or not nodes[0].text:
            raise ValueError("Invalid sitemap entry")
        loc = nodes[0].text
        if (loc in urls or not (loc == ORIGIN + "/" and not docs_only
                or re.fullmatch(re.escape(ORIGIN) + r"/docs/(?:[a-z0-9-]+/)*", loc))):
            raise ValueError("Invalid or duplicate sitemap URL: " + loc)
        urls[loc] = item
    if not docs_only and ORIGIN + "/" not in urls:
        raise ValueError("Missing product homepage")
    return urls


def homepage(data, docs_enabled):
    """Only change the single reviewed documentation CTA; preserve all other bytes."""
    if data.count(README_LINK) + data.count(DOCS_LINK) != 1:
        raise ValueError("Expected one recognized homepage documentation link")
    return data.replace(README_LINK, DOCS_LINK) if docs_enabled else data.replace(DOCS_LINK, README_LINK)


def prepare_archive(archive, output, version, fingerprint=PUBLIC_FINGERPRINT, docs=None):
    if archive.is_symlink() or (docs is not None and docs.is_symlink()):
        raise ValueError("Unsafe artifact root")
    inputs = (archive,) if docs is None else (archive, docs)
    output = new_output(output, *inputs)
    archive = archive.resolve(strict=True)
    if any(path.name.casefold() == "docs" for path in archive.iterdir()):
        raise ValueError("Reserved /docs/ path already present")
    before = inventory(archive)
    verify_archive(archive, version, fingerprint)
    return archive, output, before


def compose(archive, docs, output, version, docs_version, fingerprint=PUBLIC_FINGERPRINT):
    if version_key(docs_version) > version_key(version):
        raise ValueError("Documentation cannot describe a newer release")
    archive, output, before = prepare_archive(archive, output, version, fingerprint, docs)
    docs = docs.resolve(strict=True)
    docs_files = inventory(docs)
    old_urls = sitemap(archive / "sitemap.xml")
    doc_urls = sitemap(docs / "sitemap.xml", docs_only=True)
    expected = {ORIGIN + "/docs/" + name.removesuffix("index.html")
                for name in docs_files if name.endswith("index.html")}
    if not {"index.html", "sitemap.xml"} <= set(docs_files) or set(doc_urls) != expected:
        raise ValueError("Incomplete documentation sitemap")
    if f"Stable release v{docs_version}." not in (docs / "index.html").read_text(encoding="utf-8"):
        raise ValueError("Documentation release label differs from pin")
    linked_homepage = homepage((archive / "index.html").read_bytes(), True)
    # The existing root sitemap may already include a prior docs subtree.
    # Replace only that known namespace; never discard other product routes.
    shutil.copytree(archive, output)
    shutil.copytree(docs, output / "docs")
    (output / "index.html").write_bytes(linked_homepage)
    ET.register_namespace("", NS[1:-1])
    merged = ET.Element(NS + "urlset")
    merged.append(old_urls[ORIGIN + "/"])
    merged.extend(doc_urls[url] for url in sorted(doc_urls))
    ET.indent(merged)
    ET.ElementTree(merged).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    after = inventory(output)
    if (set(after) != set(before) | {"docs/" + p for p in docs_files}
            or any(after[p] != sha for p, sha in before.items() if p not in {"index.html", "sitemap.xml"})
            or (output / "index.html").read_bytes() != linked_homepage
            or any(after["docs/" + p] != sha for p, sha in docs_files.items())
            or inventory(archive) != before or inventory(docs) != docs_files):
        raise ValueError("Composition changed protected input bytes")
    if set(sitemap(output / "sitemap.xml")) != {ORIGIN + "/"} | set(doc_urls):
        raise ValueError("Combined sitemap mismatch")
    print(f"Verified {len(before)-2} unchanged archive files, {len(docs_files)} docs files, "
          f"{len(doc_urls)+1} canonical URLs; only homepage docs link and root sitemap updated")


def restore_apt_only(archive, output, version):
    """Prepare a separate APT-only recovery artifact from the current signed bytes."""
    archive, output, before = prepare_archive(archive, output, version)
    restored_home = homepage((archive / "index.html").read_bytes(), False)
    source_map = SOURCE_ROOT / "packaging/debian/sitemap.xml"
    if set(sitemap(source_map)) != {ORIGIN + "/"}:
        raise ValueError("Unreviewed APT-only recovery source")
    sitemap(archive / "sitemap.xml")
    shutil.copytree(archive, output)
    (output / "index.html").write_bytes(restored_home)
    shutil.copyfile(source_map, output / "sitemap.xml")
    after = inventory(output)
    if (set(after) != set(before)
            or any(after[p] != sha for p, sha in before.items() if p not in {"index.html", "sitemap.xml"})
            or (output / "index.html").read_bytes() != restored_home
            or (output / "sitemap.xml").read_bytes() != source_map.read_bytes()
            or inventory(archive) != before):
        raise ValueError("Recovery changed protected input bytes")
    print(f"Prepared APT-only recovery: {len(before)-2} unchanged archive files; no docs subtree")


class PublicRedirect(HTTPRedirectHandler):
    def __init__(self, allowed):
        self.allowed = allowed

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if newurl not in self.allowed:
            raise ValueError("Unexpected public archive redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_public(relative):
    path = quote(relative, safe="/")
    urls = [base + "/" + path for base in (ORIGIN, LEGACY)]
    opener = build_opener(PublicRedirect(set(urls)))
    copies = []
    for url in urls:
        with opener.open(Request(url, headers={"Cache-Control": "no-cache",
                                                "User-Agent": "PLT-publication-validation"}), timeout=30) as response:
            if response.geturl() not in urls or response.status != 200:
                raise ValueError("Unexpected public response")
            data = response.read(MAX_BYTES + 1)
            if not data or len(data) > MAX_BYTES:
                raise ValueError("Unexpected public file size")
            copies.append(data)
    if copies[0] != copies[1]:
        raise ValueError("Canonical and legacy archive differ: " + relative)
    return copies[0]


def snapshot_public(output, version, review_only=False):
    """Reconstruct the known publisher layout from current public signed bytes."""
    output = new_output(output, SOURCE_ROOT)
    output.mkdir()
    def retrieve(name):
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(fetch_public(name))
    for name in sorted(ROOT_FILES | {KEY, RELEASE, INRELEASE, SIGNATURE}):
        retrieve(name)
    checks = verified_release(output, PUBLIC_FINGERPRINT)
    for name in sorted(INDEXES):
        retrieve(name)
    packages = verified_packages(output, checks, version)
    for name in sorted(packages):
        retrieve(name)
    verify_archive(output, version)
    sitemap(output / "sitemap.xml")
    # Docs-only dispatch cannot silently roll forward unrelated product changes.
    # The established publisher owns this fixed root layout.
    if not review_only:
        for name in sorted(ROOT_FILES - {"sitemap.xml"}):
            source = "apt-index.html" if name == "index.html" else name
            reviewed = (SOURCE_ROOT / "packaging/debian" / source).read_bytes()
            actual = (output / name).read_bytes()
            # Both reviewed homepage variants are allowed; no other product edits.
            allowed = (reviewed, homepage(reviewed, True)) if name == "index.html" else (reviewed,)
            if actual not in allowed:
                raise ValueError("Live product files differ from reviewed source: " + name)
    for name in (KEY, RELEASE, INRELEASE, SIGNATURE):
        if (output / name).read_bytes() != fetch_public(name):
            raise ValueError("Public signing state changed during snapshot")
    print(f"Verified live snapshot: {len(packages)} signed packages at both public URLs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("compose")
    make.add_argument("archive", type=Path)
    make.add_argument("docs", type=Path)
    make.add_argument("output", type=Path)
    make.add_argument("--version", required=True)
    make.add_argument("--docs-version", required=True)
    make.add_argument("--fingerprint", default=PUBLIC_FINGERPRINT,
                      help="Only CI PR dry runs use an ephemeral signer")
    live = sub.add_parser("snapshot-public")
    live.add_argument("output", type=Path)
    live.add_argument("--version", required=True)
    live.add_argument("--review-only", action="store_true",
                      help="PR-only preview of existing live root files even if the PR changes them")
    rollback = sub.add_parser("restore-apt-only")
    rollback.add_argument("archive", type=Path)
    rollback.add_argument("output", type=Path)
    rollback.add_argument("--version", required=True)
    recheck = sub.add_parser("recheck-public")
    recheck.add_argument("snapshot", type=Path)
    recheck.add_argument("--version", required=True)
    args = parser.parse_args()
    if args.command == "compose":
        compose(args.archive, args.docs, args.output, args.version, args.docs_version, args.fingerprint)
    elif args.command == "snapshot-public":
        snapshot_public(args.output, args.version, args.review_only)
    elif args.command == "restore-apt-only":
        restore_apt_only(args.archive, args.output, args.version)
    else:
        with tempfile.TemporaryDirectory(prefix="plt-public-recheck-") as directory:
            candidate = Path(directory) / "archive"
            snapshot_public(candidate, args.version)
            if inventory(candidate) != inventory(args.snapshot):
                raise ValueError("Public archive changed since the reviewed snapshot")
        print("Public archive remains byte-identical")


if __name__ == "__main__":
    main()
