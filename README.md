# 7fstack

Skills for coding harnesses — reusable instructions and workflows that teach
AI coding agents how to perform tasks. The skills are tested on Grok Build,
SpaceXAI's agentic coding tool.

## Skills

- **handoff** — Hand a coding task to an isolated worker and send the
  result to the current branch. Local by default; remote via SSH only
  when the user explicitly asks.
- **handoff-setup** — Set up a remote machine as an isolated agent
  runner: create the agent user over SSH, sync the runner scripts and
  a filled-in configuration over SSH, and build the container image on
  the remote.
- **ship** — Send the changes of the current branch to `main`: sync it
  with current `main`, resolve conflicts on the branch, squash the
  changes into one commit on `main`, and push to origin.
- **markdown-style** — Check a Markdown document for style and consistency
  problems, and rewrap its prose to the standard width. Reports findings
  with line numbers and applies safe fixes on request.
- **merge-pr** — Squash-merge a GitHub pull request into its base branch:
  read the PR, check it is open and mergeable, merge with the squash
  method, and verify.

## Repo-local skills

These repo-local skills are available only while working in this
repository:

- **`/install`** — copies every skill in `skills/` into the Grok home
  skills directory (`~/.grok/skills`). Run it after cloning to use the
  collection; the copies are snapshots, so re-run it after the
  collection changes. The repo-local skills themselves are not
  installed.
- **`/import-skill <name>`** — copies a skill from the Grok home skills
  directory into `skills/` to bring it under version control.
- **`/verify [name]`** — checks the repository against its quality
  gates, or one skill when given its name: information leaks, skill
  paths, skill structure, skill metadata, lint, and README consistency.
  Run it before committing.
