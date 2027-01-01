"""Run from the trusted base checkout. Inspect Git objects without executing PR content."""

import json
import os
import subprocess
import sys
from pathlib import Path

import catalog


def check(author: str, base: str, head: str) -> int:
    raw = catalog.load_raw()
    if author.lower() in {u.lower() for u in raw["staff"]}:
        print("Staff contribution")
        return 0
    roster = {
        team["code"].lower(): {u.lower() for u in team["members"]}
        for service in raw["services"] if service["kind"] == "team"
        for team in service["teams"]
    }
    # A move is a deletion plus an addition. NUL separators keep unusual filenames intact.
    base = subprocess.check_output(["git", "merge-base", base, head], text=True).strip()
    diff = subprocess.check_output(["git", "diff", "--no-renames", "--name-only", "-z", base, head])
    folders = set()
    for path in diff.decode().split("\0"):
        if not path:
            continue
        parts = path.split("/", 2)
        if len(parts) != 3 or parts[0] not in {"services", "contracts"} or parts[1] not in roster:
            print("::error::Only course staff may change shared paths.")
            return 1
        folders.add(parts[1])
    if len(folders) != 1:
        print("::error::A student PR must affect exactly one team.")
        return 1
    folder = folders.pop()
    if author.lower() in roster[folder]:
        print(f"Authorized for {folder}")
        return 0
    registered = any(author.lower() in members for members in roster.values())
    if not registered and raw.get("registration") == "warn":
        print(f"::warning::Unregistered contributor. Coach must verify membership of {folder}.")
        return 0
    print(f"::error::PR author is not registered for {folder}.")
    return 1


if __name__ == "__main__":
    pr = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())["pull_request"]
    sys.exit(check(pr["user"]["login"], pr["base"]["sha"], os.environ["HEAD_SHA"]))
