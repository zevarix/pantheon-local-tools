# Develop in an isolated Multidev checkout

**Applies to PLT v0.2.5.** Use this guide when you need to work with a Pantheon
Multidev instead of the canonical Dev checkout. The examples use the fictional
site `example-site` and an existing remote environment named `feature1`.

You will create a separate local Git checkout, prepare its Drupal runtime,
and verify which code and data you are using. Creating a remote environment
is an optional, separate decision.

## 1. Decide what you actually need

| Goal | Command |
| --- | --- |
| Work with canonical Dev code | [Your first local Drupal site](first-site.md) |
| Clone an existing remote Multidev | `plt multidev SITE.ENV` |
| Clone an existing remote Multidev and start its provider only | `plt multidev SITE.ENV --start` |
| Clone an existing remote Multidev and bootstrap Drupal | `plt multidev SITE.ENV --setup` |
| Create a new remote Multidev and then clone it | `plt multidev create SITE.SOURCE NEW_ENV` |

The first three Multidev checkout variants do not create or modify the remote
environment. The final row is an explicit Pantheon write.

Complete the [workstation prerequisites](first-site.md#1-prepare-your-workstation).
Confirm that Terminus is authenticated to the intended account and that the
project already contains the base Lando or DDEV configuration you intend to use.

## 2. Preview the existing environment

For Lando, preview a fresh checkout with Drupal setup:

~~~bash
plt multidev example-site.feature1 --provider lando --setup --dry-run
~~~

For DDEV, use `--provider ddev` instead. Review the Pantheon target, Git branch,
provider, `Directory`, local name and planned database source.

Without configured Tag routing or an extra group, a root of
`~/sites/pantheon` normally produces the destination
`~/sites/pantheon/multidev/example-site-feature1`. Configured Tag routes and
`--group` change the directory layout; use the actual printed destination.
A configured Tag route must resolve unambiguously.

The preview performs read-oriented Terminus lookups. It does not create the
directory or start a provider. It cannot inspect a future clone's provider
files, so passing the preview does not guarantee that configuration, provider
authentication, or runtime startup will succeed. The local application URL
becomes available only through provider inspection; it is not guessed.

## 3. Choose the database source

With `--setup`, the default database source is the environment you clone:
`feature1` in this example. You can deliberately choose a different source
without switching the Git branch or fetching files.

For example, to initialize the feature checkout using an authorized copy of
the same site's Test database:

~~~bash
plt multidev example-site.feature1 --provider lando --setup --database-source test --dry-run
~~~

This still clones the `feature1` branch. The initial local database import
comes from Test. It does not create or overwrite a remote database or pull
uploaded files. Make sure the selected data is appropriate for local use.

## 4. Apply only the plan you intended

Run one of these alternatives, not both.

If you want the feature environment's own database:

~~~bash
plt multidev example-site.feature1 --provider lando --setup
~~~

If you reviewed the Test database override:

~~~bash
plt multidev example-site.feature1 --provider lando --setup --database-source test
~~~

Use DDEV in place of Lando when appropriate. PLT clones into a temporary
sibling directory and prepares the provider-specific local name override
before finalizing the checkout. It preserves the project's base recipe.
Lando uses `.lando.local.yml`; DDEV uses `.ddev/config.local.yaml`. The generated
local override is excluded from Git locally.

After the checkout exists, setup runs the five-step [bootstrap pipeline](setup.md).
It starts the provider once, installs Composer dependencies, imports only the
selected database, runs Drupal database updates and rebuilds caches.

In an initialized interactive Bash or zsh terminal, a successful Multidev
operation can automatically enter the new checkout. If it does not, use
`pwd` to confirm where you are and change into the actual `Directory` printed
by PLT. A newly registered shell hook takes effect in a new terminal.
See [automatic terminal navigation](multidev.md#automatically-enter-the-new-checkout)
for the exact shell behavior.

## 5. Verify the result

From the new checkout:

~~~bash
plt status
git status --short
~~~

For the Test-source example, look for the following state (illustrative
excerpt):

~~~text
Managed:         yes
Pantheon:        example-site.feature1
Provider:        lando
Git branch:      feature1
Database source: test
Files source:    (not recorded)
Bootstrap status:  complete
Bootstrap step:    complete
~~~

The Pantheon target, Git branch and database source are separate facts.
For the default-source example, the database source would be `feature1`.

Open the reported local URL, preferably with `URL source: provider runtime`,
and verify the expected Drupal page. Review any Git changes produced by
Composer or project startup. Do not assume setup has fetched uploaded files
or logged you into Drupal.

For future refreshes, use [Refresh code and data safely](refresh-site.md).
Canonical `checkout sync` is not a Multidev branch-update command.

## 6. Recover from an interrupted or failed setup

If cloning or provider configuration fails before finalization, PLT does not
leave a partial final checkout. If setup fails after the final checkout was
created, the checkout is retained. In that case, do not repeat the Multidev
clone or delete the existing directory.

Change into the retained checkout and inspect:

~~~bash
plt status
git status --short
~~~

Resolve the reported failed phase. Preview setup again and repeat the same
explicit database source you previously chose. For the Test-source example:

~~~bash
plt setup --provider lando --database-source test --dry-run
~~~

!!! warning "A retry can replace the database again"
    Setup starts from phase one. Save valuable local data, review the
    provider and source, and only apply when replacement is acceptable.

~~~bash
plt setup --provider lando --database-source test
~~~

The occupied-destination guard deliberately blocks a second clone. A
missing remote environment is also not permission to create it. See the
[Multidev reference](multidev.md) and [setup recovery](setup.md#failure-and-retry-behavior).

## Optional: create a remote Multidev

Only use this path if the remote environment does not exist and you have
authority to create it. It is not a prerequisite for cloning an existing one.

In this separate example, create `feature2` from the site's Dev environment.

~~~bash
plt multidev create example-site.dev feature2 --provider lando --dry-run
~~~

Review the source and target names, provider intent and proposed remote
creation. This plan does not resolve the new environment's final Git URL or
complete local routing; those checks happen after successful remote creation.
Pantheon's default creation clones source database and files into the
**new remote** environment.

If you explicitly want that remote change:

~~~bash
plt multidev create example-site.dev feature2 --provider lando
~~~

PLT requires interactive confirmation before creation. Noninteractive
automation needs the deliberate `--yes` acknowledgement. Do not combine
`--start` with a creation dry-run. See the [creation reference](multidev.md#explicit-remote-multidev-creation)
for supported options and naming restrictions.

After success, PLT verifies the new remote environment and hands off to the
local clone workflow. The create command does not accept `--setup` in v0.2.5;
bootstrap the created local checkout separately using
[the setup procedure](first-site.md#4-preview-and-prepare-drupal).

If creation fails or verification is inconclusive, first verify the actual
Pantheon state before retrying. If the remote environment exists but the local
handoff failed, keep the remote environment. Use the existing-environment
checkout route when the local destination is absent, or diagnose the retained
local checkout if one exists. PLT does not automatically delete a remote
environment or repeat remote creation.
