---
name: verify
description: >
  Verify that this repository passes its quality gates: no information
  leak, skill paths, skill structure, branching structure, skill metadata,
  skill agency, README consistency, lint, and happy-path inline scripts.
  Pass a skill name to check just that skill. Use before committing, or
  when the user asks to verify the repository or a skill.
argument-hint: "[name]"
metadata:
  short-description: "Verify the repository or one skill against its gates"
---

Checks the repository against the quality gates that every commit on any branch
must pass. With a skill name, the check narrows to that skill. Linting runs a
command; the rest are judgment review. The agent reports what fails and changes
nothing.

## Steps

### 1. Resolve the scope

`${SKILL_DIR}` is this skill's directory. Ask git for the root of the work tree
it sits in:

```bash
REPO_ROOT="$(cd "$(git -C "${SKILL_DIR}" rev-parse --show-toplevel)" && pwd -P)"
cd "$REPO_ROOT"
```

Without an argument, the scope is the whole repository: every Markdown file,
every skill in the collection (`skills/`) and every repo-local skill
(`.agents/skills/`).

With a `<name>`, the scope is that one skill, in `skills/` or in the project
skills scope that Grok imports automatically. Check both. If only one exists, it
is the target. If both exist, check both and say so in the report. If neither
exists, report that no skill named `<name>` is in this repository and stop.
Gates 2.1–2.7 then cover the target's files only, gate 2.8 applies only when the
skill is in `skills/`, and gate 2.9 runs the whole-repository or single-target
lint.

### 2. Check the gates

#### 2.1 No information leak

Review the files in scope for machine-specific or private information: absolute
paths with usernames, hostnames, local directory layouts, personal environment
configuration, secrets. Carry no such detail anywhere; use generic paths and
placeholders (for example `~/.grok/skills`, `<session-id>`) so everything works
on any machine and for any reader.

#### 2.2 Skill paths

Check that every skill in scope references its own files — scripts, assets,
configs — with `${SKILL_DIR}` (e.g. `${SKILL_DIR}/assets/markdownlint.json`),
never with absolute paths or `~/.grok/skills/<name>/…`.

#### 2.3 Skill structure

For every skill in scope, the body must follow this order:

1. **Overview** — Required; the opening paragraph, with no heading, describing
   the process at a glance. It does not explain details covered by `## Steps`.
2. **`## Preconditions`** — Optional; the conditions required before the agent
   starts. Present only when the agent needs any.
3. **`## Steps`** — Required; the instruction sequence.

No other sections are allowed. The body is a prompt for the agent, not
documentation.

#### 2.4 Branching structure

When a skill's steps branch — by detected mode, by argument, by platform — the
branches must be declared in the overview and expressed as `#### If [<LABEL>]`
subsections under the branching step, one subsection per branch. Use the same
labels throughout the skill, keep the set of labels identical in every
branching step unless a branch genuinely does not apply, and state in shared
prose when a step applies in all modes. Branching must never appear as inline
marker bullets.

#### 2.5 Skill metadata

For every skill in scope, check the frontmatter:

- `name` — matches the skill directory name.
- `description` — states the task and when it should be used. It names no other
  skills, states no exclusions, and names no flags.
- `argument-hint` — follows CLI conventions for optionality: angle brackets
  `<...>` for required arguments, square brackets `[...]` for optional ones,
  flags before positional arguments. Example: `"[--fix] <file>"`. Omitted when
  the skill takes no arguments.
- `metadata.short-description` — the one-line summary shown in skill listings.

The fields must be mutually consistent and must be updated together when the
skill changes.

#### 2.6 Skill agency

Review every skill in scope for wording that gives it agency. The skill is an
instruction set; the agent performs its steps. Write actions, decisions, and
needs as instructions for the agent, or attribute them to the agent. Flag
phrases that attribute any of them to the skill, such as "the skill asks", "the
skill reports", "the skill installs", or "the skill needs".

#### 2.7 Happy-path scripts

Every fenced script block in a skill in scope expresses intent: the happy path
of the operation, nothing more. No error handling, no failure branches, no
defensive fallbacks inside the script body.

When safeguarding is needed — existing destinations, unreadable inputs, partial
failures, destructive operations — the skill describes it in prose or puts it in
a dedicated script under `${SKILL_DIR}/scripts/` (referenced from the skill).
The inline script is never the place for it.

#### 2.8 README lists skills

Check this only for skills in `skills/`. Each has a bullet in `README.md`,
consistent with the skill's description in its SKILL.md frontmatter — same
purpose, same capabilities, same restrictions. The README bullet and the
frontmatter must be updated together whenever a skill changes. Repo-local skills
have no such requirement.

#### 2.9 Lint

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

It must pass with 0 issues. Record the findings; do not fix them.
