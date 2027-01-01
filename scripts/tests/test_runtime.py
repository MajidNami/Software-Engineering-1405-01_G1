"""Exercise the CLI with Docker and HTTP doubles. The hosted template job runs real containers."""

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import catalog
import compose
import se


class Runtime(unittest.TestCase):
    def setUp(self):
        self.enterContext(redirect_stdout(io.StringIO()))
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.enterContext(patch.object(catalog, "SERVICES_DIR", self.root))
        team = catalog.load().team("s1")
        service = self.root / "s1"
        service.mkdir()
        for filename in ("README.md", "Dockerfile", ".dockerignore", ".env.example"):
            (service / filename).touch()
        model = yaml.safe_load(catalog.fill((catalog.TEMPLATE_DIR / "compose.yaml").read_text(encoding="utf-8"), team))
        model["services"]["s1-worker"] = {"build": ".", "networks": ["s1-private"]}
        (service / "compose.yaml").write_text(yaml.safe_dump(model))
        self.export = self.root / "verified"
        self.connection = self.enterContext(patch.object(compose.http.client, "HTTPConnection"))
        self.http = self.connection.return_value
        self.http.getresponse.return_value.status = 200
        self.real_run = subprocess.run
        self.calls = []
        self.enterContext(patch.object(subprocess, "run", side_effect=self.docker))
        self.failed_test = False

    def docker(self, args, **kwargs):
        args = [str(a) for a in args]
        self.calls.append(args)
        if "config" in args:
            return self.real_run(args, **kwargs)
        stdout = ""
        if "run" in args and self.failed_test:
            raise subprocess.CalledProcessError(1, args)
        if "ps" in args:
            stdout = args[-1]
        if "inspect" in args:
            stdout = "sha256:" + ("a" if args[-1] == "s1-web" else "b") * 64
        if "port" in args:
            stdout = "127.0.0.1:49153"
        if "push" in args:
            stdout = "digest: sha256:" + "c" * 64
        return subprocess.CompletedProcess(args, 0, stdout)

    def verify(self):
        return se.main(["test", "s1", "--export", str(self.export)])

    def test_release_traces_only_custom_runtime_images(self):
        self.assertEqual(self.verify(), 0)
        self.assertEqual(self.connection.call_args.args, ("127.0.0.1", 49153))
        self.http.request.assert_called_once_with("GET", "/health/")
        self.assertIn("down", self.calls[-1])
        self.assertIn("--rmi", self.calls[-1])
        self.assertEqual(json.loads((self.export / "images.json").read_text()), {
            "s1-web": "sha256:" + "a" * 64,
            "s1-worker": "sha256:" + "b" * 64,
        })
        import release
        summary = self.root / "summary"
        with patch.dict(os.environ, GITHUB_STEP_SUMMARY=str(summary), GITHUB_REPOSITORY_OWNER="Course",
                        GITHUB_SHA="d" * 40):
            release.publish("s1", self.export)
        self.assertEqual(sum("build" in cmd for cmd in self.calls), 1)
        self.assertEqual(sum("push" in cmd for cmd in self.calls), 2)
        self.assertIn("ghcr.io/course/se1-s1-worker@sha256:" + "c" * 64, summary.read_text(encoding="utf-8"))

    def test_down_works_with_an_invalid_project(self):
        (self.root / "s1/compose.yaml").write_text("servicez: {}")
        self.assertEqual(se.main(["down"]), 0)
        self.assertEqual(self.calls, [["docker", "compose", "-p", "se1", "down", "--remove-orphans"]])

    def test_failed_test_stops_before_health_and_cleans_up(self):
        self.failed_test = True
        self.assertEqual(self.verify(), 1)
        self.http.request.assert_not_called()
        self.assertFalse(self.export.exists())
        self.assertIn("down", self.calls[-1])

    def test_failed_probe_blocks_export_and_cleans_up(self):
        self.http.getresponse.return_value.status = 503
        with patch.object(compose, "time") as clock:
            clock.monotonic.side_effect = [0, 46]
            self.assertEqual(self.verify(), 1)
        self.assertFalse(self.export.exists())
        self.assertIn("down", self.calls[-1])
