# Troubleshoot a PLT workflow

**Applies to Pantheon Local Tools v0.2.5.** Start with the symptom you
actually observe. PLT coordinates several tools, so a failed workflow
does not necessarily mean the PLT installation is broken.

## Find your symptom

| Symptom | Start here |
| --- | --- |
| Command not found or unexpected PLT version | [Check the installation](#check-the-installation) |
| Doctor reports an authentication or site-list failure | [Check Terminus access](#check-terminus-access) |
| Doctor appears slow or keeps reporting warnings | [Read the Doctor report](#read-the-doctor-report) |
| Checkout route is ambiguous or unmapped | [Resolve the Tag route](#resolve-the-tag-route) |
| SSH host-key verification or Git access failed | [Verify Git authority](#verify-git-authority) |
| Checkout says UPDATE, SKIP, BLOCKED or destination already exists | [Preserve the existing checkout](#preserve-the-existing-checkout) |
| Provider configuration is missing or ambiguous | [Inspect provider configuration](#inspect-provider-configuration) |
| Lando says Docker is unavailable | [Diagnose provider startup](#diagnose-provider-startup) |
| Setup stopped midway | [Recover from failed setup](#recover-from-failed-setup) |
| Local URL is missing or the page is not working | [Inspect the local runtime](#inspect-the-local-runtime) |
| Database or files came from the wrong source | [Check data provenance](#check-data-provenance) |
| Readiness or export refused to proceed | [Review configuration failures](#review-configuration-failures) |
| Remote Multidev creation failed or was interrupted | [Reconcile remote creation](#reconcile-remote-creation) |

## Check the installation

For a missing command or unexpected version, first inspect the terminal's
command resolution:

~~~bash
command -v plt
command -v pantheon-local
plt --version
pantheon-local --version
~~~

Run these separately; one alias may be unavailable. Both names are intended
to execute the same PLT CLI. Check which installation your shell resolves
before reinstalling anything. For Bash or zsh, `type -a plt` can also help
identify an older executable or shell function earlier in the search path.

On Debian, Ubuntu or WSL2, inspect the installed and candidate package
versions:

~~~bash
apt-cache policy pantheon-local-tools
~~~

Use the [released installation instructions](https://github.com/zevarix/pantheon-local-tools/blob/v0.2.5/README.md#install)
for the installation method you chose. After a portable install or initial
shell-hook registration, open a new terminal if the current one has not
loaded the updated startup configuration. See the
[automatic terminal navigation reference](multidev.md#automatically-enter-the-new-checkout).

If APT reports a signature or key verification failure, stop and check the
[dedicated signed repository configuration](apt-repository.md). Do not
disable signature verification or trust an unverified replacement key.

## Check Terminus access

A known v0.2.5 problem ([issue #172](https://github.com/zevarix/pantheon-local-tools/issues/172))
can produce this combination:

~~~text
PASS  terminus-auth
FAIL  pantheon-sites
~~~

The authentication check can succeed when `terminus auth:whoami` returns
exit 0 but prints `You are not logged in.` Verify the actual output:

~~~bash
terminus auth:whoami
~~~

If it reports the intended authenticated account, check whether that account
can see the specific authorized site and its environments:

~~~bash
terminus env:list example-site --format=list --field=id
~~~

Replace the fictional site name with your intended site. This is a remote
read, not a create or deploy command. If the account is wrong, absent or
lacks access, resolve that through the
[Pantheon authentication guidance](https://docs.pantheon.io/machine-tokens)
and your authorized account/team access. Do not share machine tokens or
private SSH keys. A failed list operation is not proof the site does not exist.

After correcting the account or access, preview the intended PLT workflow
again. See the [first-site guide](first-site.md#1-prepare-your-workstation).

## Read the Doctor report

Doctor checks the workstation and accessible site estate:

~~~bash
plt doctor --timing
~~~

Use `--timing` to identify slow external reads. Doctor can inspect many sites;
a long scan does not imply a deadlock. Timing is diagnostic evidence, not a
timeout or performance guarantee. Ctrl-C cancels the scan.

| Report | Interpretation |
| --- | --- |
| PASS / INFO | Check succeeded or supplied useful information. |
| WARN | Follow-up is recommended; the diagnostic can still exit 0. |
| FAIL | A prerequisite, authority or safe workflow boundary is unresolved. |
| Not checked (`–`) | An earlier failure prevented this step from being inspected. |

Read the reported reason and next action. For example, a missing local
canonical checkout is a warning; an ambiguous route is a failure that can
prevent later Git checks. Neither result proves anything about whether
Drupal is running.

Diagnostic inspection is read-only. If interactive Doctor offers a guided
repair, review the exact action and its preview. Decline anything you do
not intend to change. The original report remains a pre-remediation
snapshot; a full rescan is optional and separately confirmed.

See [Doctor diagnostics](doctor.md#diagnostic-statuses) and
[guided remediation](doctor.md#guided-remediation).

## Resolve the Tag route

If a site has no matching configured route, or more than one route
without a unique preferred Tag, PLT refuses to choose a destination.

Inspect the local mappings and precedence rules:

~~~bash
plt config tag list
plt config tag prefer list
plt checkout example-site.dev --dry-run --format json
~~~

The structured result includes the site's action, reason and destination
when available. If routing is unresolved, a destination may be null.

With no configured Tag routes, canonical Dev checkouts use the configured
root and site name. With routes, compare the site's actual Pantheon Tags
with your intended local directory layout.

If overlapping routes are intentional, Doctor can offer a bounded
preference decision using the observed Tag membership. A preference
changes local routing for sites with the relevant overlap, not the remote
Tags. It is not a per-checkout override. Review the affected scope
before accepting or editing one.

Do not remove mappings merely to make a failed clone run. Correct the
route only when you know which directory should own the site; then preview
the target again. See [Tag routing and precedence](configuration.md#pantheon-tag-routing).

## Verify Git authority

Doctor can report an SSH host key needing verification or a changed host
key while inspecting the Dev Git repository. Treat this as an identity
check, not an inconvenience to bypass.

Use the intended site's supported Terminus Git connection read:

~~~bash
terminus connection:info example-site.dev --field=git_url
~~~

Compare the reported Git identity with your project and provider guidance.
For an existing checkout, inspect its configured origin:

~~~bash
git remote get-url origin
git status --short
git branch --show-current
~~~

Do not substitute a guessed Git URL, disable SSH host-key checking, or
accept a changed host key without independently verifying the expected
server fingerprint through the provider. A changed key and missing trust
entry have different implications; neither grants permission to rewrite
trust automatically.

Doctor's optional SSH/branch inspection guidance is read-only. It does
not change branches, edit `known_hosts`, or accept keys. Once Git access
and identity are established, rerun the exact checkout preview.

## Preserve the existing checkout

Canonical checkout and sync report local state before changing it:

~~~bash
plt checkout example-site.dev --dry-run --format json
~~~

Read the matching `results` entry, including `action`, `reason_code` and
`destination`.

| Action | Meaning and recovery |
| --- | --- |
| CLONE | Missing destination; review the plan before cloning. |
| CURRENT | Already current; verify you are in that checkout. |
| UPDATE | Clean checkout is behind; preview explicit checkout sync if you intend to update it. |
| SKIP | Existing local work must be preserved, or sync has no checkout to update. |
| BLOCKED | Unsafe or ambiguous route, origin, branch, destination or history. Inspect the reported reason. |

For an existing checkout, go to its actual destination and inspect:

~~~bash
git status --short
git branch --show-current
git remote get-url origin
git rev-parse HEAD
plt status
~~~

Do not force a reset, delete a directory, or change the origin merely to
satisfy PLT. An occupied non-repository directory also requires human
review; PLT cannot establish that its contents may be removed.

A successful canonical clone or sync that changes local state returns
exit code **10**. Read the outcome before assuming every nonzero code is
an error. See [checkout exit categories](checkout.md#structured-output-and-exit-categories).

For a Multidev destination that already exists after a failed bootstrap,
inspect the retained checkout rather than repeating the clone. See
[Multidev recovery](develop-multidev.md#6-recover-from-an-interrupted-or-failed-setup).

## Inspect provider configuration

Inside the intended checkout, use:

~~~bash
plt status
git status --short
~~~

Look for the recorded or detected provider and whether its base
configuration is present. Lando uses `.lando.yml`; DDEV uses
`.ddev/config.yaml`. DDEV setup also requires its Pantheon provider recipe.

If both provider configurations exist and selection is ambiguous, use the
project's chosen provider explicitly. Do not remove another provider's
configuration just to resolve detection. If recorded provider state
conflicts with missing or changed configuration, review the original
checkout and restore the correct project-owned configuration through its
normal workflow.

A PLT-managed canonical Dev checkout with no base provider recipe or
conflicting local overrides can use create-only initialization. For example:

~~~bash
plt provider init --provider lando --dry-run
~~~

For DDEV, choose `--provider ddev`. Review the preview and the
[provider initialization rules](first-site.md#3-inspect-the-checkout-and-provider)
before applying it. A generated recipe does not mean containers have
started. The existing Multidev clone workflow requires the base provider
configuration in the cloned code; it does not synthesize it.

## Diagnose provider startup

A failed setup at `provider-start` can be a provider/runtime problem,
not a Git or Pantheon checkout failure.

Start with read-only local checks:

~~~bash
docker info
docker context show
~~~

If Docker itself is unavailable, follow your installed runtime's startup
and diagnostic guidance. If the Docker CLI works but Lando reports
`ENOENT` for `/var/run/docker.sock`, compare the active Docker context's
endpoint with the socket mentioned by Lando:

~~~bash
docker context inspect "$(docker context show)"
~~~

A reported macOS case used a per-user Docker Desktop socket while Lando
looked for the default socket
([issue #171](https://github.com/zevarix/pantheon-local-tools/issues/171)).
This is one possible cause, not a universal diagnosis. Review
[Docker Desktop's supported socket settings](https://docs.docker.com/desktop/setup/install/mac-permission-requirements/)
and [Lando's configuration guidance](https://docs.lando.dev/config/global.html).
Do not create privileged symlinks or rewrite Docker configuration blindly.

After correcting the provider issue, work from the retained checkout
and review setup again. A successful PLT dry-run does not guarantee the
provider will start.

## Recover from failed setup

Setup stops at the first failed phase. Inspect the recorded result from
the retained local checkout:

~~~bash
plt status
git status --short
~~~

| Bootstrap step | Where to investigate |
| --- | --- |
| provider-start | Provider configuration and local container runtime. |
| composer-install | Provider-owned Composer error, project dependencies, scripts or authentication. |
| database-pull | Selected source, provider authentication, local import and Git safety. |
| drush-updb | Actual Drupal/database-update error in the selected provider. |
| drush-cr | Drupal cache-rebuild failure in the prepared runtime. |

Earlier phases may already have changed local containers, dependencies,
database state or project files. A recorded successful database pull and
a failed overall bootstrap can both be true.

Once you have resolved the specific failure, preview the same intended
setup. For example, if the retained Lando checkout was intended to use
the Test database:

~~~bash
plt setup --provider lando --database-source test --dry-run
~~~

Keep the original provider and intentional database source; the example
is not a new default.

!!! warning "Setup retries start from the first phase"
    A retry can import the database again. Preserve valuable local data
    and review the plan before removing the dry-run flag. Do not rerun a
    complete setup merely because one later step needs attention.

See the [setup failure contract](setup.md#failure-and-retry-behavior).

## Inspect the local runtime

If a local URL is missing or appears stale:

~~~bash
plt status
~~~

Status can report the provider's runtime URL, a recorded fallback, or no
URL. A fallback is not proof that the provider is running. Use the
project's provider inspection, such as `lando info` or
`ddev describe -j`, from the intended checkout.

Verify the actual application URL rather than constructing a hostname
from the site name. If the provider reports no usable URL, diagnose the
runtime with its supported tooling. If the URL loads but Drupal fails,
inspect the provider/application error and the checkout's last setup
phase. Do not reset Git, re-import content or export configuration simply
because a browser page failed.

See [local status and provider URL discovery](status.md#provider-url-discovery).

## Check data provenance

If database content or uploaded files do not match what you expected:

~~~bash
plt status
git rev-parse HEAD
git status --short
~~~

Compare the recorded database source, files source and Pantheon target
independently. A never-imported component may be `(not recorded)`. Setup
pulls the database only; it does not refresh files. A component-specific
pull updates only its own successful provenance.

If a provider pull fails or PLT reports that Git HEAD or tracked content
changed, stop. The recorded source may still describe an earlier successful
operation, not the current partial data state. Inspect and preserve the
resulting database, files and Git changes. PLT does not automatically
roll back provider side effects.

Only request another pull after identifying the intended source and local
component and preserving valuable local data. Use
[the independent refresh workflow](refresh-site.md#4-refresh-only-the-data-you-need).

## Review configuration failures

Run readiness before deciding on any export:

~~~bash
plt readiness
~~~

A completed full-export inspection may return exit 0 while reporting
configuration differences or a modified working tree. Read the report;
do not interpret exit 0 as permission to export.

An `overlay-delta` profile with `Owning validation: unavailable` is a
protected boundary, not evidence of bad YAML. Generic export is refused.
Do not switch strategies to bypass it.

If export reports a dirty configured directory, a path mismatch, or
unavailable Config Ignore state, address that specific preflight condition
before retrying. If Drush failed after writing configuration files, inspect
the partial changes and preserve them until their meaning is understood.
There is no automatic rollback.

See [configuration recovery](review-configuration.md#7-recover-safely-when-export-is-refused-or-fails).

## Reconcile remote creation

An error or interruption during `plt multidev create` does not establish
that the remote environment was never created. Inspect the intended site
through Terminus or the Pantheon Dashboard:

~~~bash
terminus env:list example-site --format=list --field=id
~~~

If the target exists, preserve it. When only the local handoff failed
and the destination is absent, use the existing-environment checkout
workflow. If a local checkout was retained, inspect that checkout first.

If remote state is unavailable or still uncertain, stop before another
create. Do not delete an environment as an automatic recovery step. See
[remote creation and verification](multidev.md#remote-mutation-and-verification).

## Report an unresolved problem

Record the installed PLT version, operating system, provider, exact
command, intended source/component, and the first relevant error. When
available, include the checkout's reported phase and the corresponding
exit category. Keep evidence from before and after a failed mutation
distinct.

Use `plt doctor --format json` for prompt-free diagnosis or
`plt status --format json` for local checkout inspection. Both commands
can contain private environment or path information. If you choose to
save an [operation record](cli-reference.md#json-and-records), choose
a new file outside the checkout to keep the Git working tree clean.

Before sharing logs or a record, remove tokens, login URLs, private
repository URLs, personal paths, site names and organization details.
Do not publish real database contents or private project configuration.
If the issue is reproducible with a fictional site and mock data, include
that minimal example and the expected versus actual behavior.

Consult the [compatibility contract](compatibility.md),
[structured output reference](structured-output.md), or the
[public issue tracker](https://github.com/zevarix/pantheon-local-tools/issues)
for known limitations. A diagnostic report is evidence for the next
decision, not blanket authorization to modify a project.
