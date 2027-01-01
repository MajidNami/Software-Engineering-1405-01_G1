# Continuous integration and delivery

## Staff setup

1. Keep students on forks. Register GitHub logins in the catalog's team members lists. Run `python scripts/se.py generate` for membership changes. Review the generated team headers. See [repository settings](repo-settings.md) for upstream access.
2. After the ownership workflow lands on the default branch, open a PR to exercise it. Require both `team-ownership` and `ci-ok` on main and require code owner review. The trusted workflow reads only the base checkout and computes the PR diff from its merge base. It posts a status on the exact head commit. A student can edit one team's service and contract folders. Moves include both paths. Shared changes require a staff login.
3. During `registration: warn`, coaches verify any unregistered author manually. An unregistered account can submit changes to **any single team** until staff set `registration: strict`. Shared or mixed-team edits fail throughout. Recheck open PRs after roster or policy changes.
4. Allow GitHub-hosted runners, the official GitHub actions and publishing to the repository owner's GHCR namespace. Ensure the repository has write access to existing packages of the same names. Review package visibility separately. No server credentials are needed.
5. Leave each team at `implementation: pending` during requirements work. The first implementation may land while pending. Run `python scripts/se.py test s4` locally before requesting activation. Staff change that team's state to `development` in a separate PR. Activation itself triggers verification and the first release on merge. There is no third approval state.

## What runs

PRs and pushes to main run repository checks and changed contract checks. PRs also validate the PR form. Pending teams have no mandatory Docker job. For development teams, changes under the team documentation directory and Markdown edits skip builds. Tests under the top-level tests directory trigger verification only. Other service changes trigger verification and, on main, delivery. Shared tooling changes also check the Django skeleton and exercise the delivery tests.

A build checks the [Docker contract](docker.md), runs the team's test command, starts the runtime without rebuilding and probes health independently. A failing job blocks the aggregate check. The login used to publish packages is available only in a separate release job. Fork runs never publish.

On a successful main run, the service job exports each locally built runtime image by its running container's image ID. It omits test services and upstream dependencies. A fresh release runner loads that short-lived artifact and pushes the verified IDs to GHCR. The workflow summary records each commit tag and registry digest. For example, the S4 web image uses `ghcr.io/<owner>/se1-s4-web:sha-<full-commit>`. Use the digest when deploying later. If publishing fails, inspect the release job and rerun while the verified artifact is available (two days). Otherwise rerun the whole workflow.

The integration workflow runs nightly at 01:17 UTC, on demand and on relevant catalog or infrastructure changes. It starts development projects together, checks their HTTP endpoints and probes each web service from the shared network. An empty cohort succeeds with a message. This smoke test does not verify business journeys. Run `python scripts/se.py integration` locally to reproduce it.

## Verification and rollout

Run `python -m unittest discover -s scripts/tests -v` with the Compose CLI installed. The template job additionally builds, tests, probes and exports a disposable S1 reference project on a hosted runner. Verify the first real package and digest in the release job after activation.

The milestone ends at image publication. Server access, production configuration and rollback are deferred. See the [approved specification](../specs/docker-delivery.md).
