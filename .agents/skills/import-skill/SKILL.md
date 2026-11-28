---
name: import-skill
description: >
  Copy a skill from the Grok home skills directory (`~/.grok/skills`)
  into this repository's `skills/` directory. Use when the user says
  "import-skill <name>", "/import-skill <name>", or asks to bring a skill
  from their Grok home directory into this repository.
argument-hint: "<name>"
metadata:
  short-description: "Copy a skill from Grok home into this repository"
---

Brings a skill from Grok home into this repository by copying it. Each
copy is a snapshot — later edits in Grok home are not reflected until
the next import.

## Steps

### 1. Resolve the paths

The user passes the skill name. `${SKILL_DIR}` is this skill's
directory (`<repo>/.agents/skills/<name>`), so the repository root is
three levels up from it. Set `NAME` to that argument, then:

```bash
REPO_ROOT="$(cd "${SKILL_DIR}/../../.." && pwd -P)"
GROK_HOME_DIR="${GROK_HOME:-$HOME/.grok}"
SRC="$GROK_HOME_DIR/skills/$NAME"
DEST="$REPO_ROOT/skills/$NAME"
```

### 2. Check the source

If `$SRC/SKILL.md` does not exist, stop and say so. List the skills
available in Grok home with `ls "$GROK_HOME_DIR/skills"` so the user can
pick one.

### 3. Check the destination

Compare the resolved source and destination before changing anything:

```bash
SRC_REAL="$(cd "$SRC" && pwd -P)"
DEST_REAL=""
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  DEST_REAL="$(cd "$DEST" 2>/dev/null && pwd -P)"
fi
```

If `DEST_REAL` equals `SRC_REAL`, stop and report that the skill is
already tracked in this repository — nothing to copy. This protects the
common case where `$SRC` is a symlink into this repository and the
requested copy would otherwise delete the tracked source.

If `$DEST` exists and the directories differ, show the user what `$DEST`
contains, say it will be replaced by a fresh copy of `$SRC`, and ask for
confirmation. Do not overwrite without an answer.

### 4. Copy the skill

```bash
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  rm -rf "$DEST"   # only after the user approved replacing it in step 3
fi
cp -R "$SRC" "$DEST"
```

This copies the whole skill directory, including `assets/`, `scripts/`,
and any other files — a skill may reference its own files via
`${SKILL_DIR}`.

### 5. Verify

Compare the copy against its source:

```bash
diff -r "$SRC" "$DEST"
```

## Report

- The skill name and its origin.
- The diff result.
