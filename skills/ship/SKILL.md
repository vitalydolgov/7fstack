---
name: ship
description: >
  Send the changes of the current branch to main: sync it with current
  main, resolve conflicts on the branch, squash the changes into one
  commit on main, and push main to origin. Use when the user says "ship",
  "ship it", "ship the changes", or runs /ship.
metadata:
  short-description: "Send the current branch's changes to main and push"
---

Syncs the current branch with `main`, advances `main` by exactly one squash
commit, and pushes it to origin. Two modes of operation apply, chosen by what
the current directory is: a **standalone clone** — a full copy of
the repository with its own `.git` directory — or a **git worktree** — a
linked worktree whose `.git` is a file pointing into the main checkout. Step 1
detects which one it is; the steps that differ carry an `#### If [CLONE]` and
an `#### If [WORKTREE]` subsection, and only the matching one applies.

## Steps

### 1. Detect the mode

Record `TOP=$(git rev-parse --show-toplevel)`. When `$TOP/.git` is a file, this
is a git worktree; when it is a directory, this is a standalone clone:

```bash
if [ -f "$TOP/.git" ]; then MODE=WORKTREE; else MODE=CLONE; fi
```

#### If [CLONE]

All steps below run in this clone; it owns `main` locally.

#### If [WORKTREE]

Refs are shared with this worktree, but `main` cannot be checked out here, so
steps 4–6 run in the main checkout instead.

### 2. Verify preconditions

In the current repository:

- `git status --short` is clean (stop and report if not)
- Record `BRANCH=$(git branch --show-current)` — it must not be `main` (stop and
  report if it is)

### 3. Sync the branch with current main

Same in both modes — run in the current directory:

```bash
git fetch origin main
git merge FETCH_HEAD
```

Resolve conflicts on the branch, never on `main`; ask the user only if
ambiguous. `git merge --abort` undoes a bad merge.

### 4. Squash the changes onto main

Subject only, no body. Limit the subject to 50 characters (72 absolute max). The
branch already contains `origin/main` from step 3, so the squash applies
cleanly. If `--ff-only` fails because `main` moved mid-flight, repeat step 3,
then repeat this step — once — then stop and report.

#### If [CLONE]

`main` is checked out in this clone:

```bash
git fetch origin main
git checkout main
git merge --ff-only origin/main
git merge --squash "$BRANCH"
git commit -m "<subject, max 50 chars>"
```

#### If [WORKTREE]

Record the main checkout where `main` lives:
`MAIN_REPO=$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")`.
`main` is checked out there, not here; the branch ref is shared, so squash
there:

```bash
git -C "$MAIN_REPO" fetch origin main
git -C "$MAIN_REPO" merge --ff-only origin/main
git -C "$MAIN_REPO" merge --squash "$BRANCH"
git -C "$MAIN_REPO" commit -m "<subject, max 50 chars>"
```

### 5. Push main to origin

If the push is rejected, `main` moved: repeat steps 3–5 once, then stop and
report. Never force-push.

#### If [CLONE]

Run in this clone:

```bash
git push origin main
```

#### If [WORKTREE]

Run in the main checkout:

```bash
git -C "$MAIN_REPO" push origin main
```

### 6. Verify

#### If [CLONE]

In this clone: `git log --oneline -1` shows the squash commit on `main`, and
`git status` reports `main` up to date with `origin/main`.

#### If [WORKTREE]

In `$MAIN_REPO`: `git -C "$MAIN_REPO" log --oneline -1` shows the squash commit
on `main`, and `git -C "$MAIN_REPO" status` reports `main` up to date with
`origin/main`.

### 7. Working branch

Same in both modes. Leave the working branch in place unless the user asks to
delete it. `git branch -d` fails for squash-merged work (the hashes differ), so
it takes `-D`; never delete it without confirmation.

#### If [CLONE]

Nothing extra — the clone keeps the branch as is.

#### If [WORKTREE]

Run any branch deletion in `$MAIN_REPO`, where the branch ref is managed.
