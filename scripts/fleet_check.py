#!/usr/bin/env python3
"""Start every service in the production compose file and record what happens.

No Docker is needed. For each service built from this repository the script
copies exactly what its Dockerfile copies, installs exactly what its Dockerfile
installs into a private environment, runs its CMD and asks for /health.

What a result means: "healthy" says the service starts on its own and answers.
It does not show that it can reach the services it depends on, that its features
work, or that anything is running in production.

    python scripts/fleet_check.py                 # every service
    python scripts/fleet_check.py infinity-auth   # only the named ones

Needs `uv` (free, MIT/Apache-2.0) on PATH; set UV=/path/to/uv otherwise.
The main API refuses to start in production without a database and Redis. Point
it at throwaway local ones with FLEET_ENV_DATABASE_URL and FLEET_ENV_REDIS_URL.

Writes docs/observatory/fleet-status.json and FLEET-STATUS.md.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "observatory"
UV = os.environ.get("UV", "uv")
START_TIMEOUT = 30
ENV_TEMPLATE = ROOT / ".env.production.example"

HEALTHY = "healthy"
UNHEALTHY = "starts, health check fails"
CRASHED = "does not start"
NO_INSTALL = "packages do not install"
BAD_BUILD = "image would not build"
NOT_CHECKED = "not checked"

_port_locks: dict[int, threading.Lock] = {}
_port_guard = threading.Lock()


def _lock_for(port: int) -> threading.Lock:
    with _port_guard:
        return _port_locks.setdefault(port, threading.Lock())


def _substitute(value: str) -> str:
    """Resolve compose ${VAR:-default}; secrets get a throwaway local value."""

    def repl(match: re.Match) -> str:
        name, default = match.group(1), match.group(3)
        if default:
            return default
        if re.search(r"SECRET|KEY|PASSWORD|TOKEN|SEED", name):
            return f"local-check-{name.lower()}-" + "x" * 40
        return ""

    return re.sub(r"\$\{(\w+)(:?-([^}]*))?\}", repl, value)


def _compose_env(spec: dict) -> dict[str, str]:
    env = spec.get("environment") or []
    if isinstance(env, dict):
        pairs = [(k, "" if v is None else str(v)) for k, v in env.items()]
    else:
        pairs = [tuple(item.split("=", 1)) for item in env if "=" in item]
    resolved = {k: _substitute(v) for k, v in pairs}
    return {k: v for k, v in resolved.items() if v != ""}


def _env_file() -> dict[str, str]:
    """What `env_file: .env.production` would supply, taken from the tracked template.

    The real file holds secrets and is not read; secret-like names get throwaway values.
    """
    values = {}
    for line in ENV_TEMPLATE.read_text().splitlines():
        match = re.match(r"([A-Z][A-Z0-9_]*)=(.*)$", line.strip())
        if not match:
            continue
        name, value = match.groups()
        value = value.split(" #")[0].strip().strip("\"'")
        if re.search(r"SECRET|KEY_SEED|MASTER_KEY|PASSWORD|TOKEN|SECRET_KEY", name):
            value = f"local-check-{name.lower()}-" + "x" * 40
        if value and "[" not in value:  # a [fill-me-in] placeholder connects nowhere
            values[name] = value
    return values


def _instructions(dockerfile: Path) -> list[tuple[str, str]]:
    text = re.sub(r"\\\s*\n", " ", dockerfile.read_text())
    found = []
    for line in text.splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and not parts[0].startswith("#"):
            found.append((parts[0].upper(), parts[1]))
    return found


def _excluded(context: Path):
    """A copytree filter that leaves out what Docker would not put in the image.

    Environment files are left out at any depth: a developer's real one would
    point the service under test at a real database.
    """
    root_only, any_depth = [], [".git", "node_modules", "__pycache__", ".env", ".env.*"]
    ignore_file = context / ".dockerignore"
    if ignore_file.is_file():
        for line in ignore_file.read_text().splitlines():
            line = line.strip().rstrip("/")
            if line.startswith("**/"):
                any_depth.append(line[3:])
            elif line and not line.startswith(("#", "!")):
                root_only.append(line)

    def ignore(folder: str, names: list[str]) -> set[str]:
        here = Path(folder).relative_to(context)
        return {
            name
            for name in names
            if any(fnmatch.fnmatch(name, p) for p in any_depth)
            or any(fnmatch.fnmatch((here / name).as_posix(), p) for p in root_only)
        }

    return ignore


def _ports_used(command: str, app: Path, port: int, steps) -> list[int]:
    """Every port this service may open, so no two checks share one at a time."""
    text = command + "".join(p.read_text() for p in (app / ".bin").glob("*"))
    ports = {port} | {int(p) for p in re.findall(r"--port[ =]+(\d+)", text)}
    exposed = (rest.split()[0].split("/")[0] for op, rest in steps if op == "EXPOSE")
    ports |= {int(value) for value in exposed if value.isdigit()}
    return sorted(ports)  # one fixed order, so two checks cannot deadlock


def _stage(steps, context: Path, extra: dict[str, Path], app: Path) -> tuple[list[str], Path]:
    """Replay COPY, WORKDIR and mkdir. Returns what was missing and the final directory."""
    workdir = "/app"
    missing: list[str] = []
    for op, rest in steps:
        if op == "FROM":
            workdir = "/app"
        elif op == "WORKDIR":
            workdir = rest.strip()
        elif op == "RUN":
            for match in re.finditer(r"\bmkdir -p ([^&;|>]+)", rest):
                for folder in match.group(1).split():
                    path = folder if folder.startswith("/") else f"{workdir.rstrip('/')}/{folder}"
                    if path.startswith("/app/"):
                        (app / path[len("/app/") :]).mkdir(parents=True, exist_ok=True)
        elif op == "COPY":
            tokens = shlex.split(rest)
            flags = [t for t in tokens if t.startswith("--")]
            tokens = [t for t in tokens if not t.startswith("--")]
            source_root = context
            named = next((f.split("=", 1)[1] for f in flags if f.startswith("--from=")), None)
            if named is not None:
                if named not in extra:
                    continue  # an earlier build stage; packages are installed separately
                source_root = extra[named]
            *sources, dest = tokens
            target = dest if dest.startswith("/") else f"{workdir.rstrip('/')}/{dest}"
            if target.startswith("/usr/local/bin/"):  # entrypoint scripts
                target_path = app / ".bin" / target.rsplit("/", 1)[1]
            elif target == "/app" or target.startswith("/app/"):
                target_path = app / target[len("/app") :].lstrip("/")
            else:
                continue
            as_dir = dest.endswith(("/", ".")) or len(sources) > 1
            for source in sources:
                matches = (
                    [source_root]
                    if source in (".", "./")
                    else sorted(source_root.glob(source.rstrip("/")))
                )
                if not matches:
                    missing.append(source)
                for item in matches:
                    if item.is_dir():
                        shutil.copytree(
                            item,
                            target_path,
                            dirs_exist_ok=True,
                            ignore=_excluded(source_root),
                        )
                    else:
                        goes_to = target_path / item.name if as_dir else target_path
                        goes_to.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy(item, goes_to)
                        if goes_to.parent.name == ".bin":
                            goes_to.chmod(0o755)
    cwd = app / workdir[len("/app") :].lstrip("/") if workdir.startswith("/app") else app
    cwd.mkdir(parents=True, exist_ok=True)
    return missing, cwd


def _pip_arguments(steps, app: Path) -> list[str]:
    args: list[str] = []
    for op, rest in steps:
        if op != "RUN":
            continue
        for command in re.split(r"&&|;", rest):
            match = re.search(r"\bpip3? install\b(.*)", command)
            if not match:
                continue
            tokens = iter(shlex.split(match.group(1)))
            for token in tokens:
                if token in ("-r", "--requirement"):
                    name = Path(next(tokens)).name
                    hit = next(app.rglob(name), None)
                    if hit:
                        args += ["-r", str(hit)]
                elif token in ("--prefix", "--target", "-i", "--index-url"):
                    next(tokens, None)
                elif not token.startswith("-") and token not in ("pip", "setuptools", "wheel"):
                    args.append(token)
    return args


def _command(steps) -> str | None:
    cmd = None
    for op, rest in steps:
        if op in ("CMD", "ENTRYPOINT"):
            rest = rest.strip()
            if rest.startswith("["):
                parts = json.loads(rest)
                cmd = parts[2] if parts[:2] == ["sh", "-c"] else shlex.join(parts)
            else:
                cmd = rest
    return cmd


def _port(spec: dict, steps) -> tuple[int | None, bool]:
    """The port the rest of the estate will call, and whether compose says so.

    The env file is deliberately ignored here: it can move where a service
    listens, but not where Traefik and its neighbours look for it.
    """
    for label in spec.get("labels") or []:
        match = re.search(r"loadbalancer\.server\.port=(\d+)", str(label))
        if match:
            return int(match.group(1)), True
    for key, value in _compose_env(spec).items():
        if re.fullmatch(r"(\w+_)?PORT", key) and value.isdigit():
            return int(value), True
    for mapping in spec.get("ports") or []:
        return int(str(mapping).split(":")[-1].split("/")[0]), True
    for op, rest in steps:
        if op == "EXPOSE":
            return int(rest.split()[0].split("/")[0]), False
    return None, False


def _get(url: str) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, timeout=10) as response:  # noqa: S310 - loopback only
            return response.status, response.read().decode(errors="replace")
    except urllib.error.HTTPError as error:
        return error.code, ""
    except OSError:
        return 0, ""


def _last_error(log: str) -> str:
    lines = [line.strip() for line in log.splitlines() if line.strip()]
    errors = [line for line in lines if re.search(r"Error|Exception|error:", line)]
    return (errors or lines or ["no output"])[-1][:200]


def check(name: str, spec: dict, work: Path) -> dict:
    build = spec.get("build")
    if not build:
        return {"status": NOT_CHECKED, "detail": f"ready-made image {spec.get('image', '?')}"}
    if isinstance(build, str):
        build = {"context": build}
    context = (ROOT / build.get("context", ".")).resolve()
    dockerfile = context / build.get("dockerfile", "Dockerfile")
    if context.is_dir() and not any(context.iterdir()):
        return {"status": NOT_CHECKED, "detail": "git submodule is not checked out here"}
    if not dockerfile.is_file():
        return {"status": BAD_BUILD, "detail": f"no Dockerfile at {dockerfile.relative_to(ROOT)}"}

    steps = _instructions(dockerfile)
    base = next((rest for op, rest in reversed(steps) if op == "FROM"), "")
    if "python" not in base:
        return {"status": NOT_CHECKED, "detail": f"not a Python image ({base.split('@')[0]})"}

    extra = {k: (ROOT / v).resolve() for k, v in (build.get("additional_contexts") or {}).items()}
    home = work / name
    app = home / "app"
    app.mkdir(parents=True)
    missing, cwd = _stage(steps, context, extra, app)
    if missing:
        return {"status": BAD_BUILD, "detail": f"COPY of missing path: {', '.join(missing)}"}

    venv = home / "venv"
    subprocess.run([UV, "venv", "-q", "-p", "3.12", str(venv)], check=True, capture_output=True)
    packages = _pip_arguments(steps, app)
    if packages:
        done = subprocess.run(
            [UV, "pip", "install", "-q", "-p", str(venv / "bin" / "python"), *packages],
            capture_output=True,
            text=True,
            cwd=app,
        )
        if done.returncode != 0:
            return {"status": NO_INSTALL, "detail": _last_error(done.stderr)}

    env = {
        "PATH": f"{venv}/bin:{app}/.bin:/usr/bin:/bin",
        "HOME": str(home),
        "PYTHONPATH": str(app),
    }
    for op, rest in steps:
        if op == "ENV":
            for key, value in re.findall(r"(\w+)=(\S+)", rest):
                env[key] = value.strip('"').replace("/app", str(app))
    if spec.get("env_file"):
        env.update(_env_file())
    env.update(_compose_env(spec))
    # FLEET_ENV_DATABASE_URL=... hands DATABASE_URL to every service under test.
    env.update(
        {k[len("FLEET_ENV_") :]: v for k, v in os.environ.items() if k.startswith("FLEET_ENV_")}
    )
    env = {
        k: re.sub(r"^/(data|app)\b", lambda m: str(home / m.group(1)), v) for k, v in env.items()
    }
    (home / "data").mkdir(exist_ok=True)

    command = _command(steps)
    port, declared = _port(spec, steps)
    if not command or not port:
        return {"status": NOT_CHECKED, "detail": "no command or port could be read"}
    command = command.replace("/app", str(app))

    log_path = home / "log"
    locks = [_lock_for(p) for p in _ports_used(command, app, port, steps)]
    for lock in locks:
        lock.acquire()
    try:
        if _get(f"http://127.0.0.1:{port}/health")[0]:
            return {"status": NOT_CHECKED, "detail": f"port {port} is already in use"}
        with log_path.open("w") as log:
            process = subprocess.Popen(
                ["sh", "-c", command],
                cwd=cwd,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        try:
            code = 0
            deadline = time.monotonic() + START_TIMEOUT
            while time.monotonic() < deadline and process.poll() is None:
                code, _ = _get(f"http://127.0.0.1:{port}/health")
                if code:
                    break
                time.sleep(0.5)
            if not code:
                # It may be up on a different port from the one it is expected on.
                found = re.search(r"running on https?://[\d.]+:(\d+)", log_path.read_text())
                if found and int(found.group(1)) != port:
                    actual = int(found.group(1))
                    code, _ = _get(f"http://127.0.0.1:{actual}/health")
                    if code and declared:
                        detail = f"listens on {actual}, but compose sends traffic to {port}"
                        return {"status": UNHEALTHY, "port": actual, "detail": detail}
                    port = actual if code else port
            if code == 200:
                spec_code, body = _get(f"http://127.0.0.1:{port}/openapi.json")
                result = {"status": HEALTHY, "port": port}
                if spec_code == 200:
                    result["endpoints"] = len(json.loads(body).get("paths", {}))
                return result
            if code:
                return {"status": UNHEALTHY, "port": port, "detail": f"/health returned {code}"}
            return {"status": CRASHED, "port": port, "detail": _last_error(log_path.read_text())}
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
    finally:
        for lock in reversed(locks):
            lock.release()


def render(results: dict[str, dict], when: str) -> str:
    counts = Counter(r["status"] for r in results.values())
    lines = [
        "# Fleet status",
        "",
        f"Measured {when} by `scripts/fleet_check.py`. Regenerate with `make fleet-check`.",
        "",
        "**Healthy** means the service starts on its own, from what its Dockerfile copies and",
        "installs, and answers `/health`. It does not show that it can reach its dependencies,",
        "that its features work, or that it is deployed anywhere.",
        "",
        "| Result | Services |",
        "|---|---:|",
    ]
    order = [HEALTHY, UNHEALTHY, CRASHED, NO_INSTALL, BAD_BUILD, NOT_CHECKED]
    lines += [f"| {status} | {counts[status]} |" for status in order if counts[status]]
    lines.append(f"| **total** | **{len(results)}** |")
    for status in order[1:] + order[:1]:
        names = sorted(n for n, r in results.items() if r["status"] == status)
        if not names:
            continue
        lines += [
            "",
            f"## {status.capitalize()}",
            "",
            "| Service | Port | Detail |",
            "|---|---:|---|",
        ]
        for name in names:
            result = results[name]
            detail = result.get("detail") or (
                f"{result['endpoints']} endpoints" if "endpoints" in result else ""
            )
            lines.append(f"| `{name}` | {result.get('port', '')} | {detail.replace('|', '/')} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("services", nargs="*", help="only these (default: all)")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args(argv)

    services = yaml.safe_load((ROOT / "docker-compose.production.yml").read_text())["services"]
    unknown = set(args.services) - set(services)
    if unknown:
        parser.error(f"not in the compose file: {', '.join(sorted(unknown))}")
    chosen = args.services or list(services)

    def safe(name: str) -> dict:
        try:
            return check(name, services[name], work)
        except Exception as error:  # one odd service must not lose the whole run
            return {"status": NOT_CHECKED, "detail": f"checker error: {error}"[:200]}

    with tempfile.TemporaryDirectory(prefix="fleet-") as tmp:
        work = Path(tmp)
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            results = {}
            for name, result in zip(chosen, pool.map(safe, chosen), strict=True):
                results[name] = result
                print(f"{name:40} {result['status']:28} {result.get('detail', '')}", flush=True)

    if args.services:
        return 0  # a partial run must not overwrite the estate-wide record
    when = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fleet-status.json").write_text(
        json.dumps({"measured": when, "services": results}, indent=2) + "\n"
    )
    (OUT / "FLEET-STATUS.md").write_text(render(results, when))
    print(dict(Counter(r["status"] for r in results.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
