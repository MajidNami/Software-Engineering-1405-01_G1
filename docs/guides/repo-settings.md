# Repository settings

This guide is for the course staff only. Every step is done once by the owner of the repository, under **Settings**.

## 1. General

| Section | Setting |
| --- | --- |
| Features | Issues, Wiki, Projects and Discussions off |
| Pull Requests | Only **Allow squash merging** on, with the default message **Pull request title and description** |
| Pull Requests | **Automatically delete head branches** on |

## 2. Rules → Rulesets → New branch ruleset

| Setting | Value |
| --- | --- |
| Ruleset name | `main` |
| Enforcement status | Active |
| Bypass list | Repository admin, **For pull requests only** |
| Target branches | Include default branch |
| Restrict deletions | On |
| Block force pushes | On |
| Require a pull request before merging | On: required approvals = 1; dismiss stale pull request approvals when new commits are pushed; require conversation resolution before merging; allowed merge methods = Squash |
| Require status checks to pass | On: `ci-ok`; **Require branches to be up to date before merging** off |

`ci-ok` collects the results of every other check.

## 3. Code security

Turn on secret scanning and push protection, private vulnerability reporting, Dependabot alerts and Dependabot security updates.

## 4. Actions → General

| Section | Setting |
| --- | --- |
| Approval for running fork pull request workflows | **Require approval for first-time contributors who are new to GitHub** |
| Workflow permissions | **Read repository contents and packages permissions**; **Allow GitHub Actions to create and approve pull requests** off |

Each workflow declares the permissions it needs.

## 5. Staff and members

Coaches who approve and merge PRs need write access to the repository and an entry under `staff` in [`catalog/services.yaml`](../../catalog/services.yaml). Students need no access. Add their GitHub usernames to `members` of their team, run `python scripts/se.py generate` and merge the result through a PR.
