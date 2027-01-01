# Continuous integration and delivery

CI runs on every PR and every push to `main`. Its result is one check, `ci-ok`, and a PR is merged only when it is green.

## What runs

| Job | When | What it does |
| --- | --- | --- |
| Repository checks | Always | The same as `python scripts/se.py check`, and a search for secrets |
| PR title and description | On every PR | Checks the [PR rules](../../CONTRIBUTING.md#branch-names-and-pr-titles) |
| Team folders | On every PR | Checks that a student changes only `services/<team>/` and `contracts/<team>/` of one team |
| Contract | A contract changed | Checks the OpenAPI rules in [`contracts/`](../../contracts/README.md) |
| Service | The code of a team that has a `compose.yaml` changed | The same as `python scripts/se.py test s4`: builds the images, runs the team's tests and probes `/health/` |
| Template, integration | Shared files changed | Checks the Django skeleton, the repository tool and all services together |
| Release | The code of a service was merged and every check passed | Publishes the image that was tested |

A change in `docs/` or in a Markdown file does not build the service, and a change in `tests/` alone does not publish it. Nothing has to be switched on per team: the checks of a service start with the PR that adds its `compose.yaml`.

The integration job also runs every night. It starts all services that have code and probes each of them from the shared network; it does not test user journeys. Run `python scripts/se.py integration` to reproduce it.

## Published images

After a merge, the images the team builds are pushed to the GitHub container registry, without the test image and without standard images such as PostgreSQL. The name has the service and the commit, for example `ghcr.io/majidnami/se1-s4-web:sha-<full-commit>`, and the summary of the run lists each tag with its digest. A server needs only this image, a PostgreSQL database and the environment variables of the service. See the [specification](../specs/docker-delivery.md) for the design.

If publishing fails, rerun the release job within two days; later, rerun the whole workflow. PRs from forks never publish.

## For the course staff

- **Members.** Add GitHub usernames to `members` in the [catalog](../../catalog/services.yaml), run `python scripts/se.py generate` and merge the result through a PR.
- **Team folders.** The check takes its script and the member lists from `main`. With `registration: warn`, an author who is not registered may change the folders of any single team and gets a warning, so the coach verifies the membership. Set `registration: strict` when all members are registered. Changes to shared files always need a staff account.
- **Changes under `.github/`.** Workflow files come from the PR itself, so review them with care.
- **Visibility of images.** A new package is private. Make it public once in its package settings, or sign the server in with a token that has `read:packages`.
- **Tests of the repository tool.** Run `python -m unittest discover -s scripts/tests`; Docker Compose must be installed.
