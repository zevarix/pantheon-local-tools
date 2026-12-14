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

The documentation validator is read-only. It builds a pinned review artifact
and exercises all three browser engines. The single existing
`Publish APT Repository` workflow can call this validator, then compose the
qualified documentation artifact under `/docs/` in a separate non-signing job.
Only its existing deploy job receives Pages permissions. Pull requests can
only create review artifacts; they never deploy.

After review and explicit activation, the publisher's manual dispatch on
`main` supports two modes:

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

The composer rejects unexpected archive files, collisions, unsafe paths,
wrong release labels and unrecognized sitemap routes. It preserves the
landing page, CSS, robots, IndexNow file, keyring and every signed byte;
only the root sitemap is regenerated with the existing homepage and new
docs routes. It accepts a prior combined sitemap but only replaces the
`/docs/` namespace. Immediately before Pages packaging, docs-only mode
rechecks the live signed inputs against the snapshot and confirms that main
and the latest stable tag have not advanced. All publications share the
existing serialized publisher concurrency group.

Local review of actual public inputs (new directories only):

    python3 -B documentation/compose_site.py snapshot-public /tmp/plt-public-input --version 0.2.5
    python3 -B documentation/compose_site.py compose /tmp/plt-public-input /tmp/plt-docs-preview/site /tmp/plt-combined-review --version 0.2.5 --docs-version 0.2.5
    python3 -B documentation/compose_site.py recheck-public /tmp/plt-public-input --version 0.2.5

The known layout is deliberately narrow; an unexpected publisher layout or
unpublished product-file change requires review instead of guessing.
The docs-only path never replaces the product homepage; navigation changes
must be separately reviewed. Preserve the last verified complete artifact
before a cutover. If a rollback is needed, recover the reviewed complete
site through the same publisher with explicit authorization, not a second
Pages deployer or a key change. Rolling back packages is a separate decision.
Native macOS/iOS Safari acceptance remains distinct from Playwright WebKit.
