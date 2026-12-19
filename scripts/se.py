#!/usr/bin/env python3
"""Course repository tool: one command line for Linux, macOS and Windows.

    python scripts/se.py check              check the repository before you open a PR
    python scripts/se.py fix [s4 ...]       format Python code of service folders
    python scripts/se.py up [s4 ...]        run the system (or some services) with Docker
    python scripts/se.py down               stop everything started by up
    python scripts/se.py mock s5            run a mock of a published contract
    python scripts/se.py generate           (staff) rebuild files generated from the catalog
    python scripts/se.py new-service s4     (staff) add code skeleton to a service folder

Install the tool's packages once: pip install -r scripts/requirements.txt
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import catalog as cat_mod
except ModuleNotFoundError as exc:  # yaml missing
    sys.exit(f"Missing package: {exc.name}. Run: pip install -r scripts/requirements.txt")

ROOT = cat_mod.ROOT
IN_CI = os.environ.get("GITHUB_ACTIONS") == "true"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------


class Report:
    def __init__(self) -> None:
        self.errors: list[tuple[str | None, str]] = []
        self.warnings: list[tuple[str | None, str]] = []

    def error(self, msg: str, path: Path | str | None = None) -> None:
        self.errors.append((rel(path) if path else None, msg))

    def warning(self, msg: str, path: Path | str | None = None) -> None:
        self.warnings.append((rel(path) if path else None, msg))

    def emit(self, title: str) -> int:
        for level, items in (("warning", self.warnings), ("error", self.errors)):
            for path, msg in items:
                if IN_CI:
                    loc = f" file={path}" if path else ""
                    print(f"::{level}{loc}::{msg}")
                else:
                    where = f"{path}: " if path else ""
                    print(f"  {level.upper():7} {where}{msg}")
        status = "FAILED" if self.errors else "OK"
        print(f"{title}: {status} ({len(self.errors)} errors, {len(self.warnings)} warnings)")
        return 1 if self.errors else 0


def rel(path: Path | str) -> str:
    p = Path(path)
    try:
        return p.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def run(cmd: list[str], **kwargs) -> int:
    print("$ " + " ".join(cmd))
    try:
        return subprocess.call(cmd, **kwargs)
    except FileNotFoundError:
        print(f"Command not found: {cmd[0]}")
        return 127


# ---------------------------------------------------------------------------
# Repository files
# ---------------------------------------------------------------------------


def repo_files() -> list[Path]:
    """Tracked files plus new files that are not ignored (what a commit would include)."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            capture_output=True,
            check=True,
        ).stdout.decode("utf-8")
        files = [ROOT / p for p in out.split("\0") if p]
    except (OSError, subprocess.CalledProcessError):
        files = [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [p for p in files if p.is_file()]


FORBIDDEN_DIRS = {".idea", "__pycache__", "node_modules", ".venv", "venv", ".pytest_cache"}
FORBIDDEN_SUFFIXES = {".sqlite3", ".pyc", ".pem"}
FORBIDDEN_NAMES = re.compile(r"^(id_rsa|id_ed25519|id_ecdsa)(\.pub)?$")
OFFICE_SUFFIXES = {".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx"}
MAX_BYTES = 2 * 1024 * 1024


def check_hygiene(files: list[Path], report: Report) -> None:
    for path in files:
        parts = path.relative_to(ROOT).parts
        name = path.name
        if FORBIDDEN_DIRS.intersection(parts[:-1]):
            report.error("this folder must not be committed (add it to .gitignore)", path)
        elif name == ".env" or (name.startswith(".env.") and name != ".env.example"):
            report.error("secrets file: keep it local; commit only .env.example with placeholder values", path)
        elif path.suffix in FORBIDDEN_SUFFIXES or FORBIDDEN_NAMES.match(name):
            report.error("generated, local or key file must not be committed", path)
        elif path.suffix.lower() in OFFICE_SUFFIXES and "docs" in parts:
            report.error("documents in the repository are Markdown; keep PDF and Office files in Courses", path)
        if path.stat().st_size > MAX_BYTES:
            report.error(f"file is larger than 2 MB ({path.stat().st_size // 1024} KB)", path)


# ---------------------------------------------------------------------------
# Catalog, folders and generated files
# ---------------------------------------------------------------------------


def check_catalog(report: Report) -> cat_mod.Catalog | None:
    try:
        raw = cat_mod.load_raw()
    except Exception as exc:  # noqa: BLE001 - show any YAML error to the user
        report.error(f"cannot read catalog: {exc}", cat_mod.CATALOG_FILE)
        return None
    problems = cat_mod.validate(raw)
    for p in problems:
        report.error(p, cat_mod.CATALOG_FILE)
    return None if problems else cat_mod.load()


def check_folders(cat: cat_mod.Catalog, report: Report) -> None:
    team_folders = {t.folder for t in cat.folder_teams}
    contract_folders = {t.folder for t in cat.contract_teams}
    for entry in sorted(cat_mod.SERVICES_DIR.iterdir()):
        if entry.is_dir() and entry.name not in team_folders | {"_template"}:
            report.error(f"folder '{entry.name}' is not a team in catalog/services.yaml", entry)
    for folder in sorted(team_folders):
        if not (cat_mod.SERVICES_DIR / folder).is_dir():
            report.error("team folder is missing; run: python scripts/se.py generate", f"services/{folder}")
    if cat_mod.CONTRACTS_DIR.is_dir():
        for entry in sorted(cat_mod.CONTRACTS_DIR.iterdir()):
            if entry.is_dir() and entry.name not in contract_folders | {"_shared"}:
                report.error(f"folder '{entry.name}' is not a service in catalog/services.yaml", entry)


def check_generated(cat: cat_mod.Catalog, report: Report) -> None:
    try:
        expected = cat_mod.outputs(cat)
    except ValueError as exc:
        report.error(str(exc))
        return
    for out in expected:
        if not out.path.exists():
            report.error("missing; run: python scripts/se.py generate", out.path)
        elif out.mode == "full" and out.path.read_text(encoding="utf-8") != out.content:
            report.error(
                "out of date with catalog/services.yaml; run: python scripts/se.py generate "
                "(do not edit generated parts by hand)",
                out.path,
            )


# ---------------------------------------------------------------------------
# Markdown: srs.md structure and internal links
# ---------------------------------------------------------------------------

FENCE = re.compile(r"^(```|~~~).*?^\1[ \t]*$", re.M | re.S)
INLINE_CODE = re.compile(r"`[^`\n]*`")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$", re.M)
NUMBER_PREFIX = re.compile(r"^[0-9۰-۹]+[.)]\s*")
NEED_ID = re.compile(r"^N-\d{2,}$")
CODE_TOKEN = re.compile(r"\b[SC]\d{1,2}[A-Z]?\b")


def strip_code(text: str) -> str:
    return INLINE_CODE.sub("", FENCE.sub("", HTML_COMMENT.sub("", text)))


def normalize_heading(text: str) -> str:
    text = re.sub(r"[*_`]", "", text).strip()
    return NUMBER_PREFIX.sub("", text).strip()


def headings(text: str, level: int) -> list[str]:
    body = FENCE.sub("", HTML_COMMENT.sub("", text))
    return [normalize_heading(m.group(2)) for m in HEADING.finditer(body) if len(m.group(1)) == level]


def front_matter(text: str) -> dict | None:
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    try:
        data = cat_mod.yaml.safe_load(text[3:end])
    except cat_mod.yaml.YAMLError:
        return None
    return data if isinstance(data, dict) else None


def section(text: str, title_part: str) -> str:
    """Text of the first level-2 section whose heading contains title_part."""
    body = HTML_COMMENT.sub("", text)
    matches = list(re.finditer(r"^##\s+(.+)$", body, re.M))
    for i, m in enumerate(matches):
        if title_part in m.group(1):
            end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
            return body[m.end() : end]
    return ""


def table_rows(text: str) -> list[list[str]]:
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("|") and line.endswith("|"):
            cells = [c.strip().strip("*").strip() for c in line[1:-1].split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                rows.append(cells)
    return rows


NEEDS_SECTION = "Cross-service needs"


def check_srs(cat: cat_mod.Catalog, report: Report) -> None:
    template = cat_mod.srs_template()
    required = headings(template, 2)
    template_needs = table_rows(section(template, NEEDS_SECTION))
    needs_header = template_needs[0] if template_needs else []
    known_codes = {s.code for s in cat.services} | {t.code for t in cat.teams}
    known_names = {name: s.code for s in cat.services for name in (s.name_fa, s.name_en)}

    for team in cat.folder_teams:
        path = cat_mod.SERVICES_DIR / team.folder / "docs" / "srs.md"
        if not path.exists():
            continue  # reported by check_generated
        text = path.read_text(encoding="utf-8")
        meta = front_matter(text)
        if meta is None:
            report.error("srs.md must start with the front matter block (--- team, doc, version ---)", path)
        else:
            if str(meta.get("team", "")).upper() != team.code:
                report.error(f"front matter 'team' must be {team.code}", path)
            if meta.get("doc") != "srs":
                report.error("front matter 'doc' must be srs", path)
            if not meta.get("version"):
                report.error("front matter 'version' is empty", path)
        present = set(headings(text, 2))
        for h in required:
            if h not in present:
                report.error(f"missing section '## {h}' (see docs/templates/srs.md)", path)

        rows = table_rows(section(text, NEEDS_SECTION))
        if not rows:
            continue
        if needs_header and rows[0] != needs_header:
            report.error(
                "the cross-service needs table must keep the template columns: " + " | ".join(needs_header),
                path,
            )
            continue
        seen: set[str] = set()
        for row in rows[1:]:
            need_id, provider = row[0], row[1] if len(row) > 1 else ""
            if not NEED_ID.match(need_id):
                report.error(f"need ID '{need_id}' must look like N-01", path)
            elif need_id in seen:
                report.error(f"need ID {need_id} is used twice", path)
            seen.add(need_id)
            codes = set(CODE_TOKEN.findall(provider)) | {c for n, c in known_names.items() if n in provider}
            if not codes:
                report.error(f"{need_id}: provider '{provider}' is not a service code from the catalog", path)
            for c in codes - known_codes:
                report.error(f"{need_id}: provider {c} is not in catalog/services.yaml", path)


def check_links(files: list[Path], report: Report) -> None:
    for path in files:
        if path.suffix.lower() != ".md":
            continue
        text = strip_code(path.read_text(encoding="utf-8", errors="replace"))
        for m in LINK.finditer(text):
            target = m.group(1)
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                continue
            target = target.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue
            base = ROOT if target.startswith("/") else path.parent
            if not (base / target.lstrip("/")).exists():
                report.error(f"broken link: {m.group(1)}", path)


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------


def cmd_check(_: argparse.Namespace) -> int:
    report = Report()
    cat = check_catalog(report)
    if cat:
        check_folders(cat, report)
        check_generated(cat, report)
        check_srs(cat, report)
    files = repo_files()
    check_hygiene(files, report)
    check_links(files, report)
    return report.emit("se.py check")


def cmd_generate(_: argparse.Namespace) -> int:
    report = Report()
    cat = check_catalog(report)
    if not cat:
        return report.emit("se.py generate")
    changed = 0
    for out in cat_mod.outputs(cat):
        if out.mode == "create" and out.path.exists():
            continue
        if out.path.exists() and out.path.read_text(encoding="utf-8") == out.content:
            continue
        out.path.parent.mkdir(parents=True, exist_ok=True)
        out.path.write_text(out.content, encoding="utf-8", newline="\n")
        print(f"  wrote {rel(out.path)}")
        changed += 1
    print(f"se.py generate: {changed} files written")
    return 0


TEXT_SUFFIXES = {".py", ".txt", ".toml", ".yaml", ".yml", ".md", ".cfg", ".ini", ".example", ""}


def cmd_new_service(args: argparse.Namespace) -> int:
    cat = cat_mod.load()
    team = cat.team(args.folder)
    if team is None or team not in cat.folder_teams:
        print(f"'{args.folder}' is not a team folder in catalog/services.yaml. Add it there first.")
        return 1
    target = cat_mod.SERVICES_DIR / team.folder
    created = 0
    template_files = [p for p in repo_files() if cat_mod.TEMPLATE_DIR in p.parents]
    for src in sorted(template_files):
        relative = src.relative_to(cat_mod.TEMPLATE_DIR)
        if relative.parts[0] == "README.md":
            continue
        dst = target / relative
        if dst.exists():
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.suffix in TEXT_SUFFIXES or src.name in {"Dockerfile", ".env.example"}:
            dst.write_text(cat_mod.fill(src.read_text(encoding="utf-8"), team), encoding="utf-8", newline="\n")
        else:
            shutil.copy2(src, dst)
        print(f"  created {rel(dst)}")
        created += 1
    print(f"se.py new-service {team.folder}: {created} files created")
    return cmd_generate(args)


def folders_or_all(cat: cat_mod.Catalog, names: list[str]) -> list[cat_mod.Team] | None:
    if not names:
        return [t for t in cat.folder_teams if (cat_mod.SERVICES_DIR / t.folder / "compose.yaml").is_file()]
    teams = []
    for name in names:
        team = cat.team(name)
        if team is None or team not in cat.folder_teams:
            print(f"Unknown service folder: {name}")
            return None
        teams.append(team)
    return teams


def compose_cmd() -> list[str]:
    return ["docker", "compose", "-f", str(ROOT / "deploy" / "compose.yaml")]


def cmd_up(args: argparse.Namespace) -> int:
    cat = cat_mod.load()
    teams = folders_or_all(cat, args.services)
    if teams is None:
        return 1
    if not teams:
        print("Nothing to run yet: no service folder has a compose.yaml.")
        return 1
    missing = [t.folder for t in teams if not (cat_mod.SERVICES_DIR / t.folder / "compose.yaml").is_file()]
    if missing:
        print(f"Nothing to run yet: {', '.join(missing)} has no compose.yaml.")
        return 1
    targets = [f"{t.folder}-web" for t in teams] if args.services else []
    return run(compose_cmd() + ["up", "-d", "--build", *targets])


def cmd_down(_: argparse.Namespace) -> int:
    return run(compose_cmd() + ["down"])


def cmd_mock(args: argparse.Namespace) -> int:
    cat = cat_mod.load()
    team = cat.team(args.service)
    if team is None:
        print(f"Unknown service: {args.service}")
        return 1
    if args.spec:
        spec = Path(args.spec).resolve()
        if not spec.is_file():
            print(f"{args.spec} does not exist.")
            return 1
        if not spec.is_relative_to(ROOT.resolve()):
            print("The --spec file must be inside the repository.")
            return 1
        print(f"Temporary mock of {team.code} from {rel(spec)}")
    else:
        spec = cat_mod.CONTRACTS_DIR / team.folder / "openapi.yaml"
        if not spec.is_file():
            print(f"{rel(spec)} does not exist yet: {team.code} has not published a contract.")
            print(f"To work with a temporary mock: python scripts/se.py mock {team.folder} --spec <file>")
            return 1
    # The whole repository is mounted so that references to contracts/_shared/ resolve.
    inside = spec.resolve().relative_to(ROOT.resolve()).as_posix()
    print(f"Mock of {team.code} at http://localhost:{team.port} (Ctrl+C to stop)")
    return run(
        [
            "docker",
            "run",
            "--rm",
            "-p",
            f"{team.port}:4010",
            "-v",
            f"{ROOT.resolve()}:/repo:ro",
            "stoplight/prism:5",
            "mock",
            "-h",
            "0.0.0.0",
            f"/repo/{inside}",
        ]
    )


def cmd_fix(args: argparse.Namespace) -> int:
    cat = cat_mod.load()
    if args.services:
        teams = folders_or_all(cat, args.services)
        if teams is None:
            return 1
        paths = [cat_mod.SERVICES_DIR / t.folder for t in teams]
    else:
        paths = [p.parent for p in cat_mod.SERVICES_DIR.glob("*/pyproject.toml")]
    if not paths:
        print("No Python service code to format yet.")
        return 0
    targets = [str(p) for p in paths]
    code = run([sys.executable, "-m", "ruff", "format", *targets])
    return code or run([sys.executable, "-m", "ruff", "check", "--fix", *targets])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="se.py", description="Course repository tool.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("check", help="check catalog, generated files, srs.md, links and forbidden files")
    p = sub.add_parser("fix", help="format Python code (ruff) of all or some service folders")
    p.add_argument("services", nargs="*", help="service folders, e.g. s4 s5a")
    p = sub.add_parser("up", help="build and run all or some services with Docker")
    p.add_argument("services", nargs="*", help="service folders, e.g. s4")
    sub.add_parser("down", help="stop everything started by up")
    p = sub.add_parser("mock", help="run a mock server of a contract on the service's port")
    p.add_argument("service", help="service folder, e.g. s5a or c1")
    p.add_argument(
        "--spec",
        help="temporary mock from this OpenAPI file instead of the published contract, e.g. services/s2/mocks/s5a.yaml",
    )
    sub.add_parser("generate", help="(staff) rebuild files generated from catalog/services.yaml")
    p = sub.add_parser("new-service", help="(staff) add the code skeleton from services/_template")
    p.add_argument("folder", help="team folder from the catalog, e.g. s4")

    args = parser.parse_args(argv)
    handlers = {
        "check": cmd_check,
        "fix": cmd_fix,
        "up": cmd_up,
        "down": cmd_down,
        "mock": cmd_mock,
        "generate": cmd_generate,
        "new-service": cmd_new_service,
    }
    return handlers[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
