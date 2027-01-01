# Contributing

Work on a branch in a fork of this repository and send it here as a pull request (PR); no invitation or write access is needed. Changes reach `main` only through a PR that a teammate has reviewed and the team's coach has approved, and `main` must always run.

## Workflow at a glance

Fork the repository and add the fork as a remote named `fork` once, as described in the [Git guide](docs/guides/git.md#one-time-setup). Then, for each piece of work:

```bash
git switch main && git pull                 # 1. start from the latest main
git switch -c s4/feat/trail-alerts          # 2. one branch per small piece of work
# … edit, commit, edit, commit …
python scripts/se.py check                  # 3. the same checks CI runs
git push -u fork s4/feat/trail-alerts       # 4. push to the fork and open a PR on GitHub
```

When the PR is opened, CI runs the checks and a teammate reviews the change. If a check fails or the reviewer requests changes, keep working on the same branch; the PR updates automatically. On your first PR, the checks may start only after the course staff approve the run.

## Branch names and PR titles

| Item | Format | Example |
| --- | --- | --- |
| Branch | `<service-folder>/<type>/<short-description>` | `s4/feat/trail-alerts`, `s4/docs/srs-p3`, `s5a/contract/v0.2` |
| PR title | `<type>(<service-folder>): <description>` | `feat(s4): notify users when a trail is closed` |

Types: `feat` new feature, `fix` bug fix, `docs` documentation, `contract` API contract, `test` tests, `refactor` code change without behavior change, `chore` maintenance such as configuration.

PR titles follow [Conventional Commits](https://www.conventionalcommits.org/). PRs are squash-merged, so the title becomes the commit message on `main`. Commit messages inside a branch are free-form.

## PR description

The PR template asks five short questions. Questions 1, 2 and 4 are required and a one-line answer is enough; fill in 3 and 5 only when they apply.

| # | Question |
| --- | --- |
| 1 | What changed and why |
| 2 | Related work: task key on the team board or issue number (`Closes #12`) |
| 3 | Tests added or run |
| 4 | Use of AI: whether it was used, for what, and how its output was checked |
| 5 | For UI changes, screenshots before and after |

## Review and merge

- Every PR is reviewed by a teammate, then approved and merged by the team's coach.
- A PR changes only its own team's folders, `services/<team>/` and `contracts/<team>/`.
- New commits dismiss earlier approvals.
- All review conversations must be resolved before merging.
- PRs are merged with squash only, so the history of `main` stays linear. Force pushes and deleting `main` are blocked.
- Branches do not need to be up to date with `main` before merging.

## Which checks block a merge

Content checks (build, tests, contracts and secrets) always block a merge. Form rules block only when they protect `main` and take less than a minute to fix; all other rules are warnings. Every check message says what is wrong and how to fix it.

| Rule | Level | How to fix |
| --- | --- | --- |
| Review by a teammate and approval by the team's coach | Required | Send the PR link to a teammate |
| `ci-ok` check is green | Required | Open the failed check and read its message |
| No secrets, forbidden files (such as `.env`, `.idea`, `*.sqlite3`, `node_modules`, `__pycache__`) or files over 2 MB | Required | Remove the file and add it to `.gitignore`; for secrets, see [SECURITY.md](SECURITY.md) |
| No PDF or Office files in documentation folders | Required | Convert to Markdown |
| PR title format | Required | Edit the PR title |
| PR description questions 1, 2 and 4 | Required | Edit the PR description |
| Review conversations resolved | Required | Reply and resolve |
| Only your own team's folders are changed | Required | Move the other files to a separate PR |
| Docker build, team tests and health of a service that has code | Required | `python scripts/se.py test s4` |
| Python code formatting | Recommended for Django | `python scripts/se.py fix s4` |
| `srs.md` structure, internal links and consistency with the catalog | Required | `python scripts/se.py check` |
| Branch name | Warning | — |
| PR larger than about 400 lines | Warning | Split the work into smaller PRs when possible |
| Lint findings | Warning | `python scripts/se.py fix s4` |

## Working with other teams

Every conversation between two teams is an issue created from a form, and only what is recorded in the issue counts. There are four forms: contract request, contract change request, integration bug and boundary question. Blank issues are disabled; general course questions belong on the course forum.

Labels are applied automatically: `svc:` from the paths a PR changes, and `provider:` and `consumer:` from the issue form. A `status:` label tracks each request:

| Label | Meaning |
| --- | --- |
| `status:registered` | Recorded in the team's documents, not yet sent to the provider |
| `status:negotiating` | The two teams are discussing the request |
| `status:accepted` | Accepted by the provider, not yet published in the contract |
| `status:published` | Published in a contract version |
| `status:changed-or-rejected` | Changed or rejected, with a reason |
| `status:escalated` | Escalated to the course staff |

How contracts are published and versioned is described in [`contracts/README.md`](contracts/README.md).

## Documents

Team documents are Markdown files in the service's `docs/` folder. Diagrams are written in Mermaid inside the document so they are reviewed like code. Requirement IDs from the Phase 3 document (`US-01`, `FR-01.2`) never change inside the team's document and are prefixed with the team code when referenced from elsewhere, for example `S4:FR-01.2`. See the [writing guide](docs/guides/writing.md).
