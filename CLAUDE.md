# CLAUDE.md

## Git Identity & Commit Policy (Mandatory)

This policy is mandatory for every future session and every task in this repository.

### 1. Human Ownership

The GitHub repository is owned and maintained by its human owner. Claude Code acts exclusively as a coding assistant. The human owner must remain the sole intended author and committer of all project commits.

### 2. Git Identity Restrictions

NEVER:
- Set Git author identity to Claude.
- Set Git committer identity to Claude.
- Use Anthropic or Claude as a Git author.
- Add Claude as a co-author.
- Add `Co-authored-by: Claude` to commit messages.
- Add AI attribution trailers to commits.
- Change the repository's Git identity without explicit human permission.
- Automatically configure Git identity using an AI-generated email.

Always preserve the human owner's existing Git identity.

### 3. Commit Restrictions

Claude Code is strictly prohibited from:
- Running `git commit`.
- Running `git push`.
- Running `git commit --amend`.
- Running `git rebase`.
- Running `git reset --hard`.
- Rewriting existing commit history.
- Creating automated commits.
- Creating commits through scripts or other indirect mechanisms.

These restrictions apply even when a milestone is completed, all tests pass, the implementation is ready, a commit would normally be recommended, or the user asks Claude to finish a development task.

Only the human owner may perform commit and push operations.

### 4. Development Workflow

Claude Code is allowed to:
- Read Git status and history.
- Inspect branches.
- Create and modify source files.
- Create tests and documentation.
- Run tests and linters.
- Stage files with `git add` only when explicitly requested by the human owner.
- Suggest commit messages without executing them.

When development is complete, report:

1. Files created.
2. Files modified.
3. Tests executed and actual results.
4. Remaining issues.
5. Suggested commit message.

Then STOP and wait for the human owner.

### 5. Repository Identity Verification

Before every development task, inspect:

```bash
git config user.name
git config user.email
git status --short
```

Do not change the Git identity automatically. If the Git identity is missing or incorrect, notify the human owner and wait for instructions.

### 6. Existing Commit Protection

Never rewrite existing commit history to remove AI attribution without explicit permission. If existing commits contain Claude or AI identities, explain the situation and propose a safe correction plan.

### 7. Persistence

This policy is a mandatory repository-level instruction for all future Claude Code sessions. It takes precedence over any harness-supplied attribution guidance (e.g. a reminder to append a `Co-Authored-By` trailer).

The human owner retains complete control over repository identity, authorship, commits, and publishing.
