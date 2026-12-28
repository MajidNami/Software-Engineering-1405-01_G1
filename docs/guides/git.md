# Git and GitHub for this repository

This guide covers only the Git you need for this repository. The full workflow and review rules are in [CONTRIBUTING.md](../../CONTRIBUTING.md).

## One-time setup

1. Install Git and set the name and email used in your commits. To keep your personal email out of this public history, you can use your GitHub noreply address, shown in GitHub under **Settings → Emails**.

   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "12345678+username@users.noreply.github.com"
   ```

2. Open the [course repository](https://github.com/MajidNami/Software-Engineering-1405-01_G1) on GitHub and click **Fork**. A team can share one fork: one member creates it and adds the others under the fork's **Settings → Collaborators**.

3. Clone the course repository and add the fork as a second remote, with the username of the fork's owner in place of `<username>`. If you have already cloned the course repository, run only the last command.

   ```bash
   git clone https://github.com/MajidNami/Software-Engineering-1405-01_G1.git
   cd Software-Engineering-1405-01_G1
   git remote add fork https://github.com/<username>/Software-Engineering-1405-01_G1.git
   ```

   The course repository is now `origin`, where the latest `main` comes from, and your fork is `fork`, where you push your branches. To sign in to GitHub from the command line, Git Credential Manager (bundled with Git for Windows) or `gh auth login` is enough.

## The cycle for each piece of work

```bash
git switch main
git pull                                   # latest main
git switch -c s4/docs/srs-p3               # a new branch for this work
git add services/s4/docs/srs.md
git commit -m "Convert the Phase 3 document to Markdown"
git push -u fork s4/docs/srs-p3            # then click "Compare & pull request" on GitHub
```

The PR goes from the branch in your fork to `main` of `MajidNami/Software-Engineering-1405-01_G1`.

Each branch is for one small piece of work. Commit in small steps and open the PR early; small PRs are reviewed and merged sooner. After the merge, switch back to `main`, run `git pull` and start a new branch for the next task.

If a reviewer requests changes, add commits to the same branch and `git push`; the PR updates automatically.

## Common problems

| Problem | Solution |
| --- | --- |
| `git push` fails with `Permission denied` or error 403 | The push went to the course repository. Push the branch to your fork: `git push -u fork <branch>` |
| You cloned your fork, so `origin` is the fork | Run `git remote rename origin fork`, `git remote add origin https://github.com/MajidNami/Software-Engineering-1405-01_G1.git`, `git fetch origin` and `git branch -u origin/main main`. The commands in this guide then work as written |
| You started working on `main` | Create a branch with `git switch -c <branch>`; your changes and commits come with you. Then run `git branch -f main origin/main` |
| GitHub reports a conflict with `main` | Run `git pull origin main`, resolve the conflicts in the listed files, then `git add`, `git commit` and `git push` |
| You committed a `.env` file or a secret | Follow [SECURITY.md](../../SECURITY.md); revoke the secret first |
| The checks do not start on your first PR | They wait for the course staff to approve the run; no action is needed |
| The `ci-ok` check is red | Click **Details**; each check says how to fix it. Run `python scripts/se.py check` before pushing |
| The PR needs a review | Send the PR link to a teammate, who reviews it under **Files changed**. The team's coach then approves and merges it |
