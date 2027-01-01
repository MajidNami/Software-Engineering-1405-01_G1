"""Course Compose policy and CLI. Validate before Docker resolves includes or reads env files."""

import http.client
import json
import re
import subprocess
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

import yaml

import catalog

SERVICE_FIELDS = set("""
build image command entrypoint environment env_file depends_on healthcheck networks ports
profiles volumes extra_hosts working_dir user restart init stop_grace_period expose read_only
""".split())
HOST_GATEWAY = "host.docker.internal:host-gateway"  # lets a container reach mocks on the host


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(mapping, allowed, where):
    require(isinstance(mapping, dict), f"{where} must be a mapping")
    for key in mapping:
        require(key in allowed, f"{where}: unsupported option {key}")


def validate_build(build, root, name):
    if isinstance(build, str):
        build = {"context": build}
    fields(build, {"context", "dockerfile", "target", "args"}, name)
    context = build.get("context", ".")
    dockerfile = build.get("dockerfile", "Dockerfile")
    for path in (context, dockerfile):
        require(isinstance(path, str) and re.fullmatch(r"[a-zA-Z0-9_./-]+", path)
                and ".." not in Path(path).parts and not Path(path).is_absolute(),
                f"{name}: build paths must stay inside the team folder")
    directory = root / context
    source = directory / dockerfile
    require(directory.resolve() == directory and source.resolve() == source and source.is_file(),
            f"{name}: missing or linked build path")


def validate_environment(config, name):
    environment = config.get("environment", {})
    if isinstance(environment, list):
        require(all(isinstance(item, str) for item in environment), f"{name}: invalid environment")
        environment = {item.partition("=")[0]: item.partition("=")[2] for item in environment}
    require(isinstance(environment, dict), f"{name}: invalid environment")
    for key, value in environment.items():
        if re.search(r"(PASSWORD|PASSWD|TOKEN|SECRET|SECRET_KEY|API_KEY|PRIVATE_KEY)$", str(key), re.I):
            require(value is None or str(value).startswith("${"), f"{name}: supply {key} through the environment")
    if "env_file" in config:
        require(config["env_file"] in (".env", [".env"], [{"path": ".env", "required": False}]),
                f"{name}: only the local .env is allowed")


def validate(team):
    """Allow only local builds, registry dependencies, named storage and team-private networks."""
    prefix = team.folder + "-"
    root = catalog.SERVICES_DIR / team.folder
    require(root.resolve() == root, f"{team.folder}: invalid service directory")
    for file in ("Dockerfile", "compose.yaml", ".dockerignore", ".env.example", "README.md"):
        path = root / file
        require(path.is_file() and not path.is_symlink(), f"{team.folder}: missing or linked {file}")
    require(not (root / ".env").is_symlink(), "Linked .env is forbidden")
    for override in ("compose.override.yml", "compose.override.yaml"):
        require(not (root / override).exists(), "Use a single compose.yaml")
    model = yaml.safe_load((root / "compose.yaml").read_text(encoding="utf-8"))
    fields(model, {"services", "networks", "volumes"}, team.folder)
    for section in ("volumes", "networks", "services"):
        items = model.get(section, {})
        require(isinstance(items, dict), f"Invalid {section}")
        for key, value in items.items():
            require(re.fullmatch(prefix + "[a-z0-9][a-z0-9-]*", str(key)), f"{key}: expected prefix {prefix}")
            if section != "services":
                require(value in (None, {}), f"{key}: use project-local {section} with no options")
    services = model.get("services", {})
    web, test = prefix + "web", prefix + "test"
    require({web, test} <= services.keys(), f"Expected {web} and {test}")
    for name, config in services.items():
        fields(config, SERVICE_FIELDS, name)
        require(("image" in config) != ("build" in config), f"{name}: specify either build or image")
        if name == web:
            require("build" in config, f"{web} needs a local build")
            ports = config.get("ports")
            require(ports == [f"127.0.0.1:{team.port}:8000"] or ports == [f"{team.port}:8000"],
                    f"{web}: publish the catalog port {team.port} to 8000")
        else:
            require("ports" not in config, f"{name}: only web may publish ports")
        if "build" in config:
            validate_build(config["build"], root, name)
        validate_environment(config, name)
        require(config.get("extra_hosts", [HOST_GATEWAY]) == [HOST_GATEWAY],
                f"{name}: extra_hosts may contain only {HOST_GATEWAY}")
        expected = ["test"] if name == test else []
        require(config.get("profiles", []) == expected, f"{name}: expected profiles {expected}")
        networks = config.get("networks", ["default"])
        allowed = set(model.get("networks", {}))
        if name == web:
            allowed.add("default")
            require("default" in networks, f"{name}: join the shared default API network")
        require(isinstance(networks, list) and networks and set(networks) <= allowed,
                f"{name}: use team networks, default is reserved for web")
        for dependency in config.get("depends_on", []):
            require(dependency in services, f"{name}: dependency outside team")
        for mount in config.get("volumes", []):
            require(isinstance(mount, str), f"{name}: use named volume short syntax")
            volume, _, target = mount.partition(":")
            require(volume in model.get("volumes", {}) and target.startswith("/") and "$" not in mount,
                    f"{name}: only team named volumes may be mounted")
    return root, model


