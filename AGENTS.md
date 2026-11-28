# 7fstack

Skills for coding harnesses — reusable instructions and workflows that
teach AI coding agents how to perform tasks — tested on Grok Build,
SpaceXAI's agentic coding tool.

## Quality gates

Perform these validations before committing onto the branch. All of the
following must hold in every commit on any branch of this repository.

### 1. No information leak

Docs, skills, and scripts carry no machine-specific or private
information: no absolute paths with usernames, hostnames, local directory
layouts, personal environment configuration, or secrets. Use generic paths
and placeholders (e.g. `~/.grok/skills`, `<session-id>`) so everything
works on any machine and for any reader.

### 2. Skill paths

Skills in this repository must reference their own files — scripts,
assets, configs — with `${SKILL_DIR}` (e.g.
`${SKILL_DIR}/assets/markdownlint.json`), never with absolute paths or
`~/.grok/skills/<name>/…`.

### 3. Skill structure

Every skill's body consists of, in order:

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

### 4. Skill metadata

Every skill's SKILL.md frontmatter carries:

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

Keep these fields mutually consistent and update them together when the
skill changes.

### 5. Lint

Markdown files pass `scripts/lint.sh`, which runs markdownlint-cli2 with
the bundled markdown-style config (`skills/markdown-style/assets/markdownlint.json`):

```bash
scripts/lint.sh
```

### 6. README lists skills

Every skill in `skills/` has a bullet in README.md, and each bullet is
consistent with the skill's description in its SKILL.md frontmatter —
same purpose, same capabilities, same restrictions. Update the README
bullet and the frontmatter together whenever a skill changes.
