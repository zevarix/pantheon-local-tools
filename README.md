# Pantheon Local Tools

[![Validate](https://github.com/zevarix/pantheon-local-tools/actions/workflows/validate.yml/badge.svg?branch=main)](https://github.com/zevarix/pantheon-local-tools/actions/workflows/validate.yml)
[![Latest release](https://img.shields.io/github/v/release/zevarix/pantheon-local-tools?display_name=tag)](https://github.com/zevarix/pantheon-local-tools/releases/latest)
[![License: MIT](https://img.shields.io/github/license/zevarix/pantheon-local-tools)](LICENSE)

**[Project website](https://plt.zevarix.com/)** · [Documentation](https://plt.zevarix.com/docs/) · [Latest release](https://github.com/zevarix/pantheon-local-tools/releases/latest) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

Pantheon Local Tools is a free, open-source CLI for safer, repeatable Pantheon local-development workflows across **DDEV** and **Lando**.

It is designed to replace machine-specific glue scripts without taking ownership away from Pantheon, Terminus, Git, or the local provider. The shared Pantheon/Terminus core stays provider-neutral, project-owned DDEV/Lando configuration remains authoritative, and ambiguous or destructive situations fail instead of guessing.

The public release line has completed real-provider and real-host validation on macOS, Linux/hosted Ubuntu, and Windows through WSL2. See [`docs/real-integration-validation.md`](docs/real-integration-validation.md) for the evidence model and [`docs/compatibility.md`](docs/compatibility.md) for the supported `0.2.x` contract.

## Quick start

### Prerequisites

Install the tools required by the workflows you intend to use:

- **Git** and **Bash**;
- **Terminus**, authenticated before commands that query Pantheon; and
- at least one supported local provider: **DDEV** or **Lando**.

Pantheon remains authoritative for Terminus installation and authentication:

- [Install and Update Terminus](https://docs.pantheon.io/terminus/install)
- [Create and manage machine tokens](https://docs.pantheon.io/machine-tokens)

Pantheon Local Tools does not store Pantheon machine tokens.

### Install

The latest GitHub release is the published package version. Source on `main` may be newer between releases.

#### macOS with Homebrew

```bash
brew install zevarix/tap/pantheon-local-tools
```

#### Debian, Ubuntu, or WSL

```bash
curl -fsSL https://raw.githubusercontent.com/zevarix/pantheon-local-tools/main/install-apt.sh | bash
```

The helper verifies the published archive fingerprint before installing the dedicated APT keyring/source and package. See [`docs/apt-repository.md`](docs/apt-repository.md) for the manual/auditable setup and trust model.

#### Portable clone install

```bash
git clone https://github.com/zevarix/pantheon-local-tools.git
cd pantheon-local-tools
./install.sh
```

The portable installer links both `pantheon-local` and the shorter `plt` into `~/.local/bin` by default. It also appends a small, marked shell-navigation hook (and portable bin path) to the current Bash or zsh startup files so new terminals work automatically. Existing startup content is preserved, and repeated installs do not duplicate the hook. Set `PANTHEON_LOCAL_BIN_DIR` to choose another destination. Both names execute the same CLI and share configuration.

Verify the installation and discover the command surface with:

```bash
pantheon-local --version
plt --version
plt help
```

### Automatic terminal navigation after Multidev checkout

In an initialized **interactive Bash or zsh terminal**, successful
`plt multidev SITE.ENV`, `plt multidev SITE.ENV --setup`, and
`plt multidev create SITE.SOURCE ENV` leave you **inside the newly created
local checkout**. No follow-up `cd` or manual `source` command is needed.
Dry runs, failures, cancellation, and noninteractive use never navigate.

PLT registers the shell function automatically during portable installation,
guided `pantheon-local config init`, or the first successful interactive
Multidev operation. On Homebrew and APT installations, the package manager
itself does not edit your personal startup files. The first interactive
setup/Multidev command adds a small, identifiable hook to the appropriate
`~/.zshrc` or Bash startup file. **Open a new terminal once after initial
registration**—a child executable cannot change an already-running parent's
shell functions or directory. Thereafter it works automatically in each new
terminal, including after package upgrades.

The startup hook resolves the installed PLT at runtime, so it follows
Homebrew/APT upgrades without hard-coded versioned paths. No `eval`, no
untrusted output parsing, and no automatic shell startup changes during
`--version`, dry runs, or noninteractive commands.

You can inspect or manage the startup hook with
`pantheon-local shell path`, `pantheon-local shell install`, and
`pantheon-local shell remove`. See [Multidev workflows](docs/multidev.md).

### Configure and try a Multidev checkout

For guided first-run setup, run:

```bash
pantheon-local config init
```

The setup uses the current effective checkout root/provider values, lets you choose `auto`, DDEV, or Lando, summarizes the result, and confirms before writing. Before checkout/bootstrap work, run the read-only doctor to validate local tools, Terminus authentication, routing, provider prerequisites, and any existing canonical checkouts:

```bash
pantheon-local doctor
```

Doctor reports PASS/INFO/WARN/FAIL checks with the smallest known next action. Diagnosis is read-only; in an interactive terminal Doctor can offer explicitly confirmed repairs that delegate to existing PLT commands, then rerun diagnostics. See [`docs/doctor.md`](docs/doctor.md) and [`docs/interaction.md`](docs/interaction.md).

Experienced users and scripts can configure one or both values without prompts:

```bash
pantheon-local config init --root ~/sites/pantheon --provider ddev
```

The granular configuration commands remain available when you want direct control:

```bash
pantheon-local config set root ~/sites/pantheon
pantheon-local config set provider ddev
```

Optional Pantheon Tag profiles describe strategy-aware configuration workflows without hard-coding organization names or config paths:

```bash
pantheon-local config tag set 'Example Group' example-group
pantheon-local config tag profile set 'Example Group' config-strategy full-export
pantheon-local config tag profile set 'Example Group' config-path config/project-export
```

See [`docs/configuration.md`](docs/configuration.md) for the Git-compatible profile contract, including `full-export` versus `overlay-delta` semantics.

Populate a canonical Pantheon Dev checkout without starting a provider or pulling data:

```bash
pantheon-local checkout SITE.dev --dry-run
pantheon-local checkout SITE.dev
```

Populate a configured estate or Tag-selected subset:

```bash
pantheon-local checkout dev --all --dry-run
pantheon-local checkout dev --tag 'Example Group'
```

Existing clean canonical checkouts are updated only through the explicit sync surface:

```bash
pantheon-local checkout sync SITE.dev
pantheon-local checkout sync --tag 'Example Group'
```

See [`docs/checkout.md`](docs/checkout.md) for routing, classification, structured results, and fast-forward safety.

Inspect local/Pantheon drift across one site, all accessible sites, or configured Tag-selected subsets without mutating anything:

```bash
pantheon-local estate status SITE
pantheon-local estate status --all
pantheon-local estate status --tag 'Example Group'
```

The overview joins canonical local Git/provider state with Terminus-backed Dev/Test/Live code identities. See [`docs/estate-status.md`](docs/estate-status.md).

Resolve a real existing Pantheon Multidev without changing the filesystem:

```bash
pantheon-local multidev SITE.ENV --dry-run
```

When the plan is correct, create the isolated local checkout:

```bash
pantheon-local multidev SITE.ENV --provider ddev --start
```

To initialize a **fresh isolated checkout** in the same invocation, opt into the existing Drupal setup pipeline. The initial local database import defaults to the named Multidev, or a different source can be explicitly selected without pulling code or files:

```bash
pantheon-local multidev SITE.ENV --provider lando --setup --dry-run
pantheon-local multidev SITE.ENV --provider lando --setup
pantheon-local multidev SITE.ENV --provider lando --setup --database-source live
```

Setup starts the provider, runs provider-owned Composer, imports the local database, runs Drush updates, and rebuilds caches. An existing checkout is never overwritten; failures retain the new checkout for diagnosis. See [Multidev workflows](docs/multidev.md).

To create a **new remote Pantheon Multidev** from an existing source environment, use the separate explicit remote-write command and inspect its plan first:

```bash
pantheon-local multidev create SITE.SOURCE NEW_ENV --provider ddev --dry-run
pantheon-local multidev create SITE.SOURCE NEW_ENV --provider ddev --start
```

Interactive creation confirms before the remote write; automation must supply `--yes`. The existing `pantheon-local multidev SITE.ENV` command remains clone-only and never creates a missing remote environment. See [`docs/multidev.md`](docs/multidev.md).

Use `lando` instead of `ddev` when that is the project/provider you want.

For a PLT-managed Drupal checkout, inspect the bootstrap plan before replacing local database data:

```bash
cd /path/to/the/checkout
pantheon-local setup --dry-run
```

Then run the provider-aware Drupal bootstrap explicitly:

```bash
pantheon-local setup
```

Setup starts the selected provider, runs Composer inside that provider, reuses the guarded database-only pull from the checkout's recorded Pantheon environment, then runs `drush updb -y` and `drush cr`. See [`docs/setup.md`](docs/setup.md) for its mutation and retry contract.

To sign in after the final cache rebuild, add `--open-login` to the setup command you already plan to run. Choose one of these alternatives. Both import a database.

```bash
plt setup --open-login
plt multidev example-site.feature --setup --database-source live --open-login
```

PLT checks that the one-time login points to the running local checkout before opening the [configured browser](docs/configuration.md#login-browser). A failed login leaves the completed setup intact. Use `--dry-run` to preview without generating a login.

Inspect the recorded Tag profile's configuration boundary without exporting anything:

```bash
pantheon-local readiness
```

For `full-export`, readiness uses the configured path, verifies it against Drupal's runtime config-sync path, reports `drush config:status`, Config Ignore module state when detectable, and the Git working tree. Differences are review states rather than automatic failures.

For `overlay-delta`, readiness validates that the configured protected partial path exists and remains inside the project root, reports Git state, performs no provider/Drush call, and exits nonzero with `Owning validation: unavailable` rather than inventing drift/readiness semantics. Missing YAML, directory size, and file count are not treated as drift. Neither strategy performs `drush cex` / `config:export`. See [`docs/readiness.md`](docs/readiness.md).

When a `full-export` readiness review is complete and you deliberately want to mutate tracked configuration files, use the separate export command:

```bash
pantheon-local config export
```

Interactive use confirms before mutation. Automation must supply `--yes`. The configured export path must be Git-clean before export, `overlay-delta` is refused, and PLT never stages, commits, pushes, or modifies a remote Pantheon environment. See [`docs/config-export.md`](docs/config-export.md).

## Commands

Run `pantheon-local help` or `pantheon-local --help` for the complete in-tool command reference.

```text
pantheon-local help
pantheon-local --help
pantheon-local help config tag profile set

pantheon-local shell path
pantheon-local shell install [--shell zsh|bash] [--bin-dir DIR]
pantheon-local shell remove [--shell zsh|bash]

pantheon-local config init [--root PATH] [--provider auto|ddev|lando]
pantheon-local config path
pantheon-local config get KEY
pantheon-local config set KEY VALUE
pantheon-local config unset KEY
pantheon-local config list
pantheon-local config tag get TAG
pantheon-local config tag set TAG DIRECTORY
pantheon-local config tag unset TAG
pantheon-local config tag list
pantheon-local config tag prefer set PREFERRED OTHER
pantheon-local config tag prefer unset PREFERRED OTHER
pantheon-local config tag prefer list
pantheon-local config tag profile get TAG PROPERTY
pantheon-local config tag profile set TAG PROPERTY VALUE
pantheon-local config tag profile unset TAG PROPERTY
pantheon-local config tag profile list [TAG]
pantheon-local config export [--provider ddev|lando] [--yes]

pantheon-local checkout SITE.dev [--dry-run] [--format default|json] [--record FILE]
pantheon-local checkout dev (--all | --tag TAG [--tag TAG ...]) [OPTIONS]
pantheon-local checkout sync SITE.dev [OPTIONS]
pantheon-local checkout sync (--all | --tag TAG [--tag TAG ...]) [OPTIONS]

pantheon-local estate status SITE|--all|--tag TAG [OPTIONS]

pantheon-local doctor [--timing] [--format default|json] [--record FILE]

pantheon-local multidev SITE.ENV
  --provider ddev|lando
  --group NAME
  --dry-run
  --start
  --setup
  --database-source ENV

pantheon-local multidev create SITE.SOURCE NEW_ENV
  --provider ddev|lando
  --group NAME
  --dry-run
  --start
  --yes

pantheon-local provider init --provider ddev|lando [--dry-run]
  --docroot RELATIVE_PATH
  --project-type drupal7|drupal8|drupal9|drupal10|drupal11|drupal12

pantheon-local setup
  --provider ddev|lando
  --database-source ENV
  --dry-run

pantheon-local readiness
  --provider ddev|lando

pantheon-local pull ENV
  --database-only
  --files-only
  --provider ddev|lando

pantheon-local status [--format default|json] [--record FILE]
pantheon-local version
pantheon-local --version
```

The top-level help lists all public commands, with focused help for
options and safety details. `plt` is a shorter name for `pantheon-local`;
both accept the same commands and options and share configuration. Every public
command accepts `-h` or `--help` before required arguments. For example,
`plt help multidev` opens focused help without running the operation.
Interactive help uses shared terminal styling, wraps to terminal width, and aligns
continued option descriptions (tested at 60, 80, and 120 columns). `NO_COLOR`
and `TERM=dumb` use the same readable wrapping without ANSI escapes. Piped or
redirected help remains byte-for-byte plain text, with no cursor control or
changes to JSON/operation-record output. For example:

```bash
pantheon-local help multidev
pantheon-local config tag prefer set --help
pantheon-local shell install -h
```

Focused help remains available for nontrivial commands, for example `pantheon-local config help`, `pantheon-local config tag profile --help`, `pantheon-local config export --help`, `pantheon-local checkout --help`, `pantheon-local estate status --help`, `pantheon-local doctor --help`, `pantheon-local multidev --help`, `pantheon-local multidev create --help`, `pantheon-local provider init --help`, `pantheon-local setup --help`, `pantheon-local readiness --help`, `pantheon-local pull --help`, and `pantheon-local status --help`.

## Core workflows

### First-run doctor and diagnostics

`pantheon-local doctor` is the first-run/troubleshooting gate. Its diagnosis phase is read-only and checks PLT version/config path, Git, checkout root, configured provider prerequisites, Terminus installation/authentication, accessible sites/Tags, route ambiguity, canonical Dev Git access, missing/invalid checkouts, and checkout-local provider/metadata consistency.

PASS/INFO/WARN checks keep exit `0`; FAIL checks use the shared unsafe/ambiguous/authority/operation categories and retain per-check next-action/remediation metadata in JSON. `--timing` adds whole-second duration evidence for external per-site reads to progress diagnostics on stderr only; it does not add timeouts, concurrency, JSON fields, or record fields. Interactive Doctor may offer PLT-managed fixes after explicit consent; it delegates mutations to the existing owning command, previews when available, never guesses ambiguous choices, verifies local route preference against the observed Tag membership, and offers a fresh full scan only after explicit confirmation. JSON/record/non-TTY machine surfaces remain prompt-free. See [`docs/doctor.md`](docs/doctor.md) and [`docs/interaction.md`](docs/interaction.md).

### Canonical Dev checkout and sync

`pantheon-local checkout` populates canonical Pantheon Dev source checkouts from Terminus-backed site/Tag/environment/Git discovery. It routes through the configured root and Tag mappings, classifies existing destinations as CLONE/CURRENT/UPDATE/SKIP/BLOCKED, and supports deterministic `--all` or repeatable `--tag` estate selection.

Normal checkout creates only missing destinations. Existing clean behind checkouts are never moved implicitly; `pantheon-local checkout sync ...` is the explicit fast-forward-only update boundary. Dirty, occupied, wrong-origin, wrong-branch, ahead, or diverged state is preserved and reported rather than reset.

Checkout/sync never starts a provider, pulls data, runs Composer/Drush, exports config, commits/pushes Git, or mutates Pantheon. JSON plans/results and no-overwrite operation records use the shared structured-output contract. See [`docs/checkout.md`](docs/checkout.md).

### Estate status and drift overview

`pantheon-local estate status` is a read-only built-in view that joins Terminus-owned Pantheon environment/code facts with canonical local checkout Git/provider state. It supports one site, `--all`, or repeatable configured `--tag` selection and reports current/missing/behind/ahead/diverged/dirty/review/unavailable states without starting a provider or changing a checkout.

Dev/Test/Live code identity comes from Terminus `env:code-log`; canonical Dev repository comparison uses the Terminus-provided Git URL plus isolated Git inspection. Drift is information and can still exit successfully; nonzero categories are reserved for incomplete authority/routing/inspection state. JSON and no-overwrite operation records use the shared structured-output contract. See [`docs/estate-status.md`](docs/estate-status.md).

### Multidev checkouts and guarded remote creation

`pantheon-local multidev SITE.ENV` clones an **existing** Pantheon Multidev into an isolated local checkout. It does not create, delete, or mutate the remote Pantheon environment.

The clone-only command resolves the authoritative Git URL through Terminus, applies user-configured Pantheon Tag routing when present, refuses occupied destinations, configures the selected local provider additively, and finalizes the checkout only after local setup succeeds. `--dry-run` resolves and prints the plan without cloning; `--start` is explicit and continues to mean provider start only.

`pantheon-local multidev create SITE.SOURCE NEW_ENV` is a separate explicit remote-write boundary. It validates Terminus authentication, source existence, target absence, current Pantheon Multidev naming constraints, and local settings that can be established before mutation. A real run confirms interactively unless `--yes` was supplied, invokes documented Terminus Multidev creation, verifies the new environment is visible, and then hands off to the existing transactional clone-only path rather than duplicating checkout/provider logic.

Pantheon's default Multidev creation clones the source environment's database and files. `multidev create --dry-run` performs only read-oriented validation/planning and never invokes remote creation or local checkout. If remote creation succeeds but local checkout/provider start fails, PLT deliberately preserves the remote environment and reports the clone-only retry command; it never automatically deletes or recreates the remote Multidev.

See [`docs/multidev.md`](docs/multidev.md) for the full checkout, creation, naming, confirmation, failure/retry, and provider safety contract.

### Drupal checkout setup

For an existing PLT-managed canonical Dev checkout with no base provider recipe, `pantheon-local provider init --provider ddev|lando --dry-run` previews a create-only initialization. Run `provider init` without `--dry-run` only after reviewing the plan; interactive Doctor can offer that initializer with an additional default-No confirmation. Neither path implicitly starts Docker, runs Composer, or imports data. See [`docs/local-provider-architecture.md`](docs/local-provider-architecture.md).

`pantheon-local setup` bootstraps an existing **PLT-managed Drupal checkout** using the Pantheon environment recorded when the checkout was created. It refuses to infer that source from the Git branch or silently substitute Live.

The required order is provider start → provider-owned `composer install` → existing guarded `pull --database-only` → provider-owned `drush updb -y` → provider-owned `drush cr`. The pipeline stops on the first failed mutating step and records the failed/current/completed bootstrap step in checkout-local PLT state.

`--dry-run` performs local preflight and prints the exact plan without starting the provider, running Composer/Drush, pulling data, or changing bootstrap state. A real setup run is explicitly local and mutating: Composer may access the network and run project scripts, the local database is replaced from the recorded Pantheon environment, and Drush updates local database/cache state.

Setup does not pull files or Git code, export Drupal configuration, push to Pantheon, or rewrite provider-owned base configuration. `multidev --start` remains start-only; setup is a separate command.

See [`docs/setup.md`](docs/setup.md) for provider mappings, preflight, failure/retry behavior, upstream references, and state fields.

### Drupal configuration readiness

`pantheon-local readiness` is a standalone, strategy-aware inspection for the current PLT-managed checkout. The recorded Tag must declare either `config-strategy=full-export` or `config-strategy=overlay-delta` plus a configured `config-path`.

For `full-export`, readiness does not start/rebuild the provider. It uses provider-owned Drush to verify that Drupal's runtime config-sync path corresponds to the configured profile path, inspect active-versus-exported configuration differences, and detect whether Config Ignore is enabled when that module-state query is available. It also compares Git state before and after delegated inspection so a supposedly read-only command cannot silently mutate source.

Synchronized full-export configuration and a clean tree report `ready`. Configuration differences and a pre-existing modified tree report review-required states but still exit successfully when the inspection itself is complete. Provider/Drush failures, path mismatch, unsupported/incomplete profiles, or Git changes caused during delegated inspection fail nonzero.

For `overlay-delta`, readiness recognizes the configured path as a protected partial override set. It validates that the directory exists and stays physically inside the Git project root, reports the current Git working tree, and performs no provider or Drush command while a reliable owning validation mechanism is unavailable. Missing YAML, directory size, and file count do not imply drift. The command reports `Owning validation: unavailable` / `Readiness: unavailable` and exits nonzero rather than claiming success.

No configuration export is performed for either strategy. Config Ignore's matching rules are not reimplemented, and full-export semantics are never applied to an overlay/delta directory.

See [`docs/readiness.md`](docs/readiness.md) for the complete strategy, Config Ignore, path-containment, Git-integrity, and exit-status contract.

### Explicit Drupal configuration export

`pantheon-local config export [--provider ddev|lando] [--yes]` is the deliberate tracked-source mutation boundary for `full-export` profiles. It is separate from readiness, status, setup, Multidev start, and Tag matching so a reported configuration difference can never turn itself into an automatic export.

Before mutation, PLT requires the configured export path to be Git-clean, completes the normal full-export readiness inspection, requires Config Ignore module-state inspection to succeed, prints the mutation plan, and confirms interactively unless `--yes` was supplied. Unrelated dirty files elsewhere in the checkout are preserved.

The actual mutation is provider-owned `drush config:export -y`. PLT does not pass Drush staging/commit options and does not stage, commit, push, or perform a Pantheon remote write. `overlay-delta` is refused before provider/Drush invocation.

After the export attempt, PLT reports created/changed/deleted files under the configured path plus the complete Git status. If Drush fails after writing files, PLT preserves and reports the partial local state and exits nonzero rather than attempting an unsafe automatic rollback.

See [`docs/config-export.md`](docs/config-export.md) for confirmation, Config Ignore, failure/retry, provider, and Git-safety details.

### Data pulls

`pantheon-local pull ENV` refreshes local Pantheon data while protecting checked-out Git code.

```bash
pantheon-local pull live
pantheon-local pull test --database-only
pantheon-local pull live --files-only
```

Provider-specific transfer stays delegated to DDEV or Lando. Before and after the provider operation, Pantheon Local Tools verifies that Git `HEAD` and tracked content are unchanged. Database/files provenance is recorded only after provider success and Git-integrity verification.

See [`docs/pull.md`](docs/pull.md) for component selection, provider behavior, and the complete pull safety contract.

### Local status

`pantheon-local status` is a local, read-only inspection command. It can run from the checkout root or a subdirectory and does not contact Pantheon or start/rebuild a provider.

For managed checkouts it reports recorded Pantheon identity, provider, Git state, provider-derived runtime URL when available, independent database/files provenance, and the latest recorded Drupal bootstrap status/step/timestamp. Existing DDEV/Lando Git checkouts are also supported; unavailable Pantheon/bootstrap metadata is reported as not recorded rather than guessed.

See [`docs/status.md`](docs/status.md) for the status contract.

## Configuration

User configuration is managed through `pantheon-local config`; hand-editing is not required.

For an interactive first run, `pantheon-local config init` guides root, provider and browser selection and writes only after all selected values validate and you confirm the summary. Supplying `--root` and/or `--provider` makes the same command non-interactive; omitted values remain unchanged. The existing `config get/set/unset/list` commands remain the granular scriptable interface.

By default configuration lives at:

```text
~/.config/pantheon-local-tools/config
```

`XDG_CONFIG_HOME` is respected. `PANTHEON_LOCAL_CONFIG` can override the complete path for automation and testing.

Built-in defaults are:

- `root`: `$HOME/sites/pantheon`
- `provider`: `auto`
- `browser`: `system` (only used with `--open-login`)
- Pantheon Tag mappings: none
- Pantheon Tag profile properties: none

`provider=auto` detects the checkout's project configuration after clone: `.ddev/config.yaml` selects DDEV and `.lando.yml` selects Lando. If detection is ambiguous, the tool refuses to guess.

Pantheon Tag routing remains the identity anchor for profile configuration. An existing Tag route may optionally declare:

- `config-strategy=full-export` for complete exported configuration;
- `config-strategy=overlay-delta` for a protected site-specific delta/override set; and
- a validated relative `config-path` appropriate to that project.

Profile settings remain declarative. They do not themselves run Drupal, export config, start providers, pull data, or mutate Pantheon. Commands that consume them apply separate safety contracts. `pantheon-local readiness` consumes both strategy labels: full-export can complete provider/Drush inspection, while overlay-delta currently reports its protected boundary and fails closed when owning validation is unavailable. `pantheon-local config export` consumes the same profile only as a separate explicit mutation action and supports `full-export` only.

Examples:

```bash
pantheon-local config init
pantheon-local config init --provider lando
pantheon-local config set root ~/work/pantheon
pantheon-local config tag set "Client Sites" clients
pantheon-local config tag profile set "Client Sites" config-strategy full-export
pantheon-local config tag profile set "Client Sites" config-path config/project-export
pantheon-local config tag profile list "Client Sites"
pantheon-local config list
```

The persistent representation continues to be one Git-compatible configuration file managed through Git's own `git config --file` parser/writer. No YAML/JSON/TOML profile store is introduced. See [`docs/configuration.md`](docs/configuration.md) for validation, unset behavior, and strategy boundaries.

Organization-specific Pantheon Tags, directory names, config strategies/paths, account details, and machine paths belong only in user configuration and are never project defaults.

## Providers and hosts

Supported local providers for the `0.2.x` line are **DDEV** and **Lando**.

Pantheon Local Tools preserves project-owned `.ddev/config.yaml`, `.lando.yml`, services, add-ons, custom tooling, and Compose extensions. Local overrides are additive; if a change cannot be made safely, the tool fails instead of replacing provider configuration.

Supported host environments are:

- macOS;
- Linux; and
- Windows through WSL/WSL2.

On Windows, commands run inside WSL using Linux paths. Native PowerShell and Command Prompt are not initial targets.

See [`docs/local-provider-architecture.md`](docs/local-provider-architecture.md) for provider boundaries and upstream references.

## Safety contract

Pantheon Local Tools is intentionally conservative around developer machines and remote environments:

- existing checkout destinations are never silently overwritten;
- `pantheon-local multidev SITE.ENV` remains clone-only and never creates a missing remote Multidev;
- only explicit `pantheon-local multidev create SITE.SOURCE NEW_ENV` may create a remote Multidev, after source/target validation and confirmation or `--yes` acknowledgement;
- Multidev creation dry-run performs no remote or local mutation;
- a successfully created remote Multidev is preserved if local checkout/provider start fails, and PLT never automatically deletes or recreates it;
- `pantheon-local pull` never pulls Git code;
- `pantheon-local setup` uses only the checkout's recorded Pantheon environment for its database refresh and never infers Live/current-branch semantics;
- setup runs Composer inside the selected provider and stops immediately when provider start, Composer, database pull, `updb`, or cache rebuild fails;
- setup does not pull files/Git code, export config, push to Pantheon, or change the meaning of `multidev --start`;
- `pantheon-local readiness` does not start/rebuild providers or export config and refuses mismatched/unsupported profile semantics;
- full-export readiness reports Config Ignore conservatively without hiding drift or duplicating Config Ignore matching rules;
- readiness rejects configured directories that escape the Git project root through filesystem links;
- readiness verifies delegated full-export inspection does not change Git state;
- overlay-delta readiness never interprets missing YAML, directory size, or file count as drift;
- overlay-delta readiness does not invoke providers/Drush while owning validation is unavailable and exits nonzero rather than claiming readiness;
- `pantheon-local config export` is explicit, confirmed/acknowledged, supports `full-export` only, and never runs as a readiness/setup/status/start side effect;
- config export requires the configured export path to be Git-clean, never auto-stages/commits/pushes, and preserves/reports partial local changes after a failed provider export;
- provider/project configuration remains provider-owned;
- provider detection and Pantheon Tag routing fail on ambiguity rather than guessing;
- unsupported Tag profile strategies and unsafe project-relative config paths fail instead of being guessed;
- an `overlay-delta` profile never implies that its path is a complete Drupal export or may be overwritten by a blanket export;
- provider start/rebuild behavior is explicit;
- Pantheon machine tokens are not collected or persisted;
- pull provenance is recorded only after provider success and Git-integrity verification; and
- package installation/removal does not own user configuration or checkout-local state.

The complete compatibility and safety guarantees for the `0.2.x` line are in [`docs/compatibility.md`](docs/compatibility.md).

## Distribution

Pantheon Local Tools ships through several equivalent distribution paths built from the same tagged project contents:

- the portable clone installer;
- [Homebrew](packaging/homebrew/README.md) through `zevarix/tap`;
- downloadable architecture-independent `.deb` release artifacts; and
- the [signed APT repository](docs/apt-repository.md) for Debian, Ubuntu, and WSL.

The **[project website](https://plt.zevarix.com/)** and signed APT repository intentionally share one GitHub Pages origin. Browser visitors get the product page at `/`; APT consumes the signed repository metadata and package indexes. Existing APT clients retain their legacy GitHub Pages URI through HTTPS redirects, with the same archive trust and package contents.

Release artifacts and package metadata are tied to immutable tagged releases. See [`docs/releasing.md`](docs/releasing.md) for the maintainer procedure.

## Development

The installed `bin/pantheon-local` command is a small dispatcher. Command implementations live under `libexec/`, keeping workflow slices independently testable while preserving one public CLI.

Run the integration suite with:

```bash
for test in tests/test-*.sh; do
  bash "$test"
done
```

Run ShellCheck when available:

```bash
shellcheck bin/pantheon-local libexec/pantheon-local-* install.sh install-apt.sh tests/test-*.sh packaging/debian/*.sh packaging/homebrew/*.sh packaging/release/*.sh
```

CI runs syntax validation, ShellCheck, and the shell integration suite on Ubuntu and macOS. The project intentionally avoids Bash 4-only features so the shipped shell code remains compatible with the older Bash supplied by macOS as well as modern Bash on Linux and WSL.

## Documentation

Start with [Your first local Drupal site](https://plt.zevarix.com/docs/first-site/)
or use the [CLI quick reference](https://plt.zevarix.com/docs/cli-reference/)
to look up commands and exit codes. The published guides cover the stable
release. The references below follow the code in this checkout.

- [`docs/workflows.md`](docs/workflows.md) — shared primitive/built-in/downstream workflow model and Terminus authority boundary
- [`docs/checkout.md`](docs/checkout.md) — canonical Pantheon Dev checkout, estate population, and explicit fast-forward sync
- [`docs/estate-status.md`](docs/estate-status.md) — read-only estate drift overview joining Terminus environment code with local Git/provider state
- [`docs/doctor.md`](docs/doctor.md) — read-only diagnosis plus explicitly confirmed guided remediation for tools, config, routing, providers, and Pantheon authority
- [`docs/interaction.md`](docs/interaction.md) — shared detect/explain/choose/preview/confirm/delegate/verify/reassess interaction contract
- [`docs/structured-output.md`](docs/structured-output.md) — stable JSON schema, exit categories, and durable operation-record contract
- [`docs/configuration.md`](docs/configuration.md) — Git-compatible user configuration and Pantheon Tag profile strategies
- [`docs/multidev.md`](docs/multidev.md) — existing Multidev checkout plus guarded remote creation behavior and safety
- [`docs/setup.md`](docs/setup.md) — provider-aware Drupal checkout bootstrap, failure/retry behavior, and local mutation boundaries
- [`docs/readiness.md`](docs/readiness.md) — strategy-aware Drupal config readiness, overlay fail-closed reporting, Config Ignore, path containment, Git-integrity, and exit semantics
- [`docs/config-export.md`](docs/config-export.md) — explicit full-export mutation, confirmation, Config Ignore authority, change reporting, and failure/retry behavior
- [`docs/pull.md`](docs/pull.md) — database/files pull behavior and Git protection
- [`docs/status.md`](docs/status.md) — read-only checkout inspection contract
- [`docs/local-provider-architecture.md`](docs/local-provider-architecture.md) — DDEV/Lando boundary and provider architecture
- [`docs/compatibility.md`](docs/compatibility.md) — supported `0.2.x` public contract
- [`docs/apt-repository.md`](docs/apt-repository.md) — signed APT client trust, one-command install, rotation, and recovery
- [`docs/real-integration-validation.md`](docs/real-integration-validation.md) — real-host/provider validation runbook
- [`docs/releasing.md`](docs/releasing.md) — maintainer release procedure

## Contributing

Contributions are welcome. See [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Sponsorship

You can support ongoing development, maintenance, testing, and documentation
through [GitHub Sponsors](https://github.com/sponsors/zevarix).

## License

MIT license. See [`LICENSE`](LICENSE).

## Independence

Pantheon Local Tools is an independent open-source project maintained by
[Peder Klockmann](https://www.pederklockmann.com/) as part of the
[Zevarix Studios](https://zevarix.com/) project ecosystem. It is not an official
Pantheon Systems project, and Pantheon remains authoritative for its platform,
Terminus, and published product documentation.
