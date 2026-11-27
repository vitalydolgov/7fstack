# 7fstack

Skills for coding harnesses — reusable instructions and workflows that teach
AI coding agents how to perform tasks. The skills are tested on Grok Build,
SpaceXAI's agentic coding tool.

## Skills

- **handoff** — Hand a coding task to an isolated worker and send the
  result to the current branch. Local by default; remote via SSH only
  when the user explicitly asks.
- **ship** — Send the changes of the current branch to `main`: sync it
  with current `main`, resolve conflicts on the branch, squash the
  changes into one commit on `main`, and push to origin.
- **markdown-style** — Check a Markdown document for style and consistency
  problems. Reports findings with line numbers and applies safe fixes on
  request.
