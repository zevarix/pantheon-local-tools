# How PLT fits into your development workflow

**Applies to PLT v0.2.5.** PLT is a workflow coordinator, not a replacement
for Pantheon, Terminus, Git, DDEV, Lando, Composer or Drush. Understanding
their boundaries helps you choose the right command and diagnose failures.

## Who owns what?

![PLT delegates Pantheon operations to Terminus, Git operations to Git, and local runtime, data pulls, Composer and Drush operations to the selected provider.](diagrams/authority.svg)

[Open the full-size responsibility diagram](diagrams/authority.svg).

The arrows show delegation through supported commands, not network topology.
Pantheon owns remote site and environment state. Terminus is the supported
command interface PLT uses to discover that state or explicitly request
a remote Pantheon operation.

| Tool or system | Responsibility |
| --- | --- |
| Pantheon and Terminus | Authoritative remote state, identity and supported atomic operations. |
| Git | Repository identity, branches, history, local changes and safe fast-forward updates. |
| DDEV or Lando | Project-specific local runtime, provider data pulls, and actual local application URL. |
| Composer | Project dependency installation inside the selected provider. |
| Drupal and Drush | Drupal runtime configuration, database updates, cache rebuilds and configuration export. |
| PLT | Target selection, local routing, orchestration, safety checks, verification and workflow state. |

For example, PLT asks Terminus for the authoritative Git connection before
using Git to clone a canonical checkout. It does not construct a remote
repository URL from an assumed site ID. PLT delegates database and files
synchronization to the selected provider rather than implementing its own
Pantheon data-import engine.

The [provider architecture reference](local-provider-architecture.md)
describes the exact adapter contracts.

## Independent code, data and configuration

A local Drupal checkout can have several independent identities:

- the recorded Pantheon site and environment;
- its current Git branch and commit;
- the source of its last successful local database pull;
- the source of its last successful uploaded-files pull.

For example, a local feature branch may use a Test database and previously
imported Dev files. That is not inherently inconsistent. It may be exactly
what you intended for a development task.

Drupal's active configuration adds another consideration: a database pull
or local configuration change can make it differ from the YAML files in
Git. Readiness inspects that difference. Configuration export deliberately
writes local files.

Use `plt status` in the checkout to see the recorded identities and
available runtime URL. A recorded data source describes a successful
operation; it does not guarantee the current contents after a later
failed or partial import.

See [Refresh code and data safely](refresh-site.md) and
[Review and export Drupal configuration safely](review-configuration.md).

## From a primitive to a workflow

A **primitive** is one bounded operation with an owning authority, such as
a Git status inspection, starting a provider, or executing a supported
Terminus command.

A **built-in workflow** combines primitives into a PLT-shipped task.
For example, `plt setup` is more than starting a container: it composes
five local phases with input checks and recorded failure boundaries.

![After preflight, setup starts the provider, installs Composer dependencies, pulls only the database, runs Drupal database updates and rebuilds caches. Any failed phase stops the sequence.](diagrams/setup-flow.svg)

[Open the full-size setup diagram](diagrams/setup-flow.svg).

The solid arrows advance only after a successful phase. Dashed arrows
lead from each phase to the failure boundary. Setup does not automatically
roll back earlier changes. Its recorded failed step helps you identify
the responsible tool and choose the next action.

The five-phase sequence starts after successful preflight and an explicit
apply invocation. A dry-run prints the intended operations without
executing them:

~~~bash
plt setup --dry-run
~~~

