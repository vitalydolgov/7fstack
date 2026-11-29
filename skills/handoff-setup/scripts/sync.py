#!/usr/bin/env python3

import argparse
import hashlib
import io
import os
import re
import subprocess
import sys
import tarfile
import tomllib
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
IMAGE = "grok-agent:local"

SSH_OPTS = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
            "-o", "ServerAliveInterval=10", "-o", "ServerAliveCountMax=3"]


def die(msg: str, code: int = 1):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def load_env(path: Path) -> dict:
    values = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            values[key.strip()] = value
    return values


def ssh(host: str, command: str, input_bytes=None) -> subprocess.CompletedProcess:
    return subprocess.run(SSH_OPTS + [host, command],
                          input=input_bytes, capture_output=True, check=False)


def ssh_or_die(host: str, command: str, input_bytes=None) -> bytes:
    result = ssh(host, command, input_bytes)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or b"").decode("utf-8", errors="replace").strip()
        die(f"ssh command failed: {command}\n{detail}", result.returncode)
    return result.stdout


def build_tar(remote_config: Path) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tf:
        tf.add(SCRIPT_DIR / "handoff.py", arcname="handoff.py")
        tf.add(SCRIPT_DIR / "Dockerfile", arcname="Dockerfile")
        tf.add(remote_config, arcname="handoff.toml")
    return buffer.getvalue()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync the handoff scripts and a filled-in config to a remote runner and build the agent image there.")
    parser.add_argument("work_dir", help="local working directory holding .handoff and handoff.toml")
    args = parser.parse_args()

    work_dir = Path(args.work_dir).expanduser()
    if not work_dir.is_dir():
        die(f"working directory not found: {args.work_dir}")

    env = os.environ.copy()
    env_file = work_dir / ".handoff"
    if env_file.is_file():
        env.update(load_env(env_file))

    host = env.get("X_RUNNER_ALIAS")
    if not host:
        die(f"X_RUNNER_ALIAS is not set (or .handoff not found in {work_dir})")

    config = work_dir / "handoff.toml"
    if not config.is_file():
        die(f"handoff.toml not found in {work_dir}")
    config_text = config.read_text(encoding="utf-8")
    if re.search(r"<[^>]+>", config_text):
        die("handoff.toml still holds placeholders - fill it in before syncing")
    try:
        with config.open("rb") as f:
            toml = tomllib.load(f)
    except tomllib.TOMLDecodeError as e:
        die(f"invalid TOML in {config}: {e}")
    docker = toml.get("docker")
    base_image = docker.get("base_image") if isinstance(docker, dict) else None
    if not isinstance(base_image, str) or not base_image.strip():
        die(f"{config} must set [docker] base_image")
    base_image = base_image.strip()


    remote_home_result = ssh(host, 'printf %s "$HOME"')
    if remote_home_result.returncode != 0:
        detail = (remote_home_result.stderr or b"").decode("utf-8", errors="replace").strip()
        die(f"could not reach the remote runner\n{detail}", remote_home_result.returncode)
    remote_home = remote_home_result.stdout.decode("utf-8", errors="replace").strip()
    if not remote_home:
        die("could not resolve remote home")
    remote_dir = f"{remote_home}/handoff"

    ssh_or_die(host, f"install -d -m 0755 '{remote_dir}'")

    tar_bytes = build_tar(config)
    local_md5 = hashlib.md5(tar_bytes).hexdigest()

    remote_md5 = ssh_or_die(
        host,
        f"cat > '{remote_dir}/.handoff-sync.tar' && md5sum '{remote_dir}/.handoff-sync.tar' | awk '{{print $1}}'",
        input_bytes=tar_bytes,
    ).decode("utf-8", errors="replace").strip()
    if local_md5 != remote_md5:
        ssh(host, f"rm -f '{remote_dir}/.handoff-sync.tar'")
        die(f"tar md5 mismatch: local={local_md5} remote={remote_md5}")

    ssh_or_die(host, f"set -e; tar -xf '{remote_dir}/.handoff-sync.tar' -C '{remote_dir}'; "
                      f"rm -f '{remote_dir}/.handoff-sync.tar'")

    ssh_or_die(host, f"set -e\n"
                      f"chmod 0755 '{remote_dir}/handoff.py'\n"
                      f"chmod 0600 '{remote_dir}/handoff.toml'\n"
                      f"docker build -t '{IMAGE}' -f '{remote_dir}/Dockerfile' "
                      f"--build-arg BASE_IMAGE='{base_image}' '{remote_dir}'")

    print(f"handoff synced to {host}:{remote_dir} (image {IMAGE})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
