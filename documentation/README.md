# PLT documentation candidate

This directory owns the isolated Zensical documentation build, not the CLI,
product landing page or APT publication workflow. The canonical content is the
released repository Markdown. `source.json` pins the stable release and commit.
An explicit update to this pin is required when promoting another release.
Task-oriented editorial guides live under `guides/`; the `guides` mapping
in `source.json` explicitly binds every guide to the release commit it was
reviewed against. A version update requires re-reviewing each guide and
updating its pin. The builder rejects undeclared guides, missing navigation,
unsafe paths and attempts to shadow released reference pages. The released
Markdown remains intact. `index.md` is the site introduction and task index.

The conceptual diagrams are authored SVG sources under `diagrams/`, explicitly
pinned to the reviewed release by the `diagrams` mapping in `source.json`. The
builder copies them unchanged after checking the declaration, filename, release
pin, file size, and a narrow static SVG shape/text vocabulary. External
references, scripts, CSS and XML declarations are not supported. Keep the
accessible title/description and matching prose; update the authored SVG rather
than a generated image. No diagram renderer or network access is required to
build or read the documentation. For a visual review, render the SVG locally
(e.g. with an available SVG viewer) and inspect the built guide at its intended
widths and in both appearances.

## Build and inspect

Use Linux x86_64 with Python 3.12 for the current qualified dependency lock.
Fetch the named release tag into your source checkout, then use an isolated
virtual environment outside the repository. For example:

```sh
git fetch origin tag v0.2.5
python3.12 -m venv /tmp/plt-docs-venv
/tmp/plt-docs-venv/bin/python -m pip install --require-hashes --only-binary=:all: -r documentation/requirements-linux-py312.txt
/tmp/plt-docs-venv/bin/python documentation/build_docs.py --output /tmp/plt-docs-preview
```

The output directory must not already exist and must be outside the checkout.
It contains prepared Markdown and a checked `site/` subtree. The build verifies
the release identity, vendored adapter file hashes, strict Markdown links,
rendered internal links and canonical sitemap. It does not query Pantheon or
install PLT. Preview the built site at a local `/docs/` mount.

## Appearance

The Zensical export in `theme/` uses the approved Command Blue palette from
Zevarix Themes v2.0.0, pinned to its exact release commit in the manifest.
Command Blue preserves PLT's navy/cyan identity in both appearances. Keep the
original license, collection credits and manifest. Replace the complete export
as a unit when approving a different palette or adapter revision. The upstream optional Zensical bridge uses
the shared two-state sliding Light/Dark control and the platform's own
appearance state. The verified export supplies the palette configuration,
system-preference defaults and all three stylesheets plus the bridge script;
the builder merges these into the host configuration. Native controls remain
available if the bridge cannot load or its expected markup is unavailable.

## Search compatibility

