---
name: comment-cleanup
description: Cuts a repository's comments down to what the code cannot say, end to end in one command. It measures comment lines per file and directory (Rust split into //, /// and //!), adopts a comment policy that keeps the non-obvious why and cuts history, restatement, reviewer arguments and lists that go stale, cleans manifests, scripts, CI workflows and tool configs on a branch (comments only, proven by a diff check) and opens a PR for them, files one backlog task per ~2k comment lines of source, triages those tasks into waves and runs the waves, which land as a second PR. Never merges. Use when a codebase is heavy with comments, when agent-written comments have piled up after review waves, or when the user asks to measure, trim or set a policy for code comments.
allowed-tools: Read Edit Write Grep Glob Agent Skill Bash(git status:*) Bash(git rev-parse:*) Bash(git rev-list:*) Bash(git ls-files:*) Bash(git diff:*) Bash(git show:*) Bash(git log:*) Bash(git fetch:*) Bash(git merge --ff-only:*) Bash(git switch:*) Bash(git checkout:*) Bash(git branch:*) Bash(git restore:*) Bash(git symbolic-ref:*) Bash(git worktree list:*) Bash(git add:*) Bash(git commit:*) Bash(git push:*) Bash(gh auth status) Bash(gh pr:*) Bash(bash:*) Bash(python3:*) Bash(ops --version) Bash(ops verify) Bash(ops backlog:*) Bash(ops lock:*) Bash(make:*)
license: Apache-2.0
---

# Task

Bring a repository's comments down to what the code cannot say, in one command: measure,
adopt a policy, clean configuration, scripts and CI and open a PR for them, then file the
source code as backlog tasks, triage them and run the waves that cut them.

Every step points to [the policy](references/policy.md) instead of repeating it.
`scripts/comments.py` does the counting, the grouping and the diff check, so the model
reads numbers, not files. Below, `$CC` is `python3 <this skill's directory>/scripts/comments.py`,
run from the repository root.

## Invocation

| Argument | Runs |
|----------|------|
| *(none)* | Every step: 0–8 |
| `--measure-only` | 0, 1 and 8. Read-only, no policy offer |
| `--stop-after configs` | Through step 3: the config PR, no tasks |
| `--stop-after tasks` | Through step 5: tasks filed, nothing triaged |
| `--stop-after triage` | Through step 6: waves planned and committed, not run |
| `--draft` | Open both PRs as drafts |

Invoking the skill without `--measure-only` is the authorization to push the two branches
it creates and open their PRs. It never merges, and never pushes the default branch.

## Hard requirements

- **Comments only.** Never change a key, value, command, string, heredoc or block scalar.
  Step 3 proves it with `$CC check-diff`; a file that fails is restored, not argued.
- **Source is never edited in this session.** A comment that encodes an invariant needs a
  reviewer reading the code; the wave runners in step 7 do that, one task at a time.
- **Commits go through tools that stage explicit paths**: `commit-script` for configs,
  `ops backlog commit` for task files. Never `git add -A` or `git add .`.
- **Never edit generated files**: anything with an `@generated` or "DO NOT EDIT" header,
  lock files, vendored trees.
- **No attribution trailers** in commits or PR bodies unless the repo asks for them.

## Step 0 — Preflight

Stop and report if any check fails; nothing has been written yet.

1. `git status --porcelain -- . ':(exclude).backlog'` is empty, or step 3's diff check
   would judge the user's own changes.
2. The default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`, fallback
   `main`) is checked out and current: `git fetch origin`, then
   `git rev-list --count <default>..origin/<default>` is 0, or fast-forward it with
   `git merge --ff-only`. A run built on a stale default branch redoes landed work and
   collides on task IDs.
3. Note what later steps can do, and lower `--stop-after` instead of failing mid-run:
   - `gh auth status` fails: commit configs locally (`commit-script` commit mode) and
     stop after step 3.
   - `ops --version` older than 0.98.2, or no `.backlog`: stop after step 3, print the
     groups from step 4.
4. Record what the run will touch that it did not create: tasks already in `Triage`
   (`ops backlog task list --status=Triage --plain`) and open waves
   (`ops backlog wave list -s 'To Do' --plain`). Triage and the wave run take the whole
   backlog, not only this run's tasks; the report names them.

`SCRATCH` is a `mktemp -d` directory outside the repository; delete it after step 8.

## Step 1 — Measure

```bash
$CC measure                 # ratio, by language and category, 20 worst files, by directory
$CC measure --json > "$SCRATCH/before.json"   # per-file rows for steps 3 and 4
```

A comment line is a line holding only a comment; heredocs, multi-line strings and YAML
block scalars other than `run:` are content. Pass paths to narrow the scan
(`$CC measure crates/proxy`), and `--depth N` to change the directory roll-up (default 2).

## Step 2 — Policy

Look for a `Comments` heading in `docs/developing.md`, `CONTRIBUTING.md` and `AGENTS.md`
(`grep -n '^#\+ Comments' ...`). If one exists, it is the policy for every later step.

If none exists, offer to add the `## Comments` section of [policy.md](references/policy.md)
to the first of those files that exists, and wait for the answer: it is the run's only
question. On a yes, write it; it rides the config PR. Either way later steps use the
bundled policy.

