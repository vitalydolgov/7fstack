---
name: markdown-style
description: >
  Check a Markdown document for common style and consistency problems.
  Reports findings with line numbers and applies safe fixes on request.
  Use when the user asks to check, lint, or review Markdown ("check this
  markdown", "lint my md", "markdown style"), or runs /markdown-style.
argument-hint: "[--fix] <file>"
metadata:
  short-description: "Check a Markdown document for style and consistency"
---

Two layers of review: mechanical checks from markdownlint-cli2 against
the bundled config, then judgment review of what the linter cannot see.
Findings are reported with line numbers; fixes are applied only when
the user asks.

## Steps

1. **Resolve the file.** Use the file the user named. If none was named,
   ask which file or glob to check.

2. **Run markdownlint-cli2** via `npx` (nothing is installed globally). The
   bundled config encodes the checks and their tuning — reference it,
   don't restate it:

   ```bash
   npx --yes markdownlint-cli2 --config ${SKILL_DIR}/assets/markdownlint.json "<file>"
   ```

   - Use `--fix` when the user asks for fixes, or to apply safe corrections
     after reporting. Review the diff afterward (`git diff -- <file>` if
     the repo tracks the file, otherwise re-read it) — `--fix` rewrites the
     file in place.
   - First `npx` invocation may take a few seconds while the package downloads.
   - If `npx` fails with a network or registry error, say so and fall back
     to the judgment-only review in step 3, listing which mechanical checks
     were skipped.
   - A project-level `.markdownlint.json` or `.markdownlint-cli2.*` in the
     repo wins over the bundled config when the user wants the project's
     own rules enforced — ask before overriding a project config.
   - The bundled config at `${SKILL_DIR}/assets/markdownlint.json` is the
     single source of truth for the enforced rules and tuning; change the
     tuning there, not in this skill.

3. **Review for what the linter cannot judge.** Read the file and flag,
   with line numbers:

   - Vague link text such as "click here" or bare URLs as link text.
   - Inconsistent heading casing (sentence case vs title case used
     inconsistently).
   - Inconsistent emphasis style (`*italic*` vs `_italic_`) or bold/italic
     used for logic rather than emphasis.
   - Inconsistent terminology or naming for the same thing across the
     document.
   - Code spans used where prose belongs, or technical terms like file
     names and commands written without backticks.
   - Images with missing or unhelpful alt text.
   - List style drift the linter allows but the document doesn't intend
     (e.g. mixed ordered/unordered for parallel items).

4. **Report.** Output `file:line: rule — message` per finding, then a
   short summary (total findings, how many are auto-fixable). Group
   judgment findings separately as "Review". If the file is clean, say so.

5. **Fix only when asked.** When the user asks for fixes: run with
   `--fix`, apply judgment fixes by editing, and re-run the linter to
   confirm zero remaining mechanical findings. Never rewrite prose the
   user didn't ask you to change.
