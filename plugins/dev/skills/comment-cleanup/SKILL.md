---
name: comment-cleanup
description: Measures how much of a repository is comments, per file and per directory with Rust split into //, /// and //!, adopts a comment policy that keeps the non-obvious why and cuts history, restatement, reviewer arguments and lists that go stale, cleans the comments in manifests, scripts, CI workflows and tool configs directly on a branch (comments only, proven by a diff check), and files one backlog task per ~2k comment lines of source for the review waves to work through. Never commits or pushes. Use when a codebase is heavy with comments, when agent-written comments have piled up after review waves, or when the user asks to measure, trim or set a policy for code comments.
allowed-tools: Read Edit Write Grep Glob Agent Bash(git status:*) Bash(git rev-parse:*) Bash(git ls-files:*) Bash(git diff:*) Bash(git show:*) Bash(git switch:*) Bash(git restore:*) Bash(git symbolic-ref:*) Bash(python3:*) Bash(bash -n:*) Bash(ops --version) Bash(ops verify) Bash(ops backlog:*) Bash(make:*)
license: Apache-2.0
---

# Task

Bring a repository's comments down to what the code cannot say, in one command: measure,
adopt a policy, clean configuration, scripts and CI directly, and file the source code as
backlog tasks for `code-review-triage` and `code-review-run-waves`.

Every step points to [the policy](references/policy.md) instead of repeating it.
`scripts/comments.py` does the counting, the grouping and the diff check, so the model
reads numbers, not files. Below, `$CC` is `python3 <this skill's directory>/scripts/comments.py`,
run from the repository root.

## Invocation

| Argument | Steps |
|----------|-------|
| *(none)* | 1, 2, 5: measure, offer the policy, report |
| `--measure-only` | 1 and 5. Read-only, no policy offer |
| `--apply-configs` | Adds step 3: edit comments in manifests, scripts, workflows and configs |
| `--file-tasks` | Adds step 4: file one backlog task per group of source files |

The two write flags combine. Source files (`.rs`, `.ts`, `.js` and their kin) are never
edited by this skill; step 4 files them.

## Hard requirements

- **Never commit, stage or push.** The run ends with uncommitted changes and a pointer to
  `commit-script`.
- **Comments only.** Never change a key, value, command, string, heredoc or block scalar.
  Step 3 proves it with `$CC check-diff`; a file that fails is restored, not argued.
- **Clean tree first** for step 3: `git status --porcelain -- . ':(exclude).backlog'` must be
  empty, or the diff check would judge the user's own changes. Stop and say so.
- **Never edit generated files**: anything with an `@generated` or "DO NOT EDIT" header,
  lock files, vendored trees.

## Step 1 — Measure

```bash
$CC measure                 # ratio, by language and category, 20 worst files, by directory
$CC measure --json > "$SCRATCH/before.json"   # per-file rows for steps 3 and 4
```

`SCRATCH` is a `mktemp -d` directory outside the repository. A comment line is a line
holding only a comment; heredocs, multi-line strings and YAML block scalars other than
`run:` are content. Pass paths to narrow the scan (`$CC measure crates/proxy`), and
`--depth N` to change the directory roll-up (default 2). Keep the output for the report.

## Step 2 — Policy

Look for a `Comments` heading in `docs/developing.md`, `CONTRIBUTING.md` and `AGENTS.md`
(`grep -n '^#\+ Comments' ...`). If one exists, it is the policy for every later step: read
it and use it in place of the bundled one.

If none exists, and the run is not `--measure-only`, offer to add the `## Comments`
section of [policy.md](references/policy.md) to the first of those files that exists, and
wait for the answer. Write it only on a yes. Steps 3 and 4 use the bundled policy either way.

## Step 3 — Configs, scripts and CI (`--apply-configs`)

1. Check the tree is clean, record `BASE=$(git rev-parse HEAD)`, and if on the default
   branch (`git symbolic-ref --short refs/remotes/origin/HEAD`, fallback `main`), switch to
   `chore/comment-cleanup`.
2. From `before.json`, take the files with `comment > 0` in three groups by `category`:
   `manifest`; `script`; `workflow` plus `config`. Drop empty groups and generated files.