The real command can replace the local database. Rerunning setup after a
failure starts from phase one, not from the last successful phase. Read
the [setup recovery contract](setup.md#failure-and-retry-behavior) before
retrying.

A **workflow run** is a particular invocation with resolved inputs,
targets, status and evidence. For instance, two setup invocations can
use the same built-in workflow but different checkouts, providers or
database sources.

A **downstream workflow** is a proposed user/team-owned composition of
supported PLT capabilities. It can express project policy without
embedding organization-specific behavior in the public core.

!!! note "Released versus planned capabilities"
    PLT v0.2.5 already exposes purpose-specific built-in commands.
    The public recipe schema, recipe discovery, generalized runner and
    bulk Multidev campaign workflows are future work, not commands you
    can run in this release. See [downstream recipes (#94)](https://github.com/zevarix/pantheon-local-tools/issues/94)
    and [bulk Multidev campaigns (#103)](https://github.com/zevarix/pantheon-local-tools/issues/103).
    The [workflow model](workflows.md) describes the design without
    freezing unreleased command syntax.

## The boundaries of a workflow run

The workflow model distinguishes selection, planning, application,
verification, review and completion. Not every built-in command implements
every phase or exposes them as separate commands.

For example:

~~~bash
plt checkout example-site.dev --dry-run --format json
~~~

This is a read-only plan against the fictional site's canonical Dev target.
It resolves authority and local safety, but does not clone or synchronize.
The actual checkout command is a separate decision.

| Command | Intended mutation boundary |
| --- | --- |
| `plt doctor` | Read-only diagnosis; guided local remediation requires explicit consent. |
| `plt estate status SITE` | Read-only remote/local inspection. |
| `plt checkout SITE.dev` | Create missing canonical local Git checkout. |
| `plt checkout sync SITE.dev` | Explicit safe local fast-forward, not a content pull. |
| `plt multidev SITE.ENV --setup` | Clone an existing remote environment locally and bootstrap the new checkout. |
| `plt setup` | Prepare local runtime, dependencies and Drupal database. |
| `plt pull ENV` | Replace selected local data components. |
| `plt readiness` | Read-only configuration inspection. |
| `plt config export` | Confirmed local full-configuration export. |
| `plt multidev create SITE.SOURCE NEW_ENV` | Explicit remote environment creation, verification and local checkout handoff. |

Planning is not permission to apply. Verification is not permission to
commit. A local commit is not permission to push or promote a remote site.
Those consequential boundaries remain separate.

If a remote create fails or is interrupted, reconcile the target's actual
Pantheon state before repeating it. A successful remote effect is not
automatically reversed when a later local phase fails.

## Where PLT keeps its own state

PLT stores user-level routing and profiles in Git-compatible local
configuration. The default location is:

~~~text
~/.config/pantheon-local-tools/config
~~~

Use `plt config path` to discover the active location. A configured
Pantheon Tag route maps a remote Tag to a local directory; it does not
change the remote Tag.

Checkout-local state lives in Git's metadata directory, normally:

~~~text
.git/pantheon-local-tools/state
~~~

This records non-secret checkout identity, provider, data provenance and
supported workflow/bootstrap state. It is not Drupal configuration, a
backup, or a complete operation log. The recorded local URL is only a
fallback when provider inspection is unavailable.

Do not edit these records to make a failed safety check pass.

## Use evidence instead of guessing

Commands that advertise structured output can expose plans, results and
authority in JSON. For a local checkout:

~~~bash
plt status --format json
~~~

For an inspection of the canonical Dev relationship and remote environment
code identities:

~~~bash
plt estate status example-site --format json
~~~

The first is local inspection; the second also consults Terminus and Git.
They answer different questions.

For an explicitly requested durable operation record, use `--record FILE`
where the command supports it. JSON/record support is command-specific;
not every mutation has that interface yet. Inspect the
[structured-output contract](structured-output.md) for supported consumers
and exit categories.

An inspection may succeed while reporting work that needs review.
A changed canonical checkout can return exit 10. Neither a successful
process exit nor a recorded workflow state alone establishes that an
application works or that its next mutation is appropriate.

For a practical starting point, follow [Your first local Drupal site](first-site.md).
If a particular tool fails, use [the troubleshooting cookbook](troubleshoot.md).
