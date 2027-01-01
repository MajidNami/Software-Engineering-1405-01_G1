# ADR-003 Docker delivery and team ownership

- **Status** Accepted
- **Date** 2026-12-30

## Context

Teams use different technologies and contribute through forks under ADR-001. The repository-wide student Write role described in ADR-002 conflicts with that workflow. Requiring a shared file edit for a new runnable service also conflicts with team boundaries.

## Decision

Keep the catalog and organization team sync. Give student teams read access upstream and assign required code owner reviews to staff. Use a trusted PR status to enforce the author's team boundary. Teammate reviews and coach approvals remain course requirements. This revises the access and ownership provisions of ADR-002.

Generate local Compose includes at run time. Staff activate Docker checks and continuous delivery per team. Each team supplies its test command and a web health endpoint. Publish verified runtime images independently after successful merges.

## Consequences

Staff must protect main with both required checks and maintain the roster. Team folders are sufficient for student changes. A team can run its own project while another is still writing requirements. The [staff guide](../../guides/ci-cd.md) describes activation and release verification.
