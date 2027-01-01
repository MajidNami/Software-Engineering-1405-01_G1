# ADR-002: A GitHub organization, with teams managed from the catalog

- **Status:** Withdrawn on 2027-01-01. The organization was not created: students contribute through forks ([ADR-001](0001-monorepo-and-catalog.md)) and need no access to manage.
- **Date:** 2026-12-13

## Context

About forty students in eleven teams need write access to this repository, and each team folder needs its own reviewers. In a personal account every student is a separate collaborator: CODEOWNERS has to list usernames, access is granted one person at a time, and there is no way to notify a whole team. Membership also changes during the term, and those changes have to reach CODEOWNERS, access and the team pages together.

## Decision

- The repository belongs to a GitHub organization on the Free plan. Each term gets its own repository in the same organization.
- Each student team has a GitHub team named after its team code (`S5A` → `@<org>/s5a`), and the course staff have a `staff` team.
- `catalog/services.yaml` stays the single source of members. The **Sync teams** workflow creates the teams, invites and removes members, and sets each team's access to the repository whenever the catalog changes on `main`.
- When `org` is set in the catalog, CODEOWNERS names teams instead of people.
- The workflow uses a fine-grained token stored in the `org-admin` environment, which only `main` can use.

## Consequences

- Adding or moving a student is a one-line catalog change reviewed in a PR, and the PR history records who had access and when.
- Teams can be mentioned in issues and reviews (`@<org>/s5a`), which notifies every member.
- The token expires at the end of the term and has to be renewed by the staff.
- Membership changes made by hand on a catalog team are undone by the next sync; teams outside the catalog, such as `coaches`, are managed by hand.
