# Repository settings

This guide is for the course staff only. All settings are made once, by the repository owner, under **Settings**.

## 1. General

| Section | Setting |
| --- | --- |
| Features | Issues on; Wiki, Projects and Discussions off |
| Pull Requests | Only **Allow squash merging** on, with the default message **Pull request title and description**; **Allow merge commits** and **Allow rebase merging** off |
| Pull Requests | **Automatically delete head branches** on |

## 2. Rules → Rulesets → New branch ruleset

| Setting | Value |
| --- | --- |
| Ruleset name | `main` |
| Enforcement status | Active |
| Bypass list | Repository admin (emergencies only) |
| Target branches | Include default branch |
| Restrict deletions | On |
| Require linear history | On |
| Require a pull request before merging | On: required approvals = 1; dismiss stale pull request approvals when new commits are pushed; require review from Code Owners; require conversation resolution before merging; allowed merge methods = Squash |
| Require status checks to pass | On: `ci-ok`; **Require branches to be up to date before merging** off |
| Block force pushes | On |

The `ci-ok` check appears in the list after CI has run once.

## 3. Code security

Turn on secret scanning and push protection, Dependabot alerts and Dependabot security updates.

## 4. Actions → General

Under **Workflow permissions**, choose **Read repository contents and packages permissions** and leave **Allow GitHub Actions to create and approve pull requests** off. Each workflow declares the permissions it needs.

## 5. Members and teams

1. Add the GitHub usernames of each team's members to `members` in [`catalog/services.yaml`](../../catalog/services.yaml), run `python scripts/se.py generate` and merge the result through a PR.
2. Under **Settings → Collaborators**, invite each member with the **Write** role and each coach with the **Triage** role. CODEOWNERS only recognizes users with write access.

## 6. Labels

After the first PR is merged, run the **Sync labels** workflow once from the Actions tab (**Run workflow**). It creates the labels in `.github/labels.yml` and runs again whenever that file changes. GitHub's default labels, such as `bug` and `enhancement`, can be deleted by hand.

## 7. Moving to a GitHub organization

If the repository is transferred to an organization, the settings above and the history are kept. Each team can then get a GitHub team, and CODEOWNERS can be generated with team names instead of usernames.
