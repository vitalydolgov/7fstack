---
name: verify
description: >
  Verify that this repository passes its quality gates: no information
  leak, skill paths, skill structure, skill metadata, lint, and README
  consistency. Pass a skill name to check just that skill. Use before
  committing, or when the user asks to verify the repository or a
  skill.
argument-hint: "[name]"
metadata:
  short-description: "Verify the repository or one skill against its gates"
---

Checks the repository against the quality gates that every commit on
any branch must pass. With a skill name, the check narrows to that
skill. The lint gate runs a command; the rest are judgment review. The
skill reports what fails and changes nothing.

## Steps

### 1. Resolve the scope

`${SKILL_DIR}` is this skill's directory. Ask git for the root of the
work tree it sits in:

```bash
REPO_ROOT="$(cd "$(git -C "${SKILL_DIR}" rev-parse --show-toplevel)" && pwd -P)"
cd "$REPO_ROOT"
```

Without an argument, the scope is the whole repository: every
Markdown file, every skill in the collection (`skills/`) and every
repo-local skill (`.agents/skills/`).

With a `<name>`, the scope is that one skill, in `skills/` or in the
project skills scope that Grok imports automatically. Check both. If
only one exists, it is the target. If both exist, check both and say
so in the report. If neither exists, report that no skill named
`<name>` is in this repository and stop. Steps 3–6 then cover the
target's files only, and step 7 applies only when the skill is in
`skills/`.

### 2. Lint

Whole repository:

```bash
"${SKILL_DIR}/scripts/lint.sh"
```

A single skill:

```bash
npx --yes markdownlint-cli2 \
  --config "$REPO_ROOT/skills/markdown-style/assets/markdownlint.json" \
  "<target>/SKILL.md"
```

It must pass with 0 issues. Record the findings; the skill does not
fix them.

### 3. No information leak

Review the files in scope for machine-specific or private information:
absolute paths with usernames, hostnames, local directory layouts,
personal environment configuration, secrets. Carry no such detail
anywhere; use generic paths and placeholders (for example
`~/.grok/skills`, `<session-id>`) so everything works on any machine
and for any reader.

### 4. Skill paths

Check that every skill in scope references its own files — scripts,
assets, configs — with `${SKILL_DIR}` (e.g.
`${SKILL_DIR}/assets/markdownlint.json`), never with absolute paths or
`~/.grok/skills/<name>/…`.

### 5. Skill structure

For every skill in scope, check that the body consists of, in order:

- **Overview** — the opening paragraph: how the skill works, the
  process at a glance. No details that `## Steps` explains, for example
  paths.
- **`## Steps`** — the instruction sequence in order.
- **`## Report`** — what the skill reports to the user when the work is
  done.
- **`## Questions`** — the questions the skill asks the user; optional,
  present only when the skill needs any.

These are the only sections; the body is a prompt for the agent, not
documentation.

### 6. Skill metadata

For every skill in scope, check the frontmatter:

- `name` — matches the skill directory name.
- `description` — states what the skill does and when it should be
  used. It names no other skills, states no exclusions, and names no
  flags.
- `argument-hint` — follows CLI conventions for optionality: angle
  brackets `<...>` for required arguments, square brackets `[...]` for
  optional ones, flags before positional arguments. Example:
  `"[--fix] <file>"`. Omitted when the skill takes no arguments.
- `metadata.short-description` — the one-line summary shown in skill
  listings.

The fields must be mutually consistent and must be updated together
when the skill changes.

### 7. README lists skills

Check this only for skills in `skills/`. Each has a bullet in
`README.md`, consistent with the skill's description in its SKILL.md
frontmatter — same purpose, same capabilities, same restrictions. The
README bullet and the frontmatter must be updated together whenever a
skill changes. Repo-local skills have no such requirement.

## Report

- One pass/fail line per gate.
- For each failing gate, the violations with `file:line`.
- Whether the repository is clear to commit, or the named skill passes
  its gates.
