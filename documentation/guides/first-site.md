# Your first local Drupal site

**Applies to Pantheon Local Tools v0.2.5.** By the end of this guide, you
will have a local copy of an existing Pantheon Dev Drupal site, prepared
with its chosen local provider, and know how to verify and troubleshoot it.

This guide uses the fictional Pantheon site `example-site` and Lando.
Use your actual **site machine name**, not its display name or URL.
If your project uses DDEV, follow the DDEV alternatives below. Do not
change an existing project's provider merely to follow the example.

## Choose the right starting point

| What you want | Use |
| --- | --- |
| A canonical local copy of the site's Dev Git code | `plt checkout SITE.dev` (this guide) |
| A local copy of an existing remote Multidev | `plt multidev SITE.ENV`; see [Multidev](multidev.md) |
| Update an existing clean canonical Dev checkout | `plt checkout sync SITE.dev`; see [checkout](checkout.md) |
| Prepare an existing PLT-managed Drupal checkout | Start at [Inspect the checkout](#3-inspect-the-checkout-and-provider) |

Git code, database content, and uploaded files are independent. Checkout
gets code. Setup starts the provider, installs dependencies, imports a
database, runs database updates, and rebuilds Drupal caches. Neither
operation pulls uploaded files automatically.

## 1. Prepare your workstation

Install PLT using the [released installation instructions](https://github.com/zevarix/pantheon-local-tools/blob/v0.2.5/README.md#install)
or the [signed APT guide](apt-repository.md) for Debian, Ubuntu, or WSL2.
For macOS, the released README includes the Homebrew and portable
installation options.

You also need:

- Git and Bash, and the SSH access needed to clone the authorized site's
  Pantheon Git repository.
- Terminus authenticated to a Pantheon account that can access the site.
  Use [Pantheon's Terminus instructions](https://docs.pantheon.io/terminus/install)
  and [machine token guidance](https://docs.pantheon.io/machine-tokens).
- The project's local provider (Lando or DDEV), its Docker/runtime
  prerequisites, and trusted project-owned configuration and Composer scripts.
  PLT does not collect or store provider authentication tokens.

Use a Bash or zsh terminal (on Windows, use WSL2). Check the installation
and your current account before changing anything:

~~~bash
plt --version
plt help
terminus auth:whoami
plt config list
~~~

`pantheon-local` and `plt` are interchangeable. The commands in this guide
are for version 0.2.5. Check the **actual account printed** by Terminus;
do not proceed if it says you are not logged in or shows the wrong account.
A known [v0.2.5 Doctor limitation (#172)](https://github.com/zevarix/pantheon-local-tools/issues/172)
means an authentication PASS alone is not sufficient if Terminus reports
that it is not logged in.

If you have not configured PLT yet, run:

~~~bash
plt config init
~~~

Choose your checkout root and preferred provider, review the summary,
and confirm. For example, you might use `~/sites/pantheon` as your root
and Lando as the provider. If you already have a working configuration,
keep it. The [configuration reference](configuration.md) explains the
defaults, Pantheon Tag routing, and route preferences.

Run Doctor if you are setting up a workstation or diagnosing a problem:

~~~bash
plt doctor
~~~

Doctor can inspect every accessible site, so a large estate may take
time. Its diagnostic phase is read-only; decline any offered repairs
you do not want. Review failures affecting your chosen site rather than
assuming that another site's failure means your target is unusable.
See [Doctor diagnostics](doctor.md) for the report and confirmation rules.

## 2. Preview and clone the Dev code

From your terminal, first preview the exact target:

~~~bash
plt checkout example-site.dev --dry-run
~~~

The default table shows the action, site and reason. To review the actual
destination, request the structured plan:

~~~bash
plt checkout example-site.dev --dry-run --format json
~~~

Find the entry for your site in the JSON `results` array. Its `destination`
field gives the resolved checkout path. Do not apply the plan until the
target, path and action make sense.

| Plan | What to do |
| --- | --- |
| `CLONE` | Destination is missing; continue with the clone. |
| `CURRENT` | Reuse the existing checkout after verifying its identity. |
| `UPDATE` | Normal checkout will not move it. If you want to update a clean checkout, preview and use `plt checkout sync example-site.dev`. |
| `SKIP` or `BLOCKED` | Stop and inspect the reason. Preserve existing files and Git history; do not force a reset or delete a directory to get past the check. |

Without configured Tag routes, the example destination is
`~/sites/pantheon/example-site` for the example root above. Configured
Tag routes can add another directory level. Always use the **actual
destination from the plan**, not a guessed path. If routing is blocked,
review [Tag routing and preferences](configuration.md#pantheon-tag-routing).

If the plan is `CLONE`, apply it. Use JSON here to verify the actual
result and destination:

~~~bash
plt checkout example-site.dev --format json
~~~

A successful new clone reports `CLONED` in `results` and returns **10**
(success with changes). A current checkout returns 0. Run the steps
separately because `&&` stops on 10. If you are scripting the checkout,
see [how to handle a successful change in Bash](cli-reference.md#handle-a-successful-change-in-bash).
For blocked or failed operations, check the
[checkout exit categories](checkout.md#structured-output-and-exit-categories).

At this point you have Git code and recorded PLT checkout identity, not
a running Drupal site.

## 3. Inspect the checkout and provider

Change into the verified destination from the JSON result or current plan.
For the example with no Tag route, that would be:

~~~bash
cd "$HOME/sites/pantheon/example-site"
plt status
git status --short
~~~

Confirm that `Managed` is `yes` and the recorded `Pantheon` target is
`example-site.dev` (your own site in real use). An ordinary Git checkout
may be inspectable but lack the PLT-managed identity required by setup.
Do not manufacture that identity or overwrite an existing repository.

Keep the project's existing provider configuration:

- Lando: `.lando.yml`.
- DDEV: `.ddev/config.yaml`, with `.ddev/providers/pantheon.yaml`
  needed for the Pantheon database pull.

If a PLT-managed canonical Dev checkout is missing **all** base provider
configuration and local overrides, PLT can create a missing base recipe.
For Lando, preview first, then apply only if it is the provider you want:

~~~bash
plt provider init --provider lando --dry-run
~~~

~~~bash
plt provider init --provider lando
~~~

For DDEV, replace `lando` with `ddev` in these two commands.
The initializer is create-only: it refuses existing configuration or
unsafe ambiguity, and does not start a provider or import data. Review
generated files with `git status --short`. If a project's existing
configuration is incomplete or ambiguous, use the
[provider architecture guide](local-provider-architecture.md) and the
project's own documentation instead of replacing it.

## 4. Preview and prepare Drupal

The following is the Lando example. A DDEV project uses
`--provider ddev` in both setup commands.

!!! warning "Setup replaces the local database"
    Use a site and database source you are authorized to copy. Save
    any valuable existing local database data before proceeding.
    The checkout's Git code and its database source are separate.
    PLT defaults to the recorded checkout environment, not Live.
    Here we choose Dev explicitly.

~~~bash
plt setup --provider lando --database-source dev --dry-run
~~~

The preflight should identify your checkout, provider, and database
source. It displays the five phases below without starting containers,
running Composer or Drush, importing data, or changing checkout state.

| Phase | Expected action |
| --- | --- |
| Provider start | Start the local development runtime. |
| Composer install | Install project dependencies using the provider. |
| Database-only pull | Replace the local database from the selected Pantheon environment. |
| Drupal updates | Run the provider's `drush updb -y`. |
| Cache rebuild | Run the provider's `drush cr`. |

When the plan is correct and local database replacement is acceptable,
run the same command without `--dry-run`:

~~~bash
plt setup --provider lando --database-source dev
~~~

Provider authentication may require separate setup or an interactive
prompt. Follow the provider's documented authentication workflow.
Composer and provider startup can execute project-defined scripts;
review the resulting Git changes. PLT does not stage, commit, push,
or export configuration as part of setup. The [setup reference](setup.md)
explains preflight, mutation, and failure boundaries.

## 5. Verify the working site

After setup completes successfully:

~~~bash
plt status
git status --short
~~~

Look for these fields in the status report (illustrative excerpt):

~~~text
Managed:         yes
Pantheon:        example-site.dev
Provider:        lando
Database source: dev
Files source:    (not recorded)
Bootstrap status:  complete
Bootstrap step:    complete
~~~

For a fresh checkout with no prior files pull, `Files source` is
not recorded. That is expected: setup imports the database only.

Open the local application URL reported by status in your browser.
Prefer `URL source: provider runtime`. A recorded fallback URL is
not proof that the site is running. Verify the expected Drupal page
loads from the local environment. Do not assume a particular hostname
or that a successful setup automatically logs you in.

Review `git status --short` for provider/Composer changes before
committing anything. The [status reference](status.md) explains
recorded identity, runtime URLs, and data provenance.

If you also need uploaded files, and have permission to copy them and
replace the relevant local files, use an explicit files-only pull:

~~~bash
plt pull dev --files-only --provider lando
~~~

Use `--provider ddev` for DDEV. This is an optional separate mutation,
not a required setup step. Check status afterward to confirm the files
source; see [data pulls](pull.md) for the component and Git safeguards.

## 6. Recover from common problems

| Symptom | Safe next step |
| --- | --- |
| Terminus cannot list sites | Inspect `terminus auth:whoami` output and access to the intended site. Follow Terminus authentication guidance; do not share tokens. |
| Checkout is blocked or dirty | Read the checkout's reason and inspect Git/Tag routing; keep existing files and history. Use [checkout](checkout.md). |
| Setup reports missing provider configuration | Inspect the checkout and the provider recipe; use create-only initialization only when the prerequisites in step 3 apply. |
| Setup stops at provider start | Check your provider's runtime and Docker with `docker info`. On macOS, Lando may be using a different Docker socket even if the Docker CLI works ([known issue #171](https://github.com/zevarix/pantheon-local-tools/issues/171)); follow provider guidance rather than creating a privileged symlink or changing Docker settings blindly. |
| Setup fails after an earlier phase | Run `plt status` to inspect the recorded failed bootstrap step. Resolve that specific error, review the database replacement again, and rerun setup. |

Setup stops at the first failed phase and retains the checkout for
diagnosis. It retries from provider start, not from the last recorded
phase. In particular, a successful prior database import may be repeated.
See [failure and retry behavior](setup.md#failure-and-retry-behavior).

## Next steps

For an **existing** remote Multidev rather than canonical Dev, you can
preview a fresh isolated checkout and setup together:

~~~bash
plt multidev example-site.feature --provider lando --setup --dry-run
~~~

Use the real environment name and the project's provider. The remote
Multidev must already exist; the clone-only command does not create it.
Follow the [isolated Multidev walkthrough](develop-multidev.md) before applying the command.

To check what PLT can safely automate next, explore
[estate status](estate-status.md) for read-only multi-site inspection
or [readiness](readiness.md) for configuration validation. Exporting
configuration is a separate, deliberate operation, not part of setup.
