# CLI quick reference

**PLT v0.2.5** · `plt` and `pantheon-local` use the same options and settings.
Run `plt --version` to check your installation. Use `plt help` for the command
list or `plt help multidev create` for one command, including its options.

[Inspect a site](#inspect-a-site) · [Get code](#get-code) ·
[Work in a checkout](#work-in-a-checkout) · [Configure PLT](#configure-plt) ·
[JSON and records](#json-and-records) · [Exit codes](#exit-codes)

Replace uppercase arguments with your values. For the site `example-site`,
`SITE.dev` means `example-site.dev`, `SITE.ENV` might be `example-site.feature1`,
and `ENV` alone might be `test`.

## Inspect a site

| Task | Command |
| --- | --- |
| Check Git, provider URL, data sources and setup progress inside a checkout | [`plt status`](status.md) |
| Compare a canonical local checkout with Pantheon Dev, Test and Live code | [`plt estate status SITE`](estate-status.md) |
| Diagnose tools, access, routing and Dev checkouts | [`plt doctor`](doctor.md) |
| Check Drupal configuration against the recorded Tag profile | [`plt readiness`](readiness.md) |

`status` stays local. `estate status` and `doctor` use Terminus. Add
`--timing` to Doctor for timing diagnostics on stderr. Interactive Doctor
repairs require separate consent. For a failed check, look up the
[symptom and recovery steps](troubleshoot.md).

## Get code

**Keep `--dry-run` for a preview.** Checkout and Multidev previews can
read Pantheon and Git state. Removing the flag allows the changes described
below. `--format json` only selects the output format.

### Canonical Dev

~~~bash
plt checkout example-site.dev \
  --dry-run --format json
~~~

Look for `results[].destination` and `results[].action`. A planned `CLONE`
creates a missing checkout when applied. An `UPDATE` requires explicit
`checkout sync`. A completed clone or update can return
[exit code 10](#exit-codes).

| Task | Choose one site or a configured Tag |
| --- | --- |
| Clone missing Dev code | `plt checkout SITE.dev` or `plt checkout dev --tag TAG` |
| Fast-forward clean Dev code | `plt checkout sync SITE.dev` or `plt checkout sync --tag TAG` |
| Inspect the estate | `plt estate status SITE` or `plt estate status --tag TAG` |

Use `--tag 'Example Group'` to quote a Tag with spaces. Repeat `--tag` to
include sites matching **any** selected Tag, or replace the Tag selection
with `--all` for every accessible site. Selection and [destination
routing](checkout.md#destination-routing) are separate decisions.

Both checkout modes accept `--dry-run`. Neither starts a provider or pulls
data. Sync skips missing or dirty checkouts and refuses divergent history.
See [Refresh code and data safely](refresh-site.md) for the apply steps.

### Multidev

Choose **one** path based on whether the remote environment already exists.

- **Preview a clone of an existing environment** with `plt multidev SITE.ENV --dry-run`.
  To preview a full local bootstrap, add `--setup` and optionally
  `--database-source ENV`. Setup replaces the local database.
- **Plan remote creation** with `plt multidev create SITE.SOURCE NEW_ENV --dry-run`.
  Without the preview flag, confirmation or `--yes` authorizes a **remote
  Pantheon write**. Pantheon copies the source database and files by default.
  PLT verifies creation before cloning locally. This command has no `--setup`.

Both accept `--group NAME` and `--provider ddev` or `--provider lando`.
On a real clone, use `--start` to start the provider without running setup.
It cannot be combined with `--dry-run`. If creation succeeded but cloning
failed, [verify the environment and retry the clone](troubleshoot.md#reconcile-remote-creation).

## Work in a checkout

First run `plt status` in the intended directory. Before replacing data,
preserve any local work you need. Select DDEV or Lando explicitly
with `--provider ddev` or `--provider lando` for the commands below.

- **Preview missing provider configuration** in a managed Dev checkout with
  [`plt provider init --provider ddev --dry-run`](setup.md).
  A provider is required. Only DDEV accepts `--docroot RELATIVE_PATH` and
  `--project-type` with a value from `drupal7` through `drupal12`.
  Applying the plan writes configuration without starting the provider.
- **Preview Drupal setup** with [`plt setup --dry-run`](setup.md#required-pipeline).
  Applying the plan starts the provider, runs Composer, replaces the local
  database, runs updates and rebuilds caches. The database defaults to the
  recorded environment. Override the import with `--database-source ENV`.
- **Refresh data** with [`plt pull ENV`](pull.md). This immediately requests
  both database and files, leaving Git code alone. Choose `--database-only`
  or `--files-only` to limit the pull to one component. There is no dry run.
- **Review configuration** with `plt readiness`. Differences can still return
  `0` for a completed `full-export` inspection. For a protected `overlay-delta`
  profile, validation is unavailable and readiness exits nonzero.
- **Write project YAML** with [`plt config export`](review-configuration.md)
  only after reviewing readiness and checking that the export directory is
  clean. Export supports `full-export` only. It has no dry run. `--yes` skips
  the confirmation prompt and leaves the preflight checks in place.

## Configure PLT

| Inspect | Change |
| --- | --- |
| `plt config path`, `plt config list` | `plt config init` guides setup. Supply `--root PATH` or `--provider NAME` for non-interactive settings. Choose `auto`, `ddev` or `lando`. |
| `plt config get KEY` | `plt config set KEY VALUE` or `plt config unset KEY` for `root`, `provider` or `doctor-layout`. |
| `plt config tag list` | `plt config tag set TAG DIRECTORY` maps a Tag below the root. |
| `plt config tag prefer list` | `plt config tag prefer set PREFERRED OTHER` resolves a pair of overlapping routes. |
| `plt config tag profile list [TAG]` | `plt config tag profile set TAG PROPERTY VALUE` sets `config-strategy` or `config-path` on an existing route. |
| `plt shell path` | `plt shell install` or `plt shell remove` edits the managed startup block for [Multidev navigation](multidev.md#automatically-enter-the-new-checkout). |

Brackets mark an optional argument. Use
`plt config tag profile list 'Example Group'` to check a specific
[profile](configuration.md#optional-tag-profile-properties). Removing a Tag
route with `plt config tag unset TAG` also removes its profile and associated
preferences. For individual options, try `plt help config tag profile unset`
or `plt help shell install`.

## JSON and records

The following commands support `--format json` and `--record FILE`. The
default terminal presentation is also available with `--format default`.

| Command | Fields to read in schema version 1 |
| --- | --- |
| `status` | `git.state`, `provider.local_url`, `data.database_source`, `data.files_source`, `bootstrap.step` |
| `estate status` | Each entry in `results` has `assessment`, `local.relation` and `code` for Dev, Test and Live. |
| `doctor` | Inspect `status`, `reason_code` and `next_action` on each entry in `checks`. |
| `checkout`, including `sync` | Read each site's `action`, `destination`, `reason_code` and `safe_next_action` in `results`. |
| `multidev create --dry-run` only | `pantheon.command_preview` shows the intended Terminus arguments. |

Keep stdout and stderr separate. Check the process status even if stdout is
empty. For a JSON response, check `schema_version` first, then read
`result.state`, `result.reason_code`, `result.exit_code` and
`result.exit_category`. Use `result.failure_source` and `result.next_action`
when present. A `null` value can mean unknown or inapplicable.

To keep a [JSON record](structured-output.md#durable-operation-records),
choose a **new file outside the checkout** in an existing directory, for
example `plt status --record "$HOME/plt-status.json"`. Even an inspection
will write the requested file. Saving it inside the checkout can leave an
untracked file that causes the next sync to skip the site.

PLT refuses existing files and symlinks. A record write can fail after a
checkout has changed. Inspect the destination before retrying. Review paths
and site names before sharing records.

## Exit codes

These [exit categories](structured-output.md#stable-exit-categories) apply
to commands using the structured contract. Other commands and early
failures can return different codes, including `1`, without JSON.

| Code | Category and what to check |
| --- | --- |
| `0` | `success` · Read the result. A preview can have pending work, Doctor can report warnings and the estate can show drift. |
| `10` | `changed` · A canonical checkout succeeded with `CLONED` or `UPDATED`. |
| `20` | `no-targets` · Check the selection and accessible sites. |
| `30` | `unsafe-local-state` · Look for a dirty or occupied checkout, a skipped sync or an existing record path. |
| `31` | `ambiguous-configuration` · Resolve the conflicting routes or settings. |
| `32` | `authority-unavailable` · Check access to the system that owns the missing facts. |
| `33` | `verification-failed` · Verify what changed before retrying. |
| `40` | `operation-failed` · Inspect the failed step and any partial changes. |
| `64` | `usage-error` · Check arguments and output options with `plt help COMMAND`. |

For multiple sites, a failure can take precedence over successful changes.
Read **every** entry in `results` before deciding which sites to retry.

### Handle a successful change in Bash

A plain `&&` chain stops on `10`, and `set -e` can exit the script. This
function treats only `0` and `10` as success for a real canonical checkout.
It accepts exactly one argument, preserves JSON on stdout and propagates
other checkout exit codes to the caller.

~~~bash
checkout_dev() {
  local rc=0
  [ "$#" -eq 1 ] || return 64
  plt checkout "$1" \
    --format json || rc=$?
  case "$rc" in
    0|10) return 0 ;;
    *) return "$rc" ;;
  esac
}
~~~

Defining the function changes no files. Calling `checkout_dev example-site.dev`
can clone code. First review the [preview](#canonical-dev). For more detail,
see the [result schema](structured-output.md#common-result-envelope) and the
[v0.2 compatibility contract](compatibility.md#public-command-surface).
