# Review and export Drupal configuration safely

**Applies to PLT v0.2.5.** Use this guide after preparing a local Drupal
checkout when you need to understand configuration differences and decide
whether to write configuration files for Git review.

You will inspect the project's configuration strategy, check active Drupal
configuration against the correct directory, and export only if that strategy
supports it and you deliberately choose to do so.

## 1. Understand what can change

| Operation | What it does |
| --- | --- |
| `plt readiness` | Inspects the configuration boundary and reports readiness. Does not export. |
| `plt config export` | Performs guarded local configuration export for a supported full-export profile. |
| Git review and commit | Your separate decision about which generated changes belong in the repository. |

Drupal's active configuration and its configuration files are separate.
A successful database pull or setup does not mean the active configuration
matches the files in Git. Configuration differences may be intentional.
PLT does not decide which side should win.

Neither readiness nor export starts/rebuilds the provider, imports
configuration, or pushes changes to Pantheon. Export changes local project
files, not the remote environment.

## 2. Identify the project's configuration strategy

Start at the Git root of the intended [PLT-managed checkout](first-site.md) with the
project's configuration and runtime already prepared. Use Lando or DDEV
according to the project. For full-export inspection and export, the
provider must already be usable.

~~~bash
plt status
plt config list
git status --short
~~~

Check the local checkout directory, recorded Pantheon target, Tag and
provider. Readiness and export require a **recorded Pantheon Tag** in PLT's
checkout-local state. A checkout can be managed and successfully bootstrapped
without a Tag profile, but that is not enough for these commands.

A Tag profile tells PLT which project-specific configuration boundary to use:

| Strategy | Meaning |
| --- | --- |
| `full-export` | The configured path represents the project's complete Drupal synchronization/export directory. |
| `overlay-delta` | The configured path contains protected partial overrides, interpreted by the project's own workflow. |

Confirm the actual strategy and path with the project's documentation or
maintainer. Do not change a protected overlay into a full export just to
make PLT accept a command.

For example, a site with the recorded Tag `Full Export Example` and an
existing configured route can use this profile:

~~~bash
plt config tag profile list 'Full Export Example'
~~~

If that profile is missing and the project really uses a full export at
`config/project-export`, deliberately set those two properties:

~~~bash
plt config tag profile set 'Full Export Example' config-strategy full-export
plt config tag profile set 'Full Export Example' config-path config/project-export
plt config tag profile list 'Full Export Example'
~~~

Replace the example Tag and path with your actual values. The Tag must
already have a configured local route, and the checkout must record that
Tag. These commands change PLT's persistent **local configuration**, not
Pantheon Tags or Drupal settings. A Tag profile may affect multiple
checkouts carrying the same recorded Tag. Review that shared scope first.

The configuration path is relative to the project root, must exist as a
directory and must physically remain inside the checkout. PLT does not
assume `config/sync` or create a new sync directory to resolve a mismatch.

If the Tag is missing, review the [Tag routing and profile reference](configuration.md)
and the checkout's original identity. Do not fabricate checkout metadata.

## 3. Inspect readiness before deciding to export

For a full-export Lando project, run:

~~~bash
plt readiness --provider lando
~~~

For DDEV, use `--provider ddev`. You can omit the override if the
checkout's provider is already recorded or can be detected unambiguously.

Readiness checks the recorded profile and compares the configured path
with Drupal's actual runtime config-sync path. It then uses provider-owned
Drush to inspect configuration differences and Config Ignore module
state. It reports the Git working tree without intentionally modifying
project files.

A completed inspection might report (illustrative excerpt):

~~~text
Config strategy:       full-export
Drupal configuration:  differences detected
Config Ignore:         disabled
Config export:         not performed
Git working tree:      clean
Readiness:             review configuration differences
~~~

| Report | What to do |
| --- | --- |
| `ready` | Configuration is reported synchronized and Git clean. No export is required merely because readiness ran. |
| `review configuration differences` | Inspect the differences and decide whether the active configuration represents the intended change. |
| `review working tree` | Review existing local work before changing files. |
| `review configuration differences and working tree` | Both require review. |
| `unavailable` or an inspection error | Stop and resolve the missing authority or unsafe boundary. |

**Exit 0 means the full-export inspection completed**, not that
configuration is synchronized or an export is appropriate. Configuration
differences and a pre-existing dirty Git tree can be reported with exit 0.

To see the actual configuration status entries after successful
full-export readiness, use your project's provider-owned Drush:

~~~bash
lando drush config:status --format=list
~~~

For DDEV, use `ddev drush config:status --format=list`. This is an
inspection, not an export. Do not use it to compare a protected overlay
directory as if that directory represented the complete export.

### Understand Config Ignore

Readiness reports whether the Drupal module Config Ignore is enabled,
disabled or unavailable. The module is not a PLT strategy. Its runtime
rules can affect import/export behavior.

