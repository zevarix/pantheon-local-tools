# Refresh code and data safely

**Applies to PLT v0.2.5.** Once a local Drupal site is running, you usually
need to update only part of it. This guide explains how to refresh canonical
Dev code, local databases and uploaded files independently.

Start with a [PLT-managed checkout](first-site.md) or an
[isolated Multidev checkout](develop-multidev.md). Use the project's selected
provider and an authenticated Terminus account. The examples use
`example-site` and Lando; substitute your actual site and DDEV when appropriate.

## 1. Separate code from content

| What needs to change? | Command or workflow |
| --- | --- |
| Canonical Dev Git code | `plt checkout sync SITE.dev` |
| Git code in a Multidev branch | Use your project's Git workflow; canonical sync is Dev-only. |
| Local database | `plt pull ENV --database-only` |
| Local uploaded files | `plt pull ENV --files-only` |
| Both local data components | `plt pull ENV` |
| Full Drupal bootstrap | `plt setup`, after reviewing the database-replacement plan. |

A Git update does not automatically refresh content. A data pull is not a
Git update. PLT deliberately separates these operations so you can choose
what to change and preserve the rest.

For example, a local checkout can be using Dev code with a Test database and
previously imported Dev files. Those independent facts are not automatically
wrong. They need to match your intended development task.

## 2. Inspect before changing anything

From the intended local checkout:

~~~bash
plt status
git status --short
git rev-parse HEAD
~~~

Confirm the local directory, recorded Pantheon target, provider, Git state,
and database/files sources. A status report is local inspection; it does not
start containers or contact Pantheon.

To compare the canonical local Dev checkout against current remote code:

~~~bash
plt estate status example-site
~~~

This is a separate read-only inspection using Terminus and Git. It compares
local Dev history and the Dev/Test/Live code identities when available.
An inspection can report behind, dirty or missing checkouts while still
returning exit 0. Read the assessment, not just the process exit code.
See [estate status](estate-status.md).

## 3. Synchronize canonical Dev code

If the intended local canonical Dev checkout is behind, preview the
fast-forward update:

~~~bash
plt checkout sync example-site.dev --dry-run
~~~

| Result | Meaning |
| --- | --- |
| `UPDATE` | A clean behind checkout can be fast-forwarded. |
| `CURRENT` | No update is needed. |
| `SKIP` | The checkout is missing or local changes must be preserved. |
| `BLOCKED` | Routing, identity, branch, origin or history needs review. |

The default table shows the action, site and reason. To inspect the resolved
destination and canonical Git information, request JSON:

~~~bash
plt checkout sync example-site.dev --dry-run --format json
~~~

Check the `results` entry for your intended site. If the plan shows a safe
`UPDATE` and you want to apply it:

~~~bash
plt checkout sync example-site.dev
~~~

PLT rechecks the working tree and branch, fetches the canonical branch and
uses a fast-forward-only merge. A successful update reports `UPDATED` and
returns exit code 10 (success with changes). An already current checkout
returns 0. Run subsequent steps separately instead of chaining with `&&`.

A missing checkout must be created with normal [checkout](checkout.md).
If the checkout has local work, is ahead or has diverged, do not reset,
force-pull, change branches or delete files just to obtain a clean plan.
Review those changes through your project's Git workflow. PLT's sync
does not automatically run Composer, Drush, provider start, or a data pull.

After a successful code update, inspect Git state and follow the project's
dependency/database-update procedures as needed. A complete setup is available
but may replace the local database; it is not a harmless synonym for sync.

## 4. Refresh only the data you need

Use the actual checkout's local provider. If it needs to be started, use its
supported workflow and project instructions. PLT's pull command delegates
to the provider; it does not implement its own import engine.

After any code synchronization, record the Git state again immediately
before a data refresh, so you have the correct comparison point:

~~~bash
git status --short
git rev-parse HEAD
~~~

!!! warning "Choose the data source deliberately"
    A data refresh changes local data. Ensure that the selected environment
    can be copied to your workstation and preserve valuable local data
    before replacing it. In v0.2.5, `plt pull` has no PLT `--dry-run` option.
    Check the source, target checkout and component before issuing it.

To refresh only the local database from Test:

~~~bash
plt pull test --database-only --provider lando
~~~

To refresh only uploaded files from Dev:

~~~bash
plt pull dev --files-only --provider lando
~~~

These are independent examples; run only the refreshes you intend. If both
components should come from the same environment, use the full pull:

~~~bash
plt pull dev --provider lando
~~~

For DDEV, use `--provider ddev`. Follow the provider's authentication and
data-import guidance; PLT does not collect or store machine tokens.

PLT supplies explicit data sources rather than inferring them from the
current branch. Lando receives `--code=none`; DDEV delegates data pulls to
its Pantheon provider. PLT verifies that Git HEAD and tracked changes did
not change before recording successful component provenance.

This is a safety verification, not a rollback of every provider side effect.
If a pull fails or changes tracked Git content, stop and inspect the local
database, files and Git state. PLT does not claim a successful import in
its provenance record in that case.

## 5. Verify what changed

After the two separate component examples above complete successfully:

~~~bash
plt status
git status --short
git rev-parse HEAD
~~~

The status should report the selected sources independently:

~~~text
Database source: test
Files source:    dev
~~~

Compare HEAD and tracked state to the inspection immediately before the data
pulls in step 4. After data-only pulls, the code should be unchanged. The files and database may now come
from different environments; verify this is what you intended. Open the
provider's actual local application URL and check the relevant Drupal page.

A previous `Bootstrap status: complete` is not a new application test. Status
reports recorded workflow state and current local metadata; it does not
prove the latest imported data is compatible with the current code.

If code and database schema require alignment, use your project's Drupal
update procedure. A data pull alone does not run Drupal database updates or
rebuild caches. The [setup workflow](setup.md) combines those phases with a
fresh database import; re-read its plan before choosing it. Do not export
configuration or push changes to Pantheon as an automatic follow-up to a pull.

## Optional: refresh a configured group of canonical checkouts

Once you understand the single-site workflow, inspect a configured Tag group:

~~~bash
plt estate status --tag 'Example Group'
plt checkout sync --tag 'Example Group' --dry-run
~~~

Use your actual configured Tag name. Review the selected sites and every
planned action. Repeated Tag selectors use OR selection, so adding a Tag
broadens the target set.

If you explicitly intend to update all safe behind checkouts in that
selected group:

~~~bash
plt checkout sync --tag 'Example Group'
~~~

This is sequential and not an all-or-nothing transaction. A blocked site
does not roll back successful updates to other sites. Read the individual
results, resolve problems, and inspect again rather than force a whole-estate
retry. The [checkout reference](checkout.md) explains aggregate exit categories
and structured records. See [configuration and Tag routing](configuration.md)
for how destination selection works.

For the detailed data-source and provider contracts, consult
[Data pulls](pull.md), [Local status](status.md), and
[Provider architecture](local-provider-architecture.md).
