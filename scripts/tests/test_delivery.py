"""Public commands in disposable repositories. Docker config needs the CLI only."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name).resolve()
        for path in ("catalog", "scripts", "services/_template"):
            shutil.copytree(ROOT / path, self.repo / path, ignore=shutil.ignore_patterns("__pycache__"))
        self.catalog = self.repo / "catalog/services.yaml"
        self.roster = yaml.safe_load(self.catalog.read_text(encoding="utf-8"))
        self.team = self.roster["services"][0]["teams"][0]
        self.team["members"] = ["Alice"]
        self.roster["registration"] = "warn"
        self.write_catalog()
        self.run_cmd("git", "init", "-q")

    def write_catalog(self):
        self.catalog.write_text(yaml.safe_dump(self.roster))

    def run_cmd(self, *args, ok=True, env=None):
        variables = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})}
        variables.pop("GITHUB_OUTPUT", None)
        proc = subprocess.run(args, cwd=self.repo, env=variables, capture_output=True, text=True)
        self.assertEqual(proc.returncode == 0, ok, f"{args}\n{proc.stdout}\n{proc.stderr}")
        return proc.stdout

    def cli(self, *args, **kwargs):
        return self.run_cmd(sys.executable, "scripts/se.py", *args, **kwargs)

    def commit(self):
        self.run_cmd("git", "add", ".")
        self.run_cmd("git", "-c", "user.name=CI", "-c", "user.email=test@example.org",
                     "commit", "-qm", "fixture")
        return self.run_cmd("git", "rev-parse", "HEAD").strip()

    def changes(self, base):
        self.commit()
        lines = self.run_cmd(sys.executable, "scripts/ci.py", "changes", base, "HEAD").splitlines()
        return {name: json.loads(value) for name, value in (line.split("=", 1) for line in lines)}

    def test_service_and_release_filters(self):
        base = self.commit()
        target = self.repo / "services/s1/docs/srs.md"
        target.parent.mkdir(parents=True)
        target.write_text("example")
        self.assertEqual(self.changes(base)["services"], [])
        self.cli("new-service", "s1")
        changes = self.changes("HEAD~1")
        self.assertEqual(changes["services"], ["s1"])
        self.assertEqual(changes["releases"], ["s1"])
        for file, builds, releases in [
            ("README.md", [], []), ("docs/example.md", [], []),
            ("tests/test.js", ["s1"], []), ("src/main.js", ["s1"], ["s1"]),
        ]:
            target = self.repo / "services/s1" / file
            target.parent.mkdir(exist_ok=True)
            target.write_text("example")
            changes = self.changes("HEAD~1")
            self.assertEqual((changes["services"], changes["releases"]), (builds, releases))
        (self.repo / "services/s1/src/main.js").unlink()
        self.assertEqual(self.changes("HEAD~1")["releases"], ["s1"])

    def test_ownership(self):
        path = self.repo / "services/s1/file"
        path.parent.mkdir()
        base = self.commit()
        path.write_text("example")
        head = self.commit()

        def authorize(login, ok):
            event = {"pull_request": {"user": {"login": login}, "base": {"sha": base}}}
            eventfile = self.repo / ".git/event.json"
            eventfile.write_text(json.dumps(event))
            return self.run_cmd(sys.executable, "scripts/ownership.py", ok=ok,
                                env={"HEAD_SHA": head, "GITHUB_EVENT_PATH": str(eventfile)})

        authorize("ALICE", True)
        self.assertIn("::warning::", authorize("outsider", True))
        self.roster["registration"] = "strict"
        self.write_catalog()
        authorize("outsider", False)
        base = self.commit()
        path.rename(self.repo / "scripts/new.py")
        head = self.commit()
        authorize("Alice", False)
        authorize(self.roster["staff"][0], True)
        base = head
        (self.repo / "services/s2").mkdir()
        (self.repo / "services/s2/foo").touch()
        head = self.commit()
        authorize("Alice", False)
        base = head
        (self.repo / "services/s2/foo").rename(self.repo / "services/s1/file")
        head = self.commit()
        authorize("Alice", False)

    def test_new_service_keeps_existing_files(self):
        documents = {name: self.repo / "services/s1" / name for name in ("README.md", "docs/design/data-model.md")}
        for path in documents.values():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("Phase 4 work")
        self.cli("new-service", "s1")
        self.assertTrue((self.repo / "services/s1/src/manage.py").is_file())
        for path in documents.values():
            self.assertEqual(path.read_text(), "Phase 4 work")

    def test_composition(self):
        self.cli("new-service", "s1")
        self.cli("new-service", "s2")
        self.cli("validate", "s1", "s2")
        self.run_cmd("docker", "compose", "-f", "services/s1/compose.yaml", "--profile", "test", "config", "-q")
        self.cli("validate", "unknown", ok=False)
        self.assertFalse((self.repo / "deploy/compose.yaml").exists())

    def test_reject_unsafe_settings_before_execution(self):
        self.cli("new-service", "s1")
        path = self.repo / "services/s1/compose.yaml"
        model = yaml.safe_load(path.read_text())
        for key, value in [
            ("environment", {"API_TOKEN": "example"}), ("privileged", True), ("network_mode", "host"), ("volumes", ["/tmp:/host"]),
            ("build", "../s2"), ("build", {"context": ".", "dockerfile": "../Dockerfile"}),
            ("cap_add", ["SYS_ADMIN"]), ("ports", ["9000:8000"]), ("env_file", "../.env"),
            ("extra_hosts", ["example.org:127.0.0.1"]),
            ("extends", {"file": "../compose.yaml", "service": "app"}),
        ]:
            with self.subTest(key=key):
                raw = model["services"]["s1-web"]
                model["services"]["s1-web"] = {**raw, key: value}
                path.write_text(yaml.safe_dump(model))
                self.assertIn("Compose failed", self.cli("validate", "s1", ok=False))
                model["services"]["s1-web"] = raw

    def test_integration_without_code_succeeds(self):
        self.assertIn("No participating services yet", self.cli("integration"))

    def test_reject_wrong_team_publication(self):
        (self.repo / "images.json").write_text(json.dumps({"s2-web": "sha256:" + "a" * 64}))
        self.run_cmd(sys.executable, "scripts/release.py", "s1", ".", ok=False,
                     env={"GITHUB_SHA": "a" * 40, "GITHUB_REPOSITORY_OWNER": "example"})


if __name__ == "__main__":
    unittest.main()
