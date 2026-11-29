---
name: install
description: >
  Copy this repository's `skills/` collection into the Grok home skills
  directory (`~/.grok/skills`). Use when the user says "/install",
  "install the skills", or asks to install this repository's skills into
  their Grok home directory.
metadata:
  short-description: "Copy this repository's skills into Grok home"
---

Installs this repository's skills collection into Grok home by copying each
skill. Each copy is a snapshot — later edits in the repository are not reflected
until the next install.

## Steps

### 1. Resolve the paths

`${SKILL_DIR}` is this skill's directory. Ask git for the root of the work tree
it sits in.

```bash
REPO_ROOT="$(cd "$(git -C "${SKILL_DIR}" rev-parse --show-toplevel)" && pwd -P)"
GROK_HOME_DIR="${GROK_HOME:-$HOME/.grok}"
```

`NAMES` is every directory in `$REPO_ROOT/skills` that contains a `SKILL.md` —
the repo-local skills are deliberately excluded. Report the list before copying.

### 2. Check the sources

For each name in `NAMES`, set `SRC="$REPO_ROOT/skills/$NAME"`. Every entry comes
from the enumeration above, so `$SRC/SKILL.md` exists; if one is missing anyway,
skip it and say so.

### 3. Check the destinations

For each name, set `DEST="$GROK_HOME_DIR/skills/$NAME"` and compare the resolved
source and destination:

When `$DEST` exists, resolve both:

```bash
SRC_REAL="$(cd "$SRC" && pwd -P)"
DEST_REAL="$(cd "$DEST" && pwd -P)"
```

When `$DEST` does not exist, skip this block — that is the normal first-time
case and no confirmation is needed. When it does:

- If `DEST_REAL` equals `SRC_REAL`:

  - If `$DEST` is a symlink, removing it unlinks the link only, never its
    target. Tell the user the destination is a symlink to the source and ask
    whether to replace the link with a copied snapshot of `$SRC`; proceed only
    on confirmation.
  - If `$DEST` is a real directory, skip it and report that source and
    destination are the same directory on disk — there is nothing to copy.

- If `$DEST` exists (for example as a copy or a symlink) and the directories
  differ, show the user what `$DEST` is, say it will be replaced by a fresh copy
  of `$SRC`, and ask for confirmation. Do not overwrite without an answer.
  Collect every skill that needs a decision and ask the user once, listing them
  all.

### 4. Copy each skill

For each skill, in order:

- Prune the skill source — `__pycache__` directories and `*.py[cod]` files
  (gitignored build artifacts), so the installed copy matches the source
  exactly:

  ```bash
  find "$SRC" -depth -type d -name '__pycache__' -exec rm -rf {} +
  find "$SRC" -type f -name '*.py[cod]' -delete
  ```

- Prepare the destination — create `~/.grok/skills`, then, only if it exists
  (step 3) and the user approved replacing it, remove `$DEST` (`rm -rf` unlinks
  a symlink without touching its target):

  ```bash
  mkdir -p "$GROK_HOME_DIR/skills"
  rm -rf "$DEST"
  ```

  When `$DEST` does not exist, skip the `rm -rf` and run only the `mkdir -p`.

- Copy the skill — `cp -R` the whole directory, including `assets/`, `scripts/`,
  and any other files; a skill may reference its own files via `${SKILL_DIR}`:

  ```bash
  cp -R "$SRC" "$DEST"
  ```

### 5. Verify

Compare each copy against its source:

```bash
diff -r "$SRC" "$DEST"
```

## Report

- One status line per skill.
- A count of installed skills at the end.
