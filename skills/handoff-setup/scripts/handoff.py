#!/usr/bin/env python3

import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
import tomllib
from pathlib import Path

IMAGE = "grok-agent:local"

CONFIDENTIAL = re.compile(r"(sk-or-[A-Za-z0-9_-]+|github_pat_[A-Za-z0-9_]+|ghp_[A-Za-z0-9]+|Bearer\s+[A-Za-z0-9._-]+)", re.I)

PROTECTED_BRANCHES = {"main", "master", "HEAD"}

AGENT_EMAIL = os.environ.get("AGENT_EMAIL", "grok-agent@localhost")
AGENT_NAME = os.environ.get("AGENT_NAME", "grok[agent]")

LOG_DIR = Path.home() / "logs"
LOG_FILE: Path | None = None


def _slugify(part: str) -> str:
    part = re.sub(r"[^A-Za-z0-9._-]+", "-", part).strip("-")
    return part or "unknown"


def _repo_slug(repo_url: str) -> str:
    tail = repo_url.rstrip("/").rsplit("/", 1)[-1]
    return _slugify(tail[:-4] if tail.endswith(".git") else tail)


def _init_log_file(repo_url: str, branch: str) -> None:
    global LOG_FILE
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    name = f"handoff-{_repo_slug(repo_url)}-{_slugify(branch)}-{ts}.log"
    LOG_FILE = LOG_DIR / name


def _redact(text: str) -> str:
    return CONFIDENTIAL.sub("<redacted>", text)


class Tee:
    def __init__(self, original):
        self.original = original
        assert LOG_FILE is not None
        self.log = LOG_FILE.open("a", encoding="utf-8")

    def write(self, text: str) -> int:
        redacted = _redact(text)
        self.original.write(redacted)
        self.log.write(redacted)
        self.log.flush()
        return len(text)

    def flush(self):
        self.original.flush()
        self.log.flush()

    def isatty(self):
        return getattr(self.original, "isatty", lambda: False)()

    def fileno(self):
        return self.original.fileno()


def install_logging() -> None:
    global LOG_FILE
    assert LOG_FILE is not None
    try:
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        os.chmod(LOG_DIR, 0o700)
        LOG_FILE.touch()
        os.chmod(LOG_FILE, 0o600)
    except OSError as e:
        print(f"error: cannot set up log file {LOG_FILE}: {e}", file=sys.stderr)
        sys.exit(1)
    sys.stdout = Tee(sys.__stdout__)
    sys.stderr = Tee(sys.__stderr__)
    print(f"handoff: log={LOG_FILE}")


def die(msg: str, code: int = 1) -> "SystemExit":
    print(f"error: {msg}", file=sys.stderr)
    return SystemExit(code)


def run(args, *, cwd=None, env=None, check=True, capture=None):
    try:
        result = subprocess.run(args, cwd=cwd, env=env, text=True,
                                stdin=subprocess.DEVNULL,
                                capture_output=capture is not None and capture)
    except FileNotFoundError:
        raise die(f"command not found: {args[0]}")
    if check and result.returncode != 0:
        out = (result.stderr or result.stdout or "") if capture else ""
        raise die(f"command failed: {' '.join(args)}\n{out.strip()}")
    return result


def git_env() -> dict:
    env = os.environ.copy()
    env.update({
        "GIT_CONFIG_COUNT": "5",
        "GIT_CONFIG_KEY_0": "credential.helper",
        "GIT_CONFIG_VALUE_0": '!f() { echo username=x-access-token; echo "password=$GH_TOKEN"; }; f',
        "GIT_CONFIG_KEY_1": "credential.useHttpPath",
        "GIT_CONFIG_VALUE_1": "true",
        "GIT_CONFIG_KEY_2": "user.email",
        "GIT_CONFIG_VALUE_2": AGENT_EMAIL,
        "GIT_CONFIG_KEY_3": "user.name",
        "GIT_CONFIG_VALUE_3": AGENT_NAME,
        "GIT_CONFIG_KEY_4": "core.hooksPath",
        "GIT_CONFIG_VALUE_4": "/dev/null",
    })
    return env