Zensical UI 0.0.45 loads `search.json` through its
[search entry point](https://github.com/zensical/ui/blob/6c212680f9f3104384fa6cee1ce4c36c063eac4d/src/assets/javascripts/bundle.ts)
and [request helpers](https://github.com/zensical/ui/blob/6c212680f9f3104384fa6cee1ce4c36c063eac4d/src/assets/javascripts/browser/request/index.ts).
WebKit can reject the asynchronous Blob read during rapid navigation
([#188](https://github.com/zevarix/pantheon-local-tools/issues/188)).
After generation, `patch_search_bundle` requests text for the search index
and feeds it directly to the existing JSON parser. Other requests keep
their default response type. HTTP and parse failures still surface.

The search dialog also defines its own styles inside a shadow root. The
builder makes the results and compact filter panels opaque using their
existing palette colors. This keeps the underlying page from showing through
the results. The backdrop outside the dialog keeps its original dimming.

This temporary patch verifies the input and output SHA-256 digests and
requires a single matching script reference on every page, including
the error page. It gives the changed script a new content-based URL.
The installed package and shared theme remain untouched.

When upgrading the UI, review the loader and panel styles before changing
either digest. Retire the corresponding edits and bundle tests as upstream
resolves each problem. Keep the browser navigation and search
checks, updating the response-type assertion if the transport changes.
Run the checks against a fresh build in all three engines.

## Browser qualification

The read-only documentation CI builds one review artifact and tests that
exact artifact with the pinned Playwright Chromium, Firefox and WebKit
engines in separate ephemeral jobs. The regression helper comes from the
same Zevarix Themes revision as the adapter (see browser/PROVENANCE.md).
It checks system defaults, keyboard activation, explicit selection,
persistence, navigation, narrow layouts and native fallback. This is not
an exhaustive accessibility audit.

To reproduce the browser check with installed Playwright browsers:

    cd documentation/browser
    npm ci --ignore-scripts
    DOCS_SITE=/absolute/path/to/built/site node check-zensical-mode.mjs
    DOCS_SITE=/absolute/path/to/built/site node check-search.mjs

Set TEST_BROWSER to one engine if needed.

## Publication boundary

The documentation validator is read-only. It builds a pinned review artifact
and exercises all three browser engines. The single existing
`Publish APT Repository` workflow can call this validator, then compose the
qualified documentation artifact under `/docs/` in a separate non-signing job.
Only its existing deploy job receives Pages permissions. Pull requests can
only create review artifacts; they never deploy.

After review and explicit activation, the publisher's manual dispatch on
`main` supports three modes:

- `apt-and-docs` retains the existing verified stable-release package build
  and signing path. The documentation can lag the package version, but must
  be pinned to a stable release and clearly display that version; it may not
  describe a newer release than the package target.
- `docs-only` requires the requested package and pinned docs version to equal
  the current latest stable release. It reconstructs the established public
  APT layout from both the canonical and legacy HTTPS URLs, checks the
  documented archive primary fingerprint, both signatures and their identical
  signed Release bytes, SHA-256/SHA-512 indexes and every package digest.
  It also checks the product files against the reviewed source. This mode
  does not enter the signing job and does not depend on old CI artifacts.
- `docs-rollback` is an explicitly authorized manual recovery mode. It uses
  the same verified current public APT bytes, skips signing and the docs
  build, and prepares the APT-only site with the original README link and
  homepage-only sitemap. It does not roll back packages or keys. A later
  normal publication or docs-only dispatch can restore documentation.

The composer rejects unexpected archive files, collisions, unsafe paths,
wrong release labels and unrecognized sitemap routes. It preserves the
CSS, robots, IndexNow file, keyring and every signed byte. It changes only
the reviewed homepage "Read the docs" link to the canonical `/docs/` URL
and the root sitemap. All other homepage bytes remain unchanged. It accepts
either reviewed homepage variant and a prior combined sitemap, but only
replaces the `/docs/` namespace. Immediately before Pages packaging, both
docs-only and docs-rollback modes
rechecks the live signed inputs against the snapshot and confirms that main
and the latest stable tag have not advanced. All publications share the
existing serialized publisher concurrency group.

Local review of actual public inputs (new directories only):

    python3 -B documentation/compose_site.py snapshot-public /tmp/plt-public-input --version 0.2.5
    python3 -B documentation/compose_site.py compose /tmp/plt-public-input /tmp/plt-docs-preview/site /tmp/plt-combined-review --version 0.2.5 --docs-version 0.2.5
    python3 -B documentation/compose_site.py restore-apt-only /tmp/plt-public-input /tmp/plt-rollback-review --version 0.2.5
    python3 -B documentation/compose_site.py recheck-public /tmp/plt-public-input --version 0.2.5

The known layout is deliberately narrow; an unexpected publisher layout or
unpublished product-file change requires review instead of guessing.
The source landing page remains unchanged; only the composer changes its
documentation CTA when the combined artifact contains the docs subtree.
Preserve the last verified complete artifact before a cutover. The initial
APT-only rollback can also be reconstructed from current verified public
bytes; it does not depend on retained Actions artifacts. PR rehearsals
produce both combined and APT-only review artifacts without deploying.
For production recovery, explicitly authorize `docs-rollback` on the
existing publisher at current main and latest stable package version.
This removes the public docs subtree; verify canonical and legacy APT
availability, package/signature hashes, homepage link and sitemap afterward.
Do not use this operation to roll back packages. Recovery is temporary:
a subsequent normal publication can restore the docs, so coordinate the
next release before recovery. Native macOS/iOS Safari acceptance remains
distinct from Playwright WebKit.
