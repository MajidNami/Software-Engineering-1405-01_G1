#!/usr/bin/env python3
"""Helpers that only GitHub Actions runs. Students use scripts/se.py instead.

python scripts/ci.py changes BASE HEAD   paths changed by a PR or push, as job outputs
python scripts/ci.py pr-check            PR title and description (reads the event file)
python scripts/ci.py lint-md             markdownlint on changed Markdown, as warnings
python scripts/ci.py issue-labels        provider:/consumer: labels from an issue form
python scripts/ci.py sync-labels         create or update labels from .github/labels.yml
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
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
    try:
        if not base or set(base) == {"0"}:
            raise subprocess.CalledProcessError(1, "no base")
        changed = git_lines("-c", "core.quotepath=off", "diff", "--name-only", base, head)
    except subprocess.CalledProcessError:
        changed = git_lines("-c", "core.quotepath=off", "ls-files")

    cat = cat_mod.load()
    services, contracts = [], set()
    service_folders = sorted({p.split("/")[1] for p in changed if p.startswith("services/") and p.count("/") >= 2})
    for folder in service_folders:
        if not (cat_mod.SERVICES_DIR / folder / "requirements.txt").is_file():
            continue
        team = cat.team(folder)
        if folder == "_template" or (team and team.stack == "django"):
            services.append({"folder": folder, "port": team.port if team else 0})

    with_spec = {p.parent.name for p in cat_mod.CONTRACTS_DIR.glob("*/openapi.yaml") if p.parent.name != "_shared"}
    shared_changed = any(p.startswith(("contracts/_shared/", "contracts/.spectral")) for p in changed)
    for p in changed:
        parts = p.split("/")
        if len(parts) >= 3 and parts[0] == "contracts" and parts[1] in with_spec:
            contracts.add(parts[1])
    if shared_changed:
        contracts |= with_spec

    markdown = [p for p in changed if p.endswith(".md") and (ROOT / p).is_file()]
    output("services", services)
    output("contracts", sorted(contracts))
    output("markdown", markdown)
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
# GitHub API (labels)
# ---------------------------------------------------------------------------


def api(method: str, path: str, body: object | None = None) -> object:
    req = urllib.request.Request(
        "https://api.github.com" + path,
        method=method,
        data=json.dumps(body).encode("utf-8") if body is not None else None,
        headers={
            "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req) as resp:
        data = resp.read()
    return json.loads(data) if data else None


def quote(name: str) -> str:
    return urllib.parse.quote(name, safe="")


PROVIDER_FIELDS = ("سرویس فراهم‌کننده", "قرارداد", "سرویس طرف دیگر")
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


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    command, args = sys.argv[1], sys.argv[2:]
    if command == "changes":
        return cmd_changes(*(args + ["", ""])[:2])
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
