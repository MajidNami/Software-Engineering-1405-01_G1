# Repository settings

This guide is for the course staff only. The repository belongs to a GitHub organization, so each team is a GitHub team and access is managed from the catalog. Every step is done once, by an organization owner. The reasons are recorded in [ADR-002](../system/adr/0002-github-organization.md).

## 1. Organization

1. Create the organization on the **Free** plan (profile picture → **Your organizations** → **New organization**). Choose a name that can stay for later terms; each term gets its own repository in the same organization.
2. Under the organization's **Settings → Member privileges**:

   | Setting | Value |
   | --- | --- |
   | Base permissions | No permission |
   | Repository creation | Public and private both off |
   | Allow members to create teams | Off |

3. Under the organization's **Settings → Actions → General**, choose **Allow *organization*, and select non-*organization*, actions and reusable workflows** with only **Allow actions created by GitHub** checked, and set **Workflow permissions** to **Read repository contents and packages permissions**. Every workflow in this repository uses only actions published by GitHub.
4. Transfer the repository to the organization: repository **Settings → General → Danger Zone → Transfer ownership**. History, issues, pull requests, labels and workflow runs move with it, and GitHub redirects the old address.
5. Set `org` in [`catalog/services.yaml`](../../catalog/services.yaml) to the organization name, run `python scripts/se.py generate` and merge the result through a PR. From then on, CODEOWNERS assigns required reviews to `@<org>/staff`. Student teams contribute from forks under [ADR-003](../system/adr/0003-docker-delivery.md).

## 2. General

| Section | Setting |
| --- | --- |
| Features | Issues on; Wiki, Projects and Discussions off |
| Pull Requests | Only **Allow squash merging** on, with the default message **Pull request title and description**; **Allow merge commits** and **Allow rebase merging** off |
| Pull Requests | **Automatically delete head branches** on |

## 3. Rules → Rulesets → New branch ruleset

| Setting | Value |
| --- | --- |
| Ruleset name | `main` |
| Enforcement status | Active |
| Bypass list | Organization admin (emergencies only) |
| Target branches | Include default branch |
| Restrict deletions | On |
| Require linear history | On |
| Require a pull request before merging | On: required approvals = 1; dismiss stale pull request approvals when new commits are pushed; require review from Code Owners; require conversation resolution before merging; allowed merge methods = Squash |
| Require status checks to pass | On: `ci-ok` and `team-ownership`; **Require branches to be up to date before merging** off |
| Block force pushes | On |

Both checks must run before selection. See the [delivery guide](ci-cd.md) for rollout.

## 4. Code security

Turn on secret scanning and push protection, private vulnerability reporting, Dependabot alerts and Dependabot security updates.

## 5. Actions → General

Under **Workflow permissions**, choose **Read repository contents and packages permissions** and leave **Allow GitHub Actions to create and approve pull requests** off. Each workflow declares the permissions it needs.

## 6. Teams and members

The **Sync teams** workflow keeps the organization's teams in line with the catalog. It creates a `staff` team and one team per student team, named after the team code (`S5A` → `@<org>/s5a`); invites members who are listed in the catalog; removes members who are no longer listed; and gives each team its access to this repository:

| Team | Access |
| --- | --- |
| `staff` | Maintain |
| Team of an active or proposed service | Read |
| Team of a frozen or retired service | Read |

Teams that are not in the catalog, such as `coaches`, are never changed.

### One-time setup

1. Create a fine-grained personal access token at **Settings → Developer settings → Personal access tokens → Fine-grained tokens**:

   | Field | Value |
   | --- | --- |
   | Resource owner | The organization |
   | Expiration | The end of the term |
   | Repository access | Only this repository |
   | Repository permissions | Administration: Read and write |
   | Organization permissions | Members: Read and write |

   If the organization requires approval for tokens, approve it under the organization's **Settings → Personal access tokens → Pending requests**.
2. In this repository, open **Settings → Environments → New environment** and name it `org-admin`. Under **Deployment branches and tags**, allow only `main`. Add the token as the environment secret `ORG_ADMIN_TOKEN`. Because only `main` can use this environment, a workflow pushed to another branch cannot read the token.
3. Run **Sync teams** once from the Actions tab (**Run workflow**).

### Day to day

1. Add each member's GitHub username to `members` in [`catalog/services.yaml`](../../catalog/services.yaml), run `python scripts/se.py generate` and merge the result through a PR. **Sync teams** runs on its own after the merge, and its summary lists every invitation and removal.
2. Members get an invitation by email and on GitHub. Students review their teammates’ PRs. Staff provide the required code owner approval.
3. Include coaches who approve and merge PRs in the staff roster. Review existing direct permissions separately when moving to forks.
4. When the token expires, create a new one and replace the secret.

## 7. Labels

After the first PR is merged, run the **Sync labels** workflow once from the Actions tab (**Run workflow**). It creates the labels in `.github/labels.yml` and runs again whenever that file changes. GitHub's default labels, such as `bug` and `enhancement`, can be deleted by hand.
