#!/usr/bin/env python3
"""Helpers that only GitHub Actions runs. Students use scripts/se.py instead.

python scripts/ci.py changes BASE HEAD   paths changed by a PR or push, as job outputs
python scripts/ci.py pr-check            PR title and description (reads the event file)
python scripts/ci.py lint-md             markdownlint on changed Markdown, as warnings
python scripts/ci.py issue-labels        provider:/consumer: labels from an issue form
python scripts/ci.py sync-labels         create or update labels from .github/labels.yml
python scripts/ci.py sync-teams          organization teams, members and access from the catalog
                                         (add --dry-run to print the plan without changing anything)
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import yaml  # noqa: E402

import catalog as cat_mod  # noqa: E402

ROOT = cat_mod.ROOT
MARKDOWNLINT = "markdownlint-cli2@0.24.2"


def output(name: str, value: object) -> None:
    line = f"{name}={json.dumps(value, ensure_ascii=False)}"
    print(line)
    target = os.environ.get("GITHUB_OUTPUT")
    if target:
        with open(target, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def summary(text: str) -> None:
    target = os.environ.get("GITHUB_STEP_SUMMARY")
    if target:
        with open(target, "a", encoding="utf-8") as f:
            f.write(text + "\n")


def event() -> dict:
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        return json.load(f)


def git_lines(*args: str) -> list[str]:
    out = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=True).stdout
    return [line for line in out.decode("utf-8").splitlines() if line]


# ---------------------------------------------------------------------------
# changes
# ---------------------------------------------------------------------------


def cmd_changes(base: str, head: str) -> int:
    """Classify the whole push, including removals and both sides of moves."""
    old = {}
    full = not base or set(base) == {"0"}
    if not full:
        try:
            data = subprocess.check_output(
                ["git", "diff", "--no-renames", "--name-only", "-z", base, head], cwd=ROOT
            )
            changed = set(data.decode().split("\0")) - {""}
            previous = yaml.safe_load(subprocess.check_output(["git", "show", f"{base}:catalog/services.yaml"], cwd=ROOT))
            old = {t["code"].lower(): t for s in previous["services"] for t in s["teams"]}
        except subprocess.CalledProcessError:
            full = True
    if full:
        changed = set(git_lines("-c", "core.quotepath=off", "ls-files"))

    cat = cat_mod.load()
    services, releases, contracts = [], [], set()
    shared = full or any(p.startswith(("platform/", "scripts/", "deploy/", ".github/workflows/"))
                         and not p.endswith(".md") for p in changed)
    integration = shared or "catalog/services.yaml" in changed
    for team in cat.folder_teams:
        prefix = f"services/{team.folder}/"
        files = {p.removeprefix(prefix) for p in changed if p.startswith(prefix)}
        code = {f for f in files if not f.startswith("docs/") and not f.endswith(".md")}
        runtime = {f for f in code if not f.startswith("tests/")}
        prev = old.get(team.folder, {})
        activated = prev.get("implementation") != "development"
        if team.implementation == "development":
            if shared or code or activated or prev.get("port") != team.port:
                services.append(team.folder)
            if runtime or activated:
                releases.append(team.folder)
    output("services", services)
    output("releases", releases)
    output("integration", integration)
    output("template", shared or any(p.startswith("services/_template/") and not p.endswith(".md") for p in changed))
    with_spec = {p.parent.name for p in cat_mod.CONTRACTS_DIR.glob("*/openapi.yaml") if p.parent.name != "_shared"}
    shared_changed = any(p.startswith(("contracts/_shared/", "contracts/.spectral")) for p in changed)
    for p in changed:
        parts = p.split("/")
        if len(parts) >= 3 and parts[0] == "contracts" and parts[1] in with_spec:
            contracts.add(parts[1])
    if shared_changed:
        # "_shared" lints contracts/_shared/example.openapi.yaml (see the contracts job in ci.yml).
        contracts |= with_spec | {"_shared"}

    markdown = [p for p in changed if p.endswith(".md") and (ROOT / p).is_file()]
    output("contracts", sorted(contracts))
    output("markdown", sorted(markdown))
    return 0


# ---------------------------------------------------------------------------
# pr-check
# ---------------------------------------------------------------------------

TYPES = ("feat", "fix", "docs", "contract", "test", "refactor", "perf", "build", "ci", "chore", "revert")
STAFF_SCOPES = {"platform", "catalog", "docs", "ci", "deploy", "repo", "template", "deps"}
TITLE = re.compile(r"^(?P<type>[a-z]+)(?:\((?P<scope>[a-z0-9_-]+)\))?!?: \S")
BRANCH = re.compile(r"^[a-z0-9_]+/(feat|fix|docs|contract|test|refactor|chore)/[a-z0-9._-]+$")
SECTION = re.compile(r"^##\s*(?P<num>[0-9۰-۹]+)", re.M)
REQUIRED_SECTIONS = {1: "what and why", 2: "related work", 4: "use of AI"}
PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
MAX_LINES = 400


def pr_sections(body: str) -> dict[int, str]:
    body = re.sub(r"<!--.*?-->", "", body.replace("\r\n", "\n"), flags=re.S)
    matches = list(SECTION.finditer(body))
    sections = {}
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        text = body[m.end() : end]
        text = text.split("\n", 1)[1] if "\n" in text else ""
        sections[int(m.group("num").translate(PERSIAN_DIGITS))] = text.strip()
    return sections


def cmd_pr_check() -> int:
    pr = event()["pull_request"]
    is_bot = pr["user"]["type"] == "Bot"
    errors, warnings = [], []
    cat = cat_mod.load()
    scopes = {t.folder for t in cat.contract_teams} | STAFF_SCOPES

    title = pr["title"].strip()
    m = TITLE.match(title)
    hint = "Use '<type>(<service folder>): <description>', e.g. 'feat(s4): …'. Edit the PR title; the check re-runs."
    if not m:
        errors.append(f"PR title '{title}' does not follow the format. {hint}")
    elif m.group("type") not in TYPES:
        errors.append(f"PR title type '{m.group('type')}' is not one of: {', '.join(TYPES)}. {hint}")
    elif m.group("scope") and m.group("scope") not in scopes:
        errors.append(f"PR title scope '{m.group('scope')}' is not a service folder (e.g. s4, s5a). {hint}")

    if not is_bot:
        sections = pr_sections(pr.get("body") or "")
        for num, name in REQUIRED_SECTIONS.items():
            if num not in sections:
                errors.append(f"PR description: section {num} ({name}) is missing. Restore the PR template headings.")
            elif not sections[num]:
                errors.append(f"PR description: section {num} ({name}) is empty. A one-line answer is enough.")
        branch = pr["head"]["ref"]
        if not BRANCH.match(branch):
            warnings.append(f"Branch name '{branch}' does not follow '<service folder>/<type>/<short-description>'.")
        size = int(pr.get("additions", 0)) + int(pr.get("deletions", 0))
        if size > MAX_LINES:
            warnings.append(
                f"This PR changes {size} lines. Smaller PRs (under ~{MAX_LINES} lines) are reviewed faster."
            )

    for w in warnings:
        print(f"::warning::{w}")
    for e in errors:
        print(f"::error::{e}")
    if errors or warnings:
        summary("### PR form\n" + "\n".join(f"- {x}" for x in errors + warnings))
    print(f"pr-check: {'FAILED' if errors else 'OK'} ({len(errors)} errors, {len(warnings)} warnings)")
    return 1 if errors else 0


# ---------------------------------------------------------------------------
# lint-md
# ---------------------------------------------------------------------------

LINT_LINE = re.compile(r"^(?P<file>[^:\s][^:]*):(?P<line>\d+)(?::(?P<col>\d+))?\s+(?:error\s+)?(?P<msg>MD\d+.*)$")


def cmd_lint_md() -> int:
    files = json.loads(os.environ.get("FILES") or "[]")
    if not files:
        print("lint-md: no Markdown changed")
        return 0
    proc = subprocess.run(
        ["npx", "--yes", MARKDOWNLINT, *files], cwd=ROOT, capture_output=True, text=True, encoding="utf-8"
    )
    count = 0
    for line in (proc.stdout + proc.stderr).splitlines():
        m = LINT_LINE.match(line.strip())
        if m:
            count += 1
            print(f"::warning file={m.group('file')},line={m.group('line')}::{m.group('msg')}")
    print(f"lint-md: {count} Markdown style warnings (not blocking)")
    return 0


# ---------------------------------------------------------------------------
# GitHub API
# ---------------------------------------------------------------------------


def api(method: str, path: str, body: object | None = None, token: str | None = None) -> object:
    req = urllib.request.Request(
        "https://api.github.com" + path,
        method=method,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={
            "Authorization": f"Bearer {token or os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = resp.read()
    return json.loads(data) if data else None


def api_pages(path: str, token: str | None = None) -> list:
    """GET every page of a list endpoint."""
    items: list = []
    sep = "&" if "?" in path else "?"
    page = 1
    while True:
        batch = api("GET", f"{path}{sep}per_page=100&page={page}", token=token)
        if not batch:
            return items
        items.extend(batch)
        page += 1


def quote(name: str) -> str:
    return urllib.parse.quote(name, safe="")


PROVIDER_FIELDS = ("Provider", "Contract", "Other service")
FIELD = re.compile(r"^###\s+(?P<label>.+?)\s*\n+(?P<value>.*?)(?=^###\s|\Z)", re.M | re.S)
CODE = re.compile(r"^\s*([SC]\d{1,2}[A-Z]?)\b")


def cmd_issue_labels() -> int:
    ev = event()
    issue, repo = ev["issue"], os.environ["GITHUB_REPOSITORY"]
    cat = cat_mod.load()
    fields = {m.group("label").strip(): m.group("value").strip() for m in FIELD.finditer(issue.get("body") or "")}
    value = next((fields[f] for f in PROVIDER_FIELDS if f in fields), "")
    m = CODE.match(value)
    provider = cat.team(m.group(1)) if m else None
    if provider is None:
        print("issue-labels: no provider field in this issue; nothing to do")
        return 0

    author = issue["user"]["login"].lower()
    author_team = next((t for t in cat.folder_teams if author in (u.lower() for u in t.members)), None)
    wanted = {f"provider:{provider.folder}"}
    if author_team and author_team is not provider:
        wanted.add(f"consumer:{author_team.folder}")

    current = {label["name"] for label in issue.get("labels", [])}
    path = f"/repos/{repo}/issues/{issue['number']}/labels"
    for name in sorted(current - wanted):
        if name.startswith(("provider:", "consumer:")):
            api("DELETE", f"{path}/{quote(name)}")
            print(f"  removed {name}")
    missing = sorted(wanted - current)
    if missing:
        api("POST", path, {"labels": missing})
        print(f"  added {', '.join(missing)}")
    return 0


def cmd_sync_labels() -> int:
    repo = os.environ["GITHUB_REPOSITORY"]
    wanted = yaml.safe_load((ROOT / ".github" / "labels.yml").read_text(encoding="utf-8"))
    existing: dict[str, dict] = {}
    page = 1
    while True:
        batch = api("GET", f"/repos/{repo}/labels?per_page=100&page={page}")
        if not batch:
            break
        existing.update({label["name"]: label for label in batch})
        page += 1
    for label in wanted:
        name, color, desc = label["name"], label["color"], label.get("description", "")
        have = existing.get(name)
        if have is None:
            api("POST", f"/repos/{repo}/labels", {"name": name, "color": color, "description": desc})
            print(f"  created {name}")
        elif have["color"].lower() != color.lower() or (have.get("description") or "") != desc:
            api("PATCH", f"/repos/{repo}/labels/{quote(name)}", {"color": color, "description": desc})
            print(f"  updated {name}")
    print(f"sync-labels: {len(wanted)} labels checked")
    return 0


# ---------------------------------------------------------------------------
# sync-teams
# ---------------------------------------------------------------------------

TEAMS_GUIDE = "docs/guides/repo-settings.md#6-teams-and-members"


def cmd_sync_teams(args: list[str]) -> int:
    """Create the catalog's GitHub teams, keep their members in line with it and set their access."""
    dry_run = "--dry-run" in args
    cat = cat_mod.load()
    if not cat.org:
        print("sync-teams: the catalog has no org (the repository belongs to a personal account); nothing to do")
        return 0
    repo = os.environ["GITHUB_REPOSITORY"]
    owner = repo.split("/")[0]
    if owner.lower() != cat.org.lower():
        print(f"::error::catalog org is {cat.org}, but this repository belongs to {owner}")
        return 1
    token = os.environ.get("ORG_ADMIN_TOKEN", "")
    if not token:
        print(f"::warning::ORG_ADMIN_TOKEN is not set, so teams were not synced. See {TEAMS_GUIDE}")
        return 0

    org, errors = cat.org, 0
    prefix = "would " if dry_run else ""
    rows = ["| Team | Access | Members | Pending | Changes |", "| --- | --- | --- | --- | --- |"]

    def call(method: str, path: str, body: object | None = None) -> bool:
        nonlocal errors
        if dry_run:
            return True
        try:
            api(method, path, body, token=token)
            return True
        except urllib.error.HTTPError as e:
            errors += 1
            detail = e.read().decode("utf-8", "replace")[:300]
            print(f"::error::{method} {path} failed with HTTP {e.code}: {detail}")
            return False

    existing = {t["slug"]: t for t in api_pages(f"/orgs/{org}/teams", token)}
    for team in cat_mod.github_teams(cat):
        changes: list[str] = []
        base = f"/orgs/{org}/teams/{team.slug}"
        have = existing.get(team.slug)
        if have is None:
            body = {"name": team.name, "description": team.description, "privacy": "closed"}
            if not call("POST", f"/orgs/{org}/teams", body):
                continue
            changes.append(f"{prefix}create team")
        elif (have.get("description") or "") != team.description or have.get("privacy") != "closed":
            call("PATCH", base, {"description": team.description, "privacy": "closed"})
            changes.append(f"{prefix}update description")

        current: set[str] = set()
        pending: set[str] = set()
        if not (dry_run and have is None):
            members = api_pages(f"{base}/members", token)
            current = {m["login"].lower() for m in members if not m.get("inherited")}
            invitations = api_pages(f"{base}/invitations", token)
            pending = {i["login"].lower() for i in invitations if i.get("login")}
        wanted = {u.lower(): u for u in team.members}

        for key in sorted(wanted.keys() - current - pending):
            if call("PUT", f"{base}/memberships/{wanted[key]}", {"role": "member"}):
                changes.append(f"{prefix}invite @{wanted[key]}")
        for login in sorted(current - wanted.keys()):
            if call("DELETE", f"{base}/memberships/{login}"):
                changes.append(f"{prefix}remove @{login}")
        for login in sorted(pending - wanted.keys()):
            print(
                f"::warning::@{login} has a pending invitation to {team.slug} but is not in the catalog; "
                "cancel it under the organization's People > Invitations"
            )
        call("PUT", f"{base}/repos/{repo}", {"permission": team.permission})

        print(f"  {team.slug}: {', '.join(changes) or 'up to date'}")
        rows.append(
            f"| `@{org}/{team.slug}` | {team.permission} | {len(current & wanted.keys())} "
            f"| {len(pending & wanted.keys())} | {'; '.join(changes) or 'none'} |"
        )

    summary("## Sync teams" + (" (dry run)" if dry_run else "") + "\n\n" + "\n".join(rows))
    print(f"sync-teams: {len(rows) - 2} teams checked, {errors} errors")
    return 1 if errors else 0


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    command, args = sys.argv[1], sys.argv[2:]
    if command == "changes":
        return cmd_changes(*(args + ["", ""])[:2])
    if command == "sync-teams":
        return cmd_sync_teams(args)
    handlers = {
        "pr-check": cmd_pr_check,
        "lint-md": cmd_lint_md,
        "issue-labels": cmd_issue_labels,
        "sync-labels": cmd_sync_labels,
    }
    if command not in handlers:
        print(__doc__)
        return 2
    return handlers[command]()


if __name__ == "__main__":
    sys.exit(main())
