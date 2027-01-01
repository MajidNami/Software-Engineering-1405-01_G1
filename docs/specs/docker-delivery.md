# Docker delivery for independent course services

Amended on 2027-01-01 by [ADR-003](../system/adr/0003-docker-delivery.md): the checks and the publishing of a team start with its `compose.yaml`, without staff activation, and the organization support of ADR-002 is withdrawn.

## Problem Statement

Eleven student teams share a public repository. As course staff, we need each team to contribute safely within its service boundary and deliver independently. The current checks assume Django. A provider can skip those checks by using another stack. Adding the first runnable service also requires a shared generated change outside the team's folders. We need reproducible tests and traceable images before provisioning a server.

## Solution

Teams supply a standalone Compose project with a uniform web endpoint and test command. One course CLI validates and runs any selection of teams. A trusted ownership check protects shared work. GitHub Actions verifies changed services independently and publishes the tested application images after merge. Scheduled integration exercises the participating services together.

## User Stories

1. As a student, I want to read other teams' work, so that I can understand provider contracts.
2. As a student, I want to submit changes from a fork, so that I can work without upstream write access.
3. As a student, I want ownership errors to identify the affected team, so that I can split a misplaced change.
4. As a coach, I want warnings for unregistered contributors during onboarding, so that I can verify membership manually.
5. As a course manager, I want to end that grace period centrally, so that unregistered changes fail automatically.
6. As a staff member, I want to maintain shared tooling, so that students never need to edit deployment configuration.
7. As a team, I want a pending phase, so that I can write requirements before containers exist.
8. As a coach, I want to activate one team independently, so that teams sharing a service code can progress separately.
9. As a developer, I want my choice of framework and datastore, so that course infrastructure imposes no language dependency.
10. As a Django developer, I want a working reference service, so that I can start from a tested example.
11. As a team, I want my own database, cache and workers, so that integrations respect data ownership.
12. As a developer, I want to run my stack alone, so that I can iterate without unrelated services.
13. As a consumer, I want to run selected providers alongside my service, so that I can exercise cross-service calls.
14. As a developer, I want to stop the system without losing local volumes, so that my test data survives.
15. As a student, I want the same test command locally and in CI, so that failures are reproducible.
16. As a coach, I want an independent health probe, so that a successful test command alone cannot hide a broken startup.
17. As a reviewer, I want dangerous Compose settings rejected before execution, so that reviewing custom stacks is manageable.
18. As an author, I want documentation edits to skip image builds, so that small changes get fast feedback.
19. As a provider, I want contract checks to keep running, so that consumers can rely on published descriptions.
20. As a maintainer, I want integration runs on demand, nightly and after shared changes, so that problems surface before Integration Day.
21. As a maintainer, I want each successful release linked to a commit and image digest, so that I can identify exactly what was verified.
22. As an operator, I want custom worker images included and upstream and test images excluded, so that the registry contains only deployable course artifacts.
23. As a course manager, I want publishing credentials isolated from student workloads, so that fork tests cannot publish releases.
24. As a team, I want test-only edits to exercise the service without publishing it, so that release history reflects application changes.

## Implementation Decisions

- Preserve ADR-001's monorepo, service catalog and fork reviews. Retain ADR-002's organization support. Compare the PR author's login and both sides of moves against the base revision's roster and policy. Allow only the team's service and contract folders. Staff maintain shared files.
- Add a per-team implementation field with pending and development states, separate from the service lifecycle. Start all student teams pending. Staff activation triggers verification and delivery. Keep staff mocks separate.
- Extend the existing CLI with validation, build and test commands. Generate the combined Compose model on demand. Support standalone, selected and whole-system runs.
- Require prefixed web and test services, HTTP port 8000, a successful health endpoint, team-local build contexts, named storage and a test profile. Restrict host access, build options, published ports and network configuration. Keep optional dependencies private to the team.
- Retain Django as an example. Let teams define their own tests and independently probe web health. Preserve contract checks and the aggregate CI decision.
- Use changed paths to select work. Publish only verified custom runtime images from successful main builds to GHCR. Identify each image by owner, team, component, commit and digest. Keep registry credentials out of builds and tests.
- Run integration nightly, manually and for relevant shared infrastructure changes. Report an empty cohort explicitly.

## Testing Decisions

- Assert observable results through CLI exit status, diagnostics, Compose configuration, GitHub Actions checks and published image metadata. Avoid coupling tests to private helper calls.
- Extend the existing repository check, changed-path helper and Django health test pattern. Exercise temporary Git histories for authorization, activation, moves, deletions and release selection. Test onboarding and strict membership.
- Validate good and rejected Compose projects through the CLI. Exercise the reference service on a hosted Docker runner, including test failures, HTTP readiness and cleanup. Check multi-team startup and API reachability when teams participate.
- Verify that failed checks and fork PRs cannot publish, test-only images stay out of the registry and publishing uses the verified image identities.

## Out of Scope

Server provisioning, live deployment, automatic rollback, gateway routing, authentication, DNS, TLS, monitoring, production secrets, backups and resource budgets remain separate work. Coverage thresholds and language-specific test enforcement are outside this milestone.

## Further Notes

The release milestone ends at GHCR. Later deployment should roll back only the failed application image and preserve data. A healthy endpoint establishes startup readiness only. Coaches still review the quality of student tests and the safety of Docker configuration.