An unavailable module-state check is advisory for an otherwise
completed full-export readiness inspection, but **export will refuse**
to proceed without a successful module-state inspection. When Config
Ignore is enabled, review the project's runtime rules instead of assuming
every difference is an error.

## 4. Stop at the protected overlay boundary

If the recorded profile uses `overlay-delta`, readiness validates the
configured directory and reports Git state, but does not invoke the
provider or Drush. It deliberately cannot establish complete readiness:

~~~text
Provider:              not invoked
Delta interpretation:  protected partial override set
Drupal configuration:  not interpreted as full export
Owning validation:     unavailable
Config export:         not performed
Readiness:             unavailable
~~~

This returns a nonzero exit code. It does **not** mean the overlay is
invalid. PLT lacks a reliable generic owning-validation mechanism for
the project's partial-configuration workflow.

Missing YAML, an empty directory, and file counts are not evidence of
overlay drift. Do not run generic `drush cex` into the overlay or switch
its strategy to bypass the guard. Use the project's own supported
validation and update procedure. PLT v0.2.5 refuses overlay export before
provider invocation.

If you have a full-export project, continue below only after reviewing
the reported differences.

## 5. Deliberately export a full configuration

!!! warning "Export can create, change and delete local configuration files"
    Export is not a read-only operation or a transaction. Make sure the
    active local Drupal configuration is the state you intend to export.
    Preserve valuable work. A successful readiness inspection alone
    does not authorize exporting.

For the example profile, inspect both the configured directory and the
rest of the checkout:

~~~bash
git status --short
git status --short -- config/project-export
git rev-parse HEAD
~~~

Use the actual configured path from readiness. The export directory
must have no pre-existing Git-visible tracked or untracked changes.
An empty path-scoped status is the expected clean-path result.
Unrelated dirty files elsewhere do not block export, but review them
so you can distinguish existing work from new output.

There is no PLT export `--dry-run` in v0.2.5. In an interactive terminal,
invoke export without `--yes`:

~~~bash
plt config export --provider lando
~~~

For DDEV, use `--provider ddev`. PLT reruns full-export readiness, checks
Config Ignore module state, and prints an **Export mutation plan**.
Review the directory, recorded Tag, strategy, configured path, provider,
module state and planned Drush export.

The confirmation defaults to No. Answer Yes only if the plan is correct
and you want to write the configuration. Declining does not run the export.

For deliberate noninteractive use, `--yes` acknowledges that confirmation.
It never bypasses profile validation, clean-path checks, readiness,
Config Ignore inspection or provider failure checks. Do not add it
merely to get past an unexpected prompt or refusal.

The mutation invokes provider-owned `drush config:export -y`.
PLT does not pass Drush's staging or commit options.

## 6. Review the generated files

After a successful export, PLT reports a path-scoped change summary and
the complete short Git status. An illustrative summary is:

~~~text
Export change summary for config/project-export:
  created: 1
  changed: 1
  deleted: 1
~~~

Review the actual contents, not just the counts:

~~~bash
git status --short
git diff HEAD -- config/project-export
git ls-files --others --exclude-standard -- config/project-export
git rev-parse HEAD
~~~

The diff shows tracked changes relative to HEAD. The untracked-file list
identifies new files that need separate inspection because ordinary
`git diff` does not show their contents.

Compare the commit ID with the one recorded before export. PLT verifies
that HEAD did not change, but it does not approve the generated YAML,
check that every change is intended, or commit it for you.

Inspect created, modified and deleted files, including site-specific
settings and any differences that should not be committed. Keep unrelated
work separate. Follow the project's Git review and Drupal testing process
before deciding what to stage or commit.

You may rerun `plt readiness --provider lando` (or DDEV) to inspect the
result. It can still report a modified working tree or differences,
particularly where runtime configuration rules apply. It is not a
guarantee that the site works or that a future deployment is safe.

## 7. Recover safely when export is refused or fails

| Symptom | Safe response |
| --- | --- |
| Missing recorded Tag or incomplete profile | Resolve the actual checkout/Tag/profile boundary; do not manufacture metadata. |
| Config path missing, escaping or mismatched | Verify the real project-owned sync path. Do not create or redirect a directory just to pass validation. |
| Provider or Drush inspection fails | Diagnose the selected local runtime before another export attempt. |
| Config Ignore state unavailable | Resolve the module-state inspection; do not bypass the stricter mutation gate. |
| Export directory already has changes | Review and preserve those changes through the project's Git workflow before retrying. |
| Overlay export refused | Use the owning project's protected-overlay workflow instead. |
| Drush export fails after writing files | Inspect the reported changes; preserve partial output until you understand it. |

A failed Drush export may leave partial local file changes. PLT reports
the resulting Git state and exits nonzero rather than resetting, stashing,
committing or rolling back the output. Resolve the current files before
retrying; the clean-path guard prevents blindly overwriting a previous
partial export.

For exact behavior and command contracts, see
[configuration profiles](configuration.md), [readiness](readiness.md),
and [explicit configuration export](config-export.md).
