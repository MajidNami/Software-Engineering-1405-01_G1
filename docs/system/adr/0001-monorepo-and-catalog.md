# ADR-001: One repository for all teams, with the catalog as the single source of truth

- **Status:** Accepted
- **Date:** 2026-12-13

## Context

Eleven teams build eight services, and every service depends on data and capabilities of others. Teams need to read and comment on each other's documents and contracts, and every change must be reviewed before it reaches the main branch. The list of services, teams and folder owners is needed in several places: CODEOWNERS, labels, issue forms, the local run of the whole system and the repository front page.

## Decision

- All teams work in one repository. Each team has a folder in `services/` and one in `contracts/`, named after the team code rather than the team or service name.
- Teams work on branches in forks of this repository. Every change is merged through a PR reviewed by a teammate and approved by the team's coach. (Changed on 2026-12-27; the original decision was write access for every team member, without forks.)
- `catalog/services.yaml` is the only place where services, teams, members and ports are defined. Dependent files are generated from it with `python scripts/se.py generate`, and CI blocks a merge when they are out of date.

## Consequences

- Adding a service takes one catalog entry and one PR, and no other team's folder changes.
- Renaming a service or a team does not move any file.
- Running every check for every team would be slow, so CI runs only the checks for changed paths.
- Generated files must not be edited by hand; the CI message shows the command that fixes them.
