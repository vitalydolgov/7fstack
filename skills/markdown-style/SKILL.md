---
name: markdown-style
description: >
  Check a Markdown document for common style and consistency problems
  and rewrap its prose to the standard width. Reports findings with
  line numbers and applies safe fixes on request. Use when the user
  asks to check, lint, or review Markdown ("check this markdown",
  "lint my md", "markdown style"), or runs /markdown-style.
argument-hint: "[--fix] <file>"
metadata:
  short-description: "Check a Markdown document for style and optimal wrapping"
---

Three layers of review: mechanical checks the linter can run, then a prose
rewrap, then a judgment review of what neither can catch.

## Steps

1. **Resolve the file.** Use the file the user named. If none was named, ask
   which file or glob to check.

2. **Run markdownlint-cli2** via `npx` (nothing is installed globally). The
   bundled config encodes the checks and their tuning — reference it, don't
   restate it:

   ```bash
   npx --yes markdownlint-cli2 --config ${SKILL_DIR}/assets/markdownlint.json "<file>"
   ```

   - Review the diff afterward (`git diff -- <file>` if the repo tracks the
     file, otherwise re-read it) — `--fix` rewrites the file in place. The full
     fix flow, including the rewrap, is step 5.
   - First `npx` invocation may take a few seconds while the package downloads.
   - If `npx` fails with a network or registry error, say so and fall back to
     the judgment-only review in step 4, listing which mechanical checks were
     skipped.
   - A project-level `.markdownlint.json` or `.markdownlint-cli2.*` in the repo
     wins over the bundled config when the user wants the project's own rules
     enforced — ask before overriding a project config.
   - The bundled config at `${SKILL_DIR}/assets/markdownlint.json` is the single
     source of truth for the enforced rules and tuning; change the tuning there,
     not in this skill.

3. **Check the wrapping** with **mdformat** via `uvx` (nothing is installed
   globally; `mdformat-frontmatter` keeps the front-matter block intact,
   `--number` keeps sequential ordered-list numbering):

   ```bash
   uvx --with mdformat-frontmatter --from mdformat mdformat \
       --wrap 80 --number --check "<file>"
   ```

   - Exit 0: prose is wrapped to 80 columns. Exit 1: paragraphs exceed the width
     or wrap prematurely — report it as `file: paragraphs not wrapped to 80`.
     mdformat reports at file level, not line level.
   - If `uvx` fails with a network or registry error, say so and skip the wrap
     check, listing it among the skipped mechanical checks.
   - The width is 80, matching MD013 in the bundled config; change both
     together.
   - mdformat normalizes prose fill, list continuation indentation, and
     ordered-list markers; code fences and tables are left alone.

4. **Review for what the linter cannot judge.** Read the file and flag, with
   line numbers:

   - Vague link text such as "click here" or bare URLs as link text.
   - Inconsistent heading casing (sentence case vs title case used
     inconsistently).
   - Inconsistent emphasis style (`*italic*` vs `_italic_`) or bold/italic used
     for logic rather than emphasis.
   - Inconsistent terminology or naming for the same thing across the document.
   - Code spans used where prose belongs, or technical terms like file names and
     commands written without backticks.
   - Images with missing or unhelpful alt text.
   - List style drift the linter allows but the document doesn't intend (e.g.
     mixed ordered/unordered for parallel items).

5. **Fix only when asked.** When the user asks for fixes, apply the mechanical
   fixes — `markdownlint-cli2` with `--fix`, then mdformat without `--check`:

   ```bash
   npx --yes markdownlint-cli2 --config ${SKILL_DIR}/assets/markdownlint.json \
       --fix "<file>"
   uvx --with mdformat-frontmatter --from mdformat mdformat \
       --wrap 80 --number "<file>"
   ```

   Then apply judgment fixes by editing, and re-run both checks to confirm zero
   remaining findings. Review the diff afterward (`git diff -- <file>` if the
   repo tracks the file, otherwise re-read it) — the rewrap hunks are
   mechanical; list indentation and emphasis changes are worth a skim. Never
   rewrite prose the user didn't ask you to change.

## Report

- `file:line: rule — message` for each markup finding.
- Wrap check result: clean, or "paragraphs not wrapped to 80".
- A summary line: total findings, and how many are auto-fixable.
- Judgment findings grouped separately as "Review".
