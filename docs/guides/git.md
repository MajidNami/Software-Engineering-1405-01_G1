# Git and GitHub for this repository

This guide covers only the Git you need for this repository. The full workflow and review rules are in [CONTRIBUTING.md](../../CONTRIBUTING.md).

## One-time setup

1. Install Git and set the name and email used in your commits. To keep your personal email out of this public history, you can use your GitHub noreply address, shown in GitHub under **Settings → Emails**.

   ```bash
   git config --global user.name "Your Name"
   git config --global user.email "12345678+username@users.noreply.github.com"
   ```

2. Accept the repository invitation and clone the repository. To sign in to GitHub from the command line, Git Credential Manager (bundled with Git for Windows) or `gh auth login` is enough.

   ```bash
   git clone https://github.com/MajidNami/Software-Engineering-1405-01_G1.git
   ```

## The cycle for each piece of work

```bash
git switch main
git pull                                   # latest main
git switch -c s4/docs/srs-p3               # a new branch for this work
git add services/s4/docs/srs.md
git commit -m "Convert the Phase 3 document to Markdown"
git push -u origin s4/docs/srs-p3          # then click "Compare & pull request" on GitHub
```

Each branch is for one small piece of work. Commit in small steps and open the PR early; small PRs are reviewed and merged sooner. After the merge, switch back to `main`, run `git pull` and start a new branch for the next task.

If a reviewer requests changes, add commits to the same branch and `git push`; the PR updates automatically.

## Common problems

| Problem | Solution |
| --- | --- |
| Push to `main` is rejected | `main` cannot be changed directly. Create a branch with `git switch -c <branch>`; uncommitted changes come with you |
| GitHub reports a conflict with `main` | Run `git pull origin main`, resolve the conflicts in the listed files, then `git add`, `git commit` and `git push` |
| You committed a `.env` file or a secret | Follow [SECURITY.md](../../SECURITY.md); revoke the secret first |
| The `ci-ok` check is red | Click **Details**; each check says how to fix it. Run `python scripts/se.py check` before pushing |
| The PR needs an approval | Ask a teammate to review it under **Reviewers**; authors cannot approve their own PRs |