def git(root: Path, *args: str, check=True, capture=True, env=None):
    return run(["git", "-C", str(root), *args], check=check,
               capture=capture, env=env or git_env())


def normalize_repo_url(url: str) -> str:
    m = re.match(r"^(?:git@|ssh://git@)([^/:]+)[:/](.+)$", url.strip())
    if m:
        host, tail = m.group(1), m.group(2)
        return f"https://{host}/{tail}"
    return url


def repo_url_ok(url: str) -> bool:
    return url.startswith("https://") or url.startswith("file://") or url.startswith("/")


def render_grok_config(handoff_toml: Path) -> tuple[str, str]:
    """Build the Grok config from handoff.toml. Returns (config_text, model_id)."""
    try:
        with handoff_toml.open("rb") as f:
            cfg = tomllib.load(f)
    except FileNotFoundError:
        raise die(f"agent config not found: {handoff_toml}")
    except tomllib.TOMLDecodeError as e:
        raise die(f"invalid TOML in {handoff_toml}: {e}")
    model = cfg.get("model")
    if not isinstance(model, dict):
        raise die(f"{handoff_toml} must contain a [model] table")
    mid = model.get("id")
    if not isinstance(mid, str) or not mid.strip():
        raise die(f"{handoff_toml}: [model] must set id (the table key and --model value)")

    def scalar(value, key):
        if isinstance(value, bool):
            return "true" if value else "false"
        if isinstance(value, (int, float)):
            return str(value)
        if isinstance(value, str):
            return json.dumps(value, ensure_ascii=False)
        raise die(f"{handoff_toml}: [model] key {key!r} has an unsupported value")

    def value(val, key):
        if isinstance(val, dict):
            if not val:
                return "{}"
            inner = ", ".join(f"{json.dumps(str(k))} = {value(v, k)}" for k, v in val.items())
            return "{ " + inner + " }"
        if isinstance(val, list):
            if not val:
                return "[]"
            return "[ " + ", ".join(value(item, key) for item in val) + " ]"
        return scalar(val, key)

    table_key = mid if re.fullmatch(r"[A-Za-z0-9_-]+", mid) else json.dumps(mid)
    lines = ["[models]", f"default = {json.dumps(mid)}", "", f"[model.{table_key}]"]
    for k, v in model.items():
        if k == "id":
            continue
        if not re.fullmatch(r"[A-Za-z0-9_-]+", k):
            raise die(f"{handoff_toml}: unsupported [model] key name: {k!r}")
        lines.append(f"{k} = {value(v, k)}")
    return "\n".join(lines) + "\n", mid


