"""Archive the exact runtime images used by the passing Compose project, then publish in a fresh job."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path


def read(*args):
    return subprocess.check_output(args, text=True).strip()


def save(cmd, team, directory):
    model = json.loads(read(*cmd, "config", "--format", "json"))
    directory.mkdir(parents=True, exist_ok=True)
    images = {}
    for name, service in model["services"].items():
        if "build" not in service or name == team.folder + "-test":
            continue
        container = read(*cmd, "ps", "-a", "-q", name)
        images[name] = read("docker", "inspect", "--format={{.Image}}", container)
    if team.folder + "-web" not in images:
        raise ValueError("Missing verified web image")
    subprocess.run(["docker", "save", "-o", directory / "images.tar", *sorted(set(images.values()))], check=True)
    (directory / "images.json").write_text(json.dumps(images), encoding="utf-8")


def publish(team, directory):
    owner = os.environ["GITHUB_REPOSITORY_OWNER"].lower()
    sha = os.environ["GITHUB_SHA"]
    images = json.loads((directory / "images.json").read_text(encoding="utf-8"))
    if not re.fullmatch(r"s[0-9]+[a-z]?", team) or team + "-web" not in images:
        raise ValueError("Invalid team or missing web image")
    for name, image in images.items():
        if (not re.fullmatch(team + "-[a-z0-9][a-z0-9-]*", name) or name == team + "-test"
                or not re.fullmatch("sha256:[0-9a-f]{64}", image)):
            raise ValueError("Invalid image manifest")
    subprocess.run(["docker", "load", "-i", directory / "images.tar"], check=True)
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        for name, image in images.items():
            repo = f"ghcr.io/{owner}/se1-{name}"
            tag = f"{repo}:sha-{sha}"
            subprocess.run(["docker", "tag", image, tag], check=True)
            result = read("docker", "push", tag)
            print(result)
            digest = re.search(r"digest: (sha256:[0-9a-f]{64})", result)
            if not digest:
                raise ValueError("Registry returned no digest")
            print(f"- `{tag}` → `{repo}@{digest[1]}`", file=summary)


if __name__ == "__main__":
    publish(sys.argv[1], Path(sys.argv[2]))