## Step 3 — Configs, scripts and CI

1. `BASE=$(git rev-parse HEAD)`, then `git switch -c chore/comment-cleanup` (append
   `-2`, `-3` … if the name is taken).
2. From `before.json`, take the files with `comment > 0` in three groups by `category`:
   `manifest`; `script`; `workflow` plus `config`. Drop empty groups and generated files.
3. Fan out one subagent per group, at most three, in parallel; with one non-empty group,
   do it in this session. Each prompt carries the policy file's path, its file list with
   comment counts, and these rules:
   - Edit comment lines only. Leave keys, values, commands, strings, heredocs and block
     scalars byte-identical, even when a line inside them starts with `#`.
   - Keep shebangs, tool directives, license headers, tool-written template headers, and
     the comments in example configs that tell a user what to change.
   - A trailing comment on a code line may be trimmed or removed; the code before it stays.
   - Never stage or commit. Return the files touched and the comment lines removed per file.
4. Verify, in order:
   - `$CC check-diff "$BASE"` must print `ok`. For every file it names, run
     `git restore --source="$BASE" -- <file>` and report it as restored.
   - `bash -n` on every changed `.sh` / `.bash` file, and any changed file with a bash or
     sh shebang.
   - The repo's gate: `ops verify` when `.ops.toml` exists, otherwise its lint targets
     (`make lint`, `npm run lint`, `actionlint`, `shellcheck`) where present. A failure
     caused by the edit is fixed or the file restored; one already on `BASE` is reported.
5. `$CC measure --json > "$SCRATCH/after.json"`.
6. If nothing changed, switch back and delete the empty branch. Otherwise load
   `commit-script` with `pr <git-dir>/commit-script-comment-cleanup.sh` (plus `--draft`),
   run the script it writes with `bash`, and record the PR URL.
7. `git switch <default>`. The config PR is independent of what follows: waves edit only
   source files.

## Step 4 — File source tasks

File on a run branch, so the task files ride the wave PR instead of landing on the default
branch: `git switch -c code-review/run-$(date +%Y%m%d)-cmt` (append `-2` … if taken).
`code-review-run-waves` resumes a `code-review/run-*` branch that has no PR yet.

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
`--ac "Split into per-file commits if the diff is too large to review"`. Record every
task ID filed and every `Exists` hit.

## Step 5 — Nothing to do?

If step 4 filed nothing and step 0 found no `Triage` tasks or open waves, switch back to
the default branch, delete the empty run branch and go to step 8.

## Step 6 — Triage

Load `code-review-triage` and let it run to completion. Then commit the backlog changes on
the run branch, naming every task this run filed plus every wave and member triage
reported:

```bash
ops backlog commit <task ids> -m "chore(backlog): file and triage comment-cleanup tasks"
```

`git status --porcelain` must now be empty; if a task file is left, stop and report it
rather than sweeping it in.

## Step 7 — Run the waves

Load `code-review-run-waves` from the run branch. It owns preconditions, worktrees, locks,
merging and the run PR; follow it unchanged and record its PR URL, and which waves landed
and which parked. This is the long step: a wave runner reads and edits each file.

## Step 8 — Report

1. **Before / after**: overall ratio, Rust `//` / `///` / `//!` split, the 20 worst
   files, by directory. After step 7, `$CC measure` on the run branch, which holds every
   landed wave, and show the drop.
2. **Policy**: where it lives, or that it was offered and declined.
3. **Configs**: files edited per group, comment lines before and after, files restored and
   why, each verification result, the config PR.
4. **Tasks**: one line per task, `TASK-<id>  <comment lines>  <module>`, plus skipped
   files and `Exists` hits.
5. **Waves**: landed and parked waves, the run PR, and the pre-existing `Triage` tasks and
   waves from step 0 that the run also took.
6. **Next**: review and merge the two PRs; for parked waves, rerun
   `code-review-run-waves` on the run branch.

## Concurrency

Steps 0–2 are read-only and safe beside anything. From step 3 the run owns the checkout:
one instance per checkout, never beside another `code-review-run-waves` or
`code-review-triage` on the same backlog. `--unless-exists` keeps a rerun from filing a
group twice, and `--stop-after` plus a later full run resumes cleanly.

## References

- [Comment policy](references/policy.md) — What to keep and cut, and the section step 2 adds to contributor docs
- `scripts/comments.py` — `measure`, `group` and `check-diff`; run with `--help` for details
- [OpenAI agent metadata](assets/openai.yaml) — Optional agent configuration for compatible runtimes
- `commit-script`, `code-review-triage`, `code-review-run-waves` — The skills steps 3, 6 and 7 load
