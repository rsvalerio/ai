# Comment Policy

The policy `comment-cleanup` applies and the review skills' guardrail mode follows. Step 2
of the skill copies the section below, from `## Comments` down, into a repository's
contributor docs. Everything else points here rather than restating it.

## Comments

A comment earns its place by saying something the code cannot. Every comment is read, and
paid for in tokens, each time a person or an agent opens the file, so a comment that
restates the code costs more than it returns.

### Keep

- **The non-obvious why**: an invariant the types do not enforce, a security property,
  an ordering or concurrency constraint, why a value is what it is and what breaks if it
  changes.
- **A version floor together with the API that needs it**: `// needs tokio 1.38: JoinSet::spawn_blocking`.
- **A one-line summary on public items**, plus `# Errors`, `# Panics` and `# Safety` sections
  where they apply. `// SAFETY:` on every `unsafe` block.
- **Tooling headers and markers**: generated-file headers, `@generated`, template headers a
  tool writes, lint suppressions with their reason.
- **Instructions in example configs**: the comments that tell a user what to change.
- **A `TODO` that names a tracking task.** A bare `TODO` is either done now or filed.

### Cut

- **History**: "used to", "was considered and rejected", "moved from", "renamed", dated
  "reviewed state" notes. Git log and the PR hold history.
- **Arguments with a reviewer**: "checked rather than assumed", "this is intentional",
  "not a bug". Answer the reviewer in the review thread; if a reader needs the reason, state
  the reason, not the defence.
- **Restatement** of a clear name, signature or the next line: `/// Returns the user id.`
  on `fn user_id()`.
- **Duplicated cross-references**: the same rationale repeated at every call site. Say it
  once, where the constraint lives.
- **Lists that go stale**: callers, tests that cover this, cases handled elsewhere, files
  that also change. Tools find callers; lists rot.
- **User and operator prose**: how to deploy, configure or operate the system. It goes to
  the docs or the book, and a module doc links to it.

### Length

A rationale that is still needed fits in 1–3 lines. If it does not, it becomes a design
note or a decision record under the docs, and the comment is one line that links to it.

### Before writing one

Ask three questions. Would a competent reader of this code miss it? Does it say *why*
rather than *what*? Will it still be true after the next refactor of the code around it?
Write it only if all three are yes.