@contextmanager
def project(teams, name, free_ports=False):
    with tempfile.TemporaryDirectory() as tmp:
        includes = []
        for team in teams:
            root, model = validate(team)
            if free_ports:  # so that a test can run while `up` uses the port of the team
                model["services"][team.folder + "-web"]["ports"] = ["127.0.0.1::8000"]
            # Give Compose the exact checked model. Keep relative paths anchored in the team folder.
            path = Path(tmp) / f"{team.folder}.json"
            path.write_text(json.dumps(model), encoding="utf-8")
            includes.append({"path": str(path), "project_directory": str(root)})
        master = Path(tmp) / "compose.yaml"
        master.write_text(json.dumps({"include": includes}), encoding="utf-8")
        cmd = ["docker", "compose", "-p", name, "-f", str(master)]
        subprocess.run([*cmd, "--profile", "test", "config", "--quiet"], check=True)
        yield cmd


def health(cmd, team):
    address = subprocess.run([*cmd, "port", team.folder + "-web", "8000"],
                             check=True, capture_output=True, text=True).stdout
    port = int(address.rpartition(":")[2])
    deadline = time.monotonic() + 45
    while True:
        conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
        try:
            conn.request("GET", "/health/")
            status = conn.getresponse().status
            if status == 200:
                print(f"{team.folder} /health/ OK")
                return
            reason = f"HTTP {status}"
        except (OSError, http.client.HTTPException) as exc:
            reason = str(exc)
        finally:
            conn.close()
        if time.monotonic() >= deadline:
            raise ValueError(f"{team.folder} /health/ failed: {reason}")
        time.sleep(2)


def down():
    # By project name, so that an invalid compose.yaml of one team cannot block it.
    subprocess.run(["docker", "compose", "-p", "se1", "down", "--remove-orphans"], cwd=catalog.ROOT, check=True)


def execute(teams, action, export=None):
    ephemeral = action in {"test", "integration"}
    name = f"se1-check-{uuid.uuid4().hex[:12]}" if ephemeral else "se1"
    with project(teams, name, free_ports=ephemeral) as cmd:
        def run(*args):
            subprocess.run([*cmd, *args], check=True)

        if action == "validate":
            print("Compose OK:", ", ".join(t.folder for t in teams))
        elif action == "up":
            run("up", "-d", "--build")
        else:
            try:
                if action == "integration":
                    run("build")
                else:
                    run("--profile", "test", "build")
                if action == "build":
                    return
                if action == "test":
                    for team in teams:
                        run("run", "--rm", team.folder + "-test")
                run("up", "-d", "--no-build", "--wait", "--wait-timeout", "180")
                for team in teams:
                    health(cmd, team)
                if action == "integration":
                    for team in teams:
                        subprocess.run(["docker", "run", "--rm", "--network", name + "_default",
                                        "curlimages/curl:8.12.1", "-fsS", "--max-time", "10",
                                        f"http://{team.folder}-web:8000/health/"], check=True)
                if export:
                    import release
                    release.save(cmd, teams[0], export)
            finally:
                if ephemeral:
                    run("--profile", "test", "down", "-v", "--rmi", "local", "--remove-orphans")


def command(args):
    if args.command == "down":
        try:
            down()
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"Compose failed: {exc}")
            return 1
        return 0
    cat = catalog.load()
    names = getattr(args, "services", [])
    teams = cat.folder_teams
    if names:
        teams = [t for t in teams if t.folder in names]
        if len(teams) != len(set(names)):
            folders = ", ".join(t.folder for t in cat.folder_teams)
            print(f"Unknown team folder. Use one of: {folders}")
            return 1
        for team in teams:
            if not team.has_code:
                print(f"{team.folder} has no code yet. Create it with: python scripts/se.py new-service {team.folder}")
                return 1
    else:
        teams = [t for t in teams if t.has_code]
    if not teams:
        print("No participating services yet.")
        return 0
    try:
        export = getattr(args, "export", None)
        require(not export or len(teams) == 1, "Export one team at a time")
        execute(teams, args.command, export)
    except (ValueError, TypeError, OSError, yaml.YAMLError, subprocess.CalledProcessError) as exc:
        print(f"Compose failed: {exc}")
        return 1
    return 0