3. Fan out one subagent per group, at most three, in parallel. Each prompt carries the
   policy file's path, its file list with comment counts, and these rules:
   - Edit comment lines only. Leave keys, values, commands, strings, heredocs and block
     scalars byte-identical, even when a line inside them starts with `#`.
   - Keep tool-written template headers, and the comments in example configs that tell a
     user what to change.
   - A trailing comment on a code line may be trimmed or removed; the code before it stays.
   - Return the files touched and the comment lines removed per file.

   With one non-empty group, do it in this session instead.
4. Verify, in order:
   - `$CC check-diff "$BASE"` must print `ok`. For every file it names, run
     `git restore --source="$BASE" -- <file>` and list it in the report as restored.
   - `bash -n` on every changed `.sh` / `.bash` file, and any changed file with a bash or
     sh shebang.
   - The repo's own gate: `ops verify` when `.ops.toml` exists, otherwise its lint targets
     (`make lint`, `npm run lint`, `actionlint`, `shellcheck`) where present. A failure
     caused by the edit is fixed or the file restored; a failure already on `BASE` is
     reported, not fixed.
5. `$CC measure --json > "$SCRATCH/after.json"` for the report.

## Step 4 — Source code: file tasks (`--file-tasks`)

Source is not edited here: a comment that encodes an invariant needs a reviewer reading
the code, and that is what a wave runner does.

Requires `ops` 0.98.2 or newer (`ops --version`) and an ops backlog. Without either, print
the groups and stop this step.

```bash
$CC group > "$SCRATCH/groups.json"   # --min 1000 --target 3000 --max 4000 by default
```

The script packs source files along the directory tree into groups of about 1–3k comment
lines and splits anything over 4k; a single file over 4k stays alone, `oversize: true`.
Rename each group after the module it covers. Before filing, skip any file already listed by
an open task labelled `comments` (`ops backlog search comments --modified-file <path> --exclude-status Done --plain`).

One task per group, with a heredoc for the description:

```bash
ops backlog task create "CMT: Cut comments in <module>" \
  -d "$(cat <<'EOF'
**Comment lines**: <n> of <total> (<ratio>) across <k> files, at <short SHA>

| File | Comment lines | Total |
|------|---------------|-------|
| `<path>` | <n> | <total> |

**Policy**: <the repo's Comments section path, or this skill's references/policy.md>.
Keep the non-obvious why; cut history, restatement, reviewer arguments, stale lists and
operator prose. Measure with `comment-cleanup`'s `scripts/comments.py measure <paths>`.
EOF
)" \
  -s "Triage" \
  -l "comments,cleanup" \
  --priority low \
  --modified-file "<path>" \
  --ac "Comment lines in these files are cut by at least half" \
  --ac "No code change: the diff touches comment and blank lines only" \
  --ac "Every remaining comment says something the code does not" \
  --ac "The repo's gate passes" \
  --unless-exists "comments:<group>" \
  --plain
```

`--modified-file` once per file; triage computes wave scope from it. An oversize task adds
`--ac "Split into per-file commits if the diff is too large to review"`. Then point the user
to `code-review-triage` and `code-review-run-waves`.

## Step 5 — Report

1. **Before**: overall ratio, Rust `//` / `///` / `//!` split, the 20 worst files, by directory.
2. **Policy**: where it lives, or that it was offered and declined.
3. **Configs** (step 3): files edited per group, comment lines before and after, any file
   restored and why, and each verification result.
4. **Tasks** (step 4): one line per task, `TASK-<id>  <comment lines>  <module>`, plus
   skipped files and `Exists` hits.
5. **Next**: `commit-script` for the uncommitted changes, then `code-review-triage` and
   `code-review-run-waves` for the tasks.

Delete `$SCRATCH` once the report is printed.

## Concurrency

Steps 1, 2 and 4 are safe beside anything: step 4 writes only through the `ops backlog`
CLI, and `--unless-exists` keeps a second run from filing a group twice. Step 3 edits the
working tree, so run one instance per checkout, and not while a wave runner is merging into
the same branch. File tasks before `code-review-triage`, not during it.

## References

- [Comment policy](references/policy.md) — What to keep and cut, and the section step 2 adds to contributor docs
- `scripts/comments.py` — `measure`, `group` and `check-diff`; run with `--help` for details
- [OpenAI agent metadata](assets/openai.yaml) — Optional agent configuration for compatible runtimes
- `code-review-triage`, `code-review-run-waves` — Work through the filed tasks
- `commit-script` — Commits what step 3 left in the tree
