---
name: merge-pr
description: >
  Squash-merge a GitHub pull request into its base branch: read the PR,
  check it is open and mergeable, merge with the squash method, and
  verify. Use when the user says "merge PR", "merge-pr #123",
  "/merge-pr", or asks to merge a pull request.
argument-hint: "[pr-number]"
metadata:
  short-description: "Squash-merge a GitHub PR after checking it is ready"
---

Squash-merges a pull request on GitHub into its base branch. The squash method
collapses all PR commits into one commit on the base branch — no merge commit is
created. Read the PR first, refuse to merge unless it is open and mergeable,
then merge and verify.

## Steps

### 1. Identify the PR

- If the user gave a number, use it: `PR=<number>`.
- Otherwise, find the PR for the current branch:
  - `BRANCH=$(git branch --show-current)`
  - `REPO=$(git remote get-url origin)` — parse `owner` and `repo` from the
    remote URL (handles both `git@github.com:owner/repo.git` and
    `https://github.com/owner/repo.git`).
  - Search: `search_pull_requests` with query `head:<owner>:<BRANCH> is:open`,
    scoped to `owner`/`repo`. Take the first result's `number`.

### 2. Read the PR

Call `pull_request_read` with `method: "get"` to get the PR's `state`,
`mergeable_state`, `head.sha`, `base.ref`, `title`, and `merged` fields.

- If `state` is not `open` or `merged` is true — stop and report.
- If `mergeable_state` is not `clean` — stop and report what it is
  (e.g. `dirty` means conflicts).

### 3. Squash-merge

Call `merge_pull_request` with:

- `owner`, `repo`, `pullNumber: PR`
- `merge_method: "squash"`
- `commit_title`: the PR title as the subject, no body — limit to 50
  characters (72 absolute max)
- `expectedHeadSha`: the `head.sha` from step 2 — GitHub rejects the merge
  if the head moved since you read it

If the call fails because the head SHA changed, re-read the PR (step 2) and
retry once.

### 4. Verify

Call `pull_request_read` with `method: "get"` again:

- `merged` is `true`
- `merged_at` is set

Report the merged PR number, title, and the squash commit SHA on the base
branch.
