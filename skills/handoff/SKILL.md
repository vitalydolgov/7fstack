---
name: handoff
description: >
  Hand a coding task to an isolated worker and send the result to the
  current branch. Local by default; remote via SSH only when the user
  explicitly asks. Use when the user says "handoff", "/handoff <task>",
  "handoff remote", "/handoff remote <task>", or asks to run a task on
  the remote machine.
argument-hint: "<task>"
metadata:
  short-description: "Delegate a task to an isolated worker and send the result to the current branch"
---

The worker runs **locally by default**; pick the remote variant only
when the user explicitly asks to run on the remote machine (e.g.
"handoff remote"). An unqualified "handoff" means local. The steps
below are shared; where a step needs a different invocation, the local
and remote variants are shown inline. The main agent owns integration;
the worker never merges into main by itself. The worker pushes the
branch when it finishes, so origin is the source of truth on completion.

## Steps

### 1. Write the brief

The worker sees only the brief, not this conversation.

1. Take the user's request and rephrase it as needed; it does not need to be
   verbatim.

2. Gather context from the running conversation, not just the codebase:
   decisions made, constraints, rejected approaches, relevant paths,
   commands, and the goal behind the task. Explore the codebase as needed.

3. Write the brief to `/tmp/$WORKTREE/handoff-brief.md`. Restate what the
   conversation established; the worker cannot ask follow-ups.

```bash
ROOT=$(git rev-parse --show-toplevel) || { echo "not a git repository" >&2; exit 1; }
WORKTREE=$(basename "$ROOT")
mkdir -p "/tmp/$WORKTREE"
```

### 2. Prepare the working branch

Get onto the working branch and sync it with origin.

1. Get the worktree name and the current branch.

```bash
ROOT=$(git rev-parse --show-toplevel) || { echo "not a git repository" >&2; exit 1; }
WORKTREE=$(basename "$ROOT")
BRANCH=$(git branch --show-current)
```

2. Check the tree is clean.

```bash
git status --porcelain
```

If it is not, warn the user that the worker sees only pushed state; proceed
only if they confirm or the changes are irrelevant to the task.

3. Switch to a working branch.

If HEAD is detached, or the current branch is `main`, switch to a new
branch derived from `WORKTREE` (`git checkout -b "$WORKTREE"`). If
`WORKTREE` starts with a date in `YYYY-MM-DD` form, don't derive the
branch name silently; ask the user and act on their answer. If that
question goes unanswered, use the worktree name.

Otherwise stay on the current branch. This branch is pushed in this section
and fast-forwarded in the final section.

4. Fetch origin. If the branch exists there and local is behind, fast-forward;
stop if diverged.

```bash
BRANCH=$(git branch --show-current)
if git fetch origin "$BRANCH" 2>/dev/null; then
  REMOTE_SHA=$(git rev-parse FETCH_HEAD 2>/dev/null || true)
else
  REMOTE_SHA=""
fi
LOCAL=$(git rev-parse HEAD)
if [ -n "$REMOTE_SHA" ] && [ "$LOCAL" != "$REMOTE_SHA" ]; then
  if git merge-base --is-ancestor HEAD "$REMOTE_SHA"; then
    git merge --ff-only "$REMOTE_SHA"
  elif ! git merge-base --is-ancestor "$REMOTE_SHA" HEAD; then
    echo "local and origin/$BRANCH diverged; stop and reconcile manually" >&2
    exit 1
  fi
fi
```

5. Push the branch to origin.

```bash
git push origin "$(git branch --show-current)"
```

### 3. Handoff

**Local (default):** spawn a subagent with `spawn_subagent`.

- `subagent_type: "programmer"` — the user-level autonomous programmer agent.
- `isolation: "worktree"` (a Grok-managed worktree, isolated from this
  checkout; it starts from committed state)
- `background: true`
- If the user passes `--model=<slug>`, pass it as an explicit `model` argument
  (it overrides the agent's model).
- If the `programmer` agent is not discovered (verify via `grok inspect` or
  `/config-agents` after a restart; if missing, fall back to the default
  `general-purpose` type and rely on the standing instruction below).
- The prompt is the brief file's contents, plus the standing instruction:

  > Work in your worktree. Implement the task. Then commit ALL changes with a
  > clear commit message, push the branch, and report the commit hash and a
  > short summary of what you did.

**Remote:** check the runner alias, then send the SSH command.

```bash
[[ -v X_RUNNER_ALIAS ]] || { echo "X_RUNNER_ALIAS is not set" >&2; exit 1; }

REPO_URL=$(git remote get-url origin)
BRANCH=$(git branch --show-current)
WORKTREE=$(basename "$(git rev-parse --show-toplevel)")
ssh -o ConnectTimeout=20 "$X_RUNNER_ALIAS" \
  "set -a; . ~/.env || exit 1; set +a;
   exec python3 ~/handoff/handoff.py --repo '$REPO_URL' --branch '$BRANCH'" \
  < "/tmp/$WORKTREE/handoff-brief.md"
```

### 4. Bring the changes

1. Wait for the worker to finish. Locally, use `get_command_or_subagent_output`
and do not integrate until it reports done. If it failed or left uncommitted
changes, stop and report; do not integrate partial work. Proceed only if the
branch was pushed.

2. Fetch origin and fast-forward local onto the worker's commit.

```bash
BRANCH=$(git branch --show-current)
git fetch origin "$BRANCH"
git merge --ff-only FETCH_HEAD
```

If `--ff-only` fails, stop and report. Do not create a merge commit.

3. Report to the user what the worker implemented, the commit local is now on
(`git rev-parse --short HEAD`), and that nothing else was pushed.
