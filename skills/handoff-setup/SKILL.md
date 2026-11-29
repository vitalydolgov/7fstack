---
name: handoff-setup
description: >
  Set up a remote machine as an isolated agent runner: create the
  agent user over SSH, sync the runner scripts and a filled-in
  configuration over SSH, and build the container image on the
  remote. Use when the user asks to set up or install a remote runner.
metadata:
  short-description: "Set up a remote machine as an isolated agent runner"
---

A remote runner is a machine whose container builds and runs the agent.
Machine-specific values — host, alias, base image, model configuration, API key
— live, untracked, at the repository root and on the remote. Prepare the remote
over SSH, then sync the generic scripts and the filled-in configuration and
build the image. Ask for each step's details when you get to it. SSH keys and
`~/.ssh/config` are the user's responsibility; do not create keys, install
authorized keys, or edit SSH configuration.

## Steps

### 1. Prepare the remote machine over SSH

Ask for the remote access before connecting. If the user has not answered, ask —
do not guess:

- The host to reach (IP or hostname), the port (default 22), and the login
  account. If no account is provided, use `root`. The account must be root or
  have non-interactive sudo privilege.
- The identity file to log in with — an existing `~/.ssh` key. Do not create
  keys; if the user has none, stop and report.
- The local SSH alias that reaches the agent user — already configured by the
  user. Do not edit `~/.ssh/config`; if the user has no alias for it, stop and
  report.

The first connection is interactive so the user can confirm the host key:

```bash
ssh -p <port> -i <identity> <login>@<host> true
```

Once the host key is known, further commands can use `-o BatchMode=yes`. Detect
the privilege mode first:

```bash
ssh -o BatchMode=yes -p <port> -i <identity> <login>@<host> 'id -u'
```

If the result is `0`, the account is root and privileged commands run directly.
Otherwise verify sudo before doing anything:

```bash
ssh -o BatchMode=yes -p <port> -i <identity> <login>@<host> 'sudo -n true'
```

If `sudo -n true` fails, stop and report — non-interactive sudo (a `NOPASSWD`
rule) or a root login is required; do not answer password prompts. Below,
`$SUDO` is empty for a root login and `sudo -n` otherwise.

- Check docker: `docker info` must succeed. If it fails with a permission error,
  try `$SUDO docker info`; otherwise stop and report. If neither works, docker
  is required on the remote and must already be running. Do not install it.

Ask for the agent account to create before creating it:

- The username (default `agent` if none is provided). The local alias to reach
  it was asked above.

- Create the agent user if it does not exist (`id <user>` first):

  ```bash
  $SUDO useradd --create-home --shell /bin/bash <user>
  ```

  Add it to the docker group: `$SUDO usermod -aG docker <user>`.

### 2. Verify the agent alias

Verify the whole chain with a login as the agent user:

```bash
ssh -o BatchMode=yes <alias> 'whoami'
```

It must print the agent username. If it fails, stop and report — the alias and
the agent user's authorized keys are configured by the user; do not change SSH
configuration to fix them. On a first-time setup the agent user was just
created, so its authorized keys do not exist yet: the user installs their public
key for the agent user (via the login account) and the check is repeated.

### 3. Configure the remote environment

Ask for the inputs before writing anything. If the user has not answered, ask —
do not guess:

- The base image for the build (`base_image` in the `[docker]` table of
  `handoff.toml`) — a Debian/Ubuntu image the Dockerfile's `apt-get` step can
  use. If the user has no preference, use the latest Ubuntu LTS release; check
  what is current when the setup runs instead of assuming a version.
- The model configuration: the default is the model currently in use, or a
  custom model. Copy the matching `[model.*]` entry from the user's current Grok
  config (`~/.grok/config.toml`) into `handoff.toml` (step 4) instead of
  retyping it. If several entries can serve as the default, ask the user which
  one to copy. The env key is the one named by the copied configuration. Do not
  set API keys; the user sets the value themselves.

Do not set API keys. First check whether the remote `~/.env` already exists:

```bash
ssh -o BatchMode=yes -p <port> -i <identity> <login>@<host> \
    "$SUDO test -f /home/<user>/.env"
```

If it exists, leave it alone and tell the user what it should hold (the model
env key, `GH_TOKEN`, mode `0600`). If it does not exist, create an empty one
with a comment pointing at those keys, piped over stdin:

```bash
printf '# Add the model API key and GH_TOKEN here. Mode must stay 0600.\n' | \
    ssh -o BatchMode=yes -p <port> -i <identity> <login>@<host> \
    "$SUDO sh -c 'cat > /home/<user>/.env && chmod 0600 /home/<user>/.env && chown <user>:<user> /home/<user>/.env'"
```

Either way, inform the user that they should set the model API key and
`GH_TOKEN` in that file themselves (mode kept at `0600`) — without them the
agent cannot reach the model API or push over HTTPS. This file never enters the
repository.

### 4. Prepare the working directory

The working directory is always the repository root — the filled-in files live
there, untracked. Resolve it; if the command fails, stop and report — run the
setup inside the repository:

```bash
ROOT="$(git -C "$PWD" rev-parse --show-toplevel)"
```

Write the two files into `$ROOT`. The local `.handoff`, with `X_RUNNER_ALIAS`
(the alias from step 1) filled in:

```bash
cat > "$ROOT/.handoff" <<'EOF'
X_RUNNER_ALIAS="<alias>"
EOF
```

`handoff.toml` — the runner's configuration; two tables:

```toml
[model]
id = <short id>           # new key; becomes the [model.<key>] table key
model = <provider model id>
base_url = <provider API endpoint>
name = <display name>
env_key = <env var in the remote ~/.env>
# Any other key from the official documentation may be added, e.g.
# context_window, api_backend, supports_reasoning_effort.

[docker]
base_image = <base image>
```

`handoff.py` reads both at run time: the Grok configuration is generated on the
spot and `--model` is passed explicitly, so the runner never depends on Grok
resolving a default model. The `Custom Models` and `Config Reference` pages of
the Grok Build user guide installed with Grok (`user-guide/11-custom-models.md`,
`user-guide/26-config-reference.md`, under `~/.grok/docs/`) document the
`[model]` keys.

Keep both files out of git — if the repository ignores neither, add them to
`.gitignore` or `.git/info/exclude`.

### 5. Sync the scripts and build the image

```bash
"${SKILL_DIR}/scripts/sync.py" "$ROOT"
```

The sync reads `$ROOT/.handoff` and `$ROOT/handoff.toml` (it refuses placeholder
values and requires the `[docker]` `base_image`), streams the scripts and
handoff.toml to the remote with md5 verification, then builds the image on the
remote with that base image.

### 6. Verify the deployment

```bash
ssh -o BatchMode=yes <alias> "docker image inspect 'grok-agent:local'"
```

The image must exist on the runner. On any failure, stop — fix the cause and
re-run.
