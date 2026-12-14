# PLT documentation candidate

This directory owns the isolated Zensical documentation build, not the CLI,
product landing page or APT publication workflow. The canonical content is the
released repository Markdown. `source.json` pins the stable release and commit.
An explicit update to this pin is required when promoting another release.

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

Set TEST_BROWSER to one engine if needed.

## Publication boundary

The documentation validation workflow builds a review artifact only. No Pages
permissions, signing secrets, automatic publication, APT files or product-home
changes are involved. A later approved integration must compose the verified
docs subtree into the existing single Pages artifact, preserve signed APT
metadata/packages/key bytes and compatibility URLs, avoid reserved-path
collisions and integrate sitemaps. Do not create a competing Pages deployment.
