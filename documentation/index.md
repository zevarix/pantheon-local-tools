# Pantheon Local Tools documentation

**Stable release v0.2.5.** This documentation uses the released source at commit `4e4eada609ecb33d56b8f0eebbfb08e83392c769`. Newer unreleased commands are not included. The installed version and CLI help remain authoritative for your environment.

Pantheon Local Tools (PLT) is a provider-neutral CLI for repeatable Pantheon local development using DDEV and Lando. It coordinates Terminus, Git, the local provider, Composer, and Drush while preserving their respective responsibilities.

## Start here

**[Your first local Drupal site](first-site.md)** takes you from installation and a checkout preview to a running local site. It explains what each step does, what to verify, and how to recover safely.

Already know what you need? Choose a task:

| I want to… | Read |
| --- | --- |
| Install PLT or check my workstation | [Signed APT installation](apt-repository.md), [Doctor diagnostics](doctor.md), [released install options](https://github.com/zevarix/pantheon-local-tools/blob/v0.2.5/README.md#install) |
| Configure checkout destinations | [Configuration and Tag routing](configuration.md) |
| Clone or update Dev code | [Canonical Dev checkouts](checkout.md) |
| Work with a feature environment | [Develop in an isolated Multidev checkout](develop-multidev.md), [Multidev reference](multidev.md) |
| Prepare a local Drupal runtime | [Setup](setup.md), [local status](status.md) |
| Refresh code, the local database or files | [Refresh code and data safely](refresh-site.md), [Data pulls](pull.md) |
| Inspect many sites without changing them | [Estate status](estate-status.md) |
| Review or export Drupal configuration | [Review and export Drupal configuration safely](review-configuration.md), [readiness](readiness.md), [export reference](config-export.md) |

**Stuck on an error?** Use [Troubleshoot a PLT workflow](troubleshoot.md)
to find the symptom, check the responsible tool, and recover safely.

## Understand the boundaries

Start with [How PLT fits into your development workflow](how-plt-works.md) for illustrated explanations of tool authority, built-in workflows, and mutation boundaries.

[Provider architecture](local-provider-architecture.md) explains the responsibilities of Terminus, Git, and your local provider. [Interaction and consent](interaction.md) describes read-only diagnostics and explicit mutation. [Workflow architecture](workflows.md) explains built-in workflow state and the current extension boundaries.

For exact commands and supported behavior, use [compatibility and command surface](compatibility.md), `plt help` or `plt help COMMAND`. [Structured output](structured-output.md) covers machine-readable results and exit categories.

## About this documentation

The released Markdown references remain authoritative for the selected version; the task-oriented guides are reviewed against the same pinned source. Maintainer validation and release material is separate in the navigation.

Return to the [product homepage](https://plt.zevarix.com/) for package installation. View the [theme source and credits](theme-provenance/CREDITS.txt), [original collection credits](theme-provenance/SOURCE-CREDITS.txt) and [MIT license](theme-provenance/LICENSE.txt).
