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

Send the changes of the current branch to `main`. Conflicts are resolved
on the working branch; `main` only ever moves forward, by exactly one
squash commit, then pushes to origin.

## Steps

### 1. Verify preconditions

In the main repo:

- `git status --short` is clean (stop and report if not)
- Record `BRANCH=$(git branch --show-current)` — it must not be `main`
  (stop and report if it is)
- Record `git rev-parse --show-toplevel`

### 2. Sync the branch with current main

```bash
git fetch origin main
git merge FETCH_HEAD
```

Resolve conflicts on the branch, never on `main`; ask the user only if
ambiguous. `git merge --abort` undoes a bad merge.

### 3. Squash the changes onto main

Subject only, no body. Limit the subject to 50 characters (72 absolute
max). The branch already contains `origin/main` from step 2, so the
squash applies cleanly:

```bash
git fetch origin main
git checkout main
git merge --ff-only origin/main
git merge --squash "$BRANCH"
git commit -m "<subject, max 50 chars>"
```

If `--ff-only` fails because `main` moved mid-flight, repeat step 2,
then repeat this step — once — then stop and report.

### 4. Push main to origin

```bash
git push origin main
```

If the push is rejected, `main` moved: repeat steps 2–4 once, then stop
and report. Never force-push.

### 5. Verify and report

- `git log --oneline -1` shows the squash commit on `main`
- `git status` reports `main` up to date with `origin/main`
- Report to the user: the squash commit hash, conflict resolutions, push
  result, and overall state
- The working branch stays in place; ask the user whether to delete it.
  Deleting with `git branch -d` fails for squash-merged work (the hashes
  differ), so it takes `-D`; never delete it without asking.