def docker_base_image(handoff_toml: Path) -> str:
    """Return [docker] base_image from handoff.toml."""
    try:
        with handoff_toml.open("rb") as f:
            cfg = tomllib.load(f)
    except FileNotFoundError:
        raise die(f"agent config not found: {handoff_toml}")
    except tomllib.TOMLDecodeError as e:
        raise die(f"invalid TOML in {handoff_toml}: {e}")
    docker = cfg.get("docker")
    base = docker.get("base_image") if isinstance(docker, dict) else None
    if not isinstance(base, str) or not base.strip():
        raise die(f"{handoff_toml} must set [docker] base_image")
    return base.strip()


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Run a task in a dockerized Grok Build on a remote machine.")
    parser.add_argument("--repo", required=True, help="HTTPS repo URL to clone, or a file:// path or absolute path to a bare repo.")
    parser.add_argument("--branch", required=True, help="Target branch; must already exist on origin.")
    parser.add_argument("--model", default=None, help="Model id passed to grok --model. Omit to use the model configured in handoff.toml.")
    args = parser.parse_args()
    branch = args.branch
    repo_url = normalize_repo_url(args.repo)
    _init_log_file(repo_url, branch)
    install_logging()

    if sys.stdin.isatty():
        raise die("task prompt must be piped on stdin")
    try:
        task_text = sys.stdin.read().strip()
    except UnicodeDecodeError:
        raise die("stdin is not valid UTF-8")
    if not task_text:
        raise die("task prompt is empty")

    if not repo_url_ok(repo_url):
        raise die(f"unsupported repo URL: {repo_url}")

    if branch in PROTECTED_BRANCHES:
        raise die(f"refusing to push to protected branch: {branch}")

    image = IMAGE

    handoff_toml = Path(__file__).resolve().parent / "handoff.toml"
    config_text, config_model = render_grok_config(handoff_toml)
    model = args.model or config_model

    agent_env = Path.home() / ".env"
    run(["docker", "info"], check=True, capture=True)

    work_dir = Path(os.environ.get("WORK_DIR", f"/tmp/handoff.{secrets.token_hex(4)}"))
    work_dir.mkdir(parents=True, exist_ok=False)
    task_file = work_dir / "task.md"
    task_file.write_text(
        "# Handoff task\n\n## Task\n" + task_text + "\n\n## Handoff\n"
        "- Write the intended commit message to `.git/COMMIT_EDITMSG`\n"
        "  (subject on line 1, optional body, max 72-char subject).\n"
        "- Do not run `git commit`, `git push`, or any history rewrite yourself.\n"
    )

    def task_slug() -> str:
        m = re.search(r'(?ms)^## Task\n([^\n#]+)', task_file.read_text())
        raw = (m.group(1) if m else "task").lower().strip()
        return re.sub(r"[^a-z0-9]+", "-", raw).strip("-")[:48] or f"task-{secrets.randbelow(10000)}"

    slug = task_slug()
    config_file = work_dir / "grok_config.toml"
    config_file.write_text(config_text)

    print(f"handoff: repo={repo_url}")
    print(f"handoff: branch={branch}")
    print(f"handoff: model={model}")
    print(f"handoff: image={image}")

    if run(["docker", "image", "inspect", image], check=False, capture=True).returncode != 0:
        script_dir = Path(__file__).resolve().parent
        dockerfile = script_dir / "Dockerfile"
        build_args = ["docker", "build", "-t", image, "-f", str(dockerfile), str(dockerfile.parent)]
        base = docker_base_image(handoff_toml)
        build_args += ["--build-arg", f"BASE_IMAGE={base}"]
        run(build_args, check=True)

    repo_dir = work_dir / "repo"
    env = git_env()
    run(["git", "clone", "-q", "--", repo_url, str(repo_dir)], check=True, env=env)
    git(repo_dir, "config", "user.email", AGENT_EMAIL)
    git(repo_dir, "config", "user.name", AGENT_NAME)

    def fetch_branch(remote_branch: str) -> str | None:
        ref = f"refs/remotes/origin/{remote_branch}"
        r = git(repo_dir, "fetch", "-q", "origin", f"refs/heads/{remote_branch}:{ref}",
                check=False, env=env)
        if r.returncode != 0:
            return None
        return git(repo_dir, "rev-parse", ref, env=env).stdout.strip()

    remote_sha = fetch_branch(branch)
    if not remote_sha:
        raise die(f"branch not found on origin: {branch}")
    git(repo_dir, "checkout", "-q", "-b", branch, f"refs/remotes/origin/{branch}", env=env)

    agent_cmd = (
        f'grok --prompt-file /task.md --cwd /workspace --always-approve --model {model}\n'
    )

    uid, gid = os.getuid(), os.getgid()
    docker_cmd = [
        "docker", "run", "--rm",
        "-v", f"{repo_dir}:/workspace",
        "-v", f"{task_file}:/task.md:ro",
        "-v", f"{agent_env}:/opt/bashenv:ro",
        "-e", "HOME=/opt/grok",
        "--user", f"{uid}:{gid}",
        "-w", "/workspace",
        "-v", f"{config_file}:/opt/grok/config.toml:ro",
        image,
        "bash", "-lc",
        (
            'set -euo pipefail\n'
            f'git config --global user.email "{AGENT_EMAIL}"\n'
            f'git config --global user.name "{AGENT_NAME}"\n'
            + agent_cmd
        ),
    ]
    print("=" * 72)
    print("handoff: agent output begin")
    print("=" * 72)
    agent = subprocess.Popen(docker_cmd, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, bufsize=1)
    assert agent.stdout is not None
    for line in agent.stdout:
        print(line, end="")
    rc = agent.wait()
    print("=" * 72)
    print(f"handoff: agent output end (exit {rc})")
    print("=" * 72)
    if rc != 0:
        raise die(f"agent exited with status {rc}")
    print("handoff: agent finished, committing")

    msg_file = work_dir / "MSG"
    commit_editmsg = repo_dir / ".git" / "COMMIT_EDITMSG"
    if commit_editmsg.is_file():
        body = [ln for ln in commit_editmsg.read_text().splitlines() if not ln.startswith("#")]
        text = "\n".join(body).strip("\n")
        if text.strip():
            msg_file.write_text(text + "\n")

    git(repo_dir, "add", "-A", env=env)
    staged = git(repo_dir, "diff", "--cached", "--quiet", check=False, env=env)
    if staged.returncode == 0:
        print("handoff: agent produced no changes")
        return 3

    if msg_file.exists():
        lines = msg_file.read_text().splitlines()
        msg, body = lines[0], "\n".join(lines[2:])
    else:
        msg = (" ".join(slug.split("-")).capitalize()[:72]) or "Implement task"
        body = ""
    msg = msg[:72].rstrip(".")

    if body:
        msg_full = f"{msg}\n\n{body}\n"
        r = subprocess.run(["git", "-C", str(repo_dir), "commit", "-q", "--cleanup=strip", "-F", "-"],
                           input=msg_full, text=True, env=env)
        if r.returncode != 0:
            raise die("git commit failed")
    else:
        git(repo_dir, "commit", "-q", "--cleanup=strip", "-m", msg, env=env)

    def push_with_lease() -> bool:
        sha = fetch_branch(branch)
        if not sha:
            print(f"handoff: remote branch {branch} disappeared; nothing to lease against", file=sys.stderr)
            return False
        r = git(repo_dir, "push", "--no-verify", f"--force-with-lease=refs/heads/{branch}:{sha}",
                "origin", f"refs/heads/{branch}:refs/heads/{branch}", check=False, capture=True, env=env)
        return r.returncode == 0

    first_push = git(repo_dir, "push", "--no-verify", "origin",
                     f"refs/heads/{branch}:refs/heads/{branch}", check=False, capture=True, env=env)
    if first_push.returncode != 0:
        detail = (first_push.stderr or first_push.stdout or "").strip()
        if detail:
            print(detail, file=sys.stderr)
        print(f"handoff: push rejected; origin/{branch} moved. Rebasing onto current tip...")
        try:
            git(repo_dir, "fetch", "-q", "origin", f"refs/heads/{branch}:refs/remotes/origin/{branch}", env=env)
        except SystemExit:
            raise die(f"fetch of origin/{branch} failed after push rejection")
        remote_sha = git(repo_dir, "rev-parse", f"refs/remotes/origin/{branch}", env=env).stdout.strip()
        rebase = git(repo_dir, "rebase", f"refs/remotes/origin/{branch}", check=False, env=env)
        if rebase.returncode != 0:
            git(repo_dir, "rebase", "--abort", check=False, env=env)
            raise die(f"rebase onto origin/{branch} failed: conflict; branch untouched on origin")
        if not push_with_lease():
            raise die(f"push failed again; origin moved during retry (pinned to {remote_sha})")
        print(f"handoff: re-synced (rebased onto origin/{branch} @ {remote_sha}) and pushed")

    result_sha = git(repo_dir, "rev-parse", "HEAD", env=env).stdout.strip()
    print(f"handoff: pushed {result_sha} to origin/{branch}")
    shutil.rmtree(work_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
