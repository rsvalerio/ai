# Project Documents and Backlog

Step 4 writes the documents, Step 6 files the backlog. The templates in `assets/` mark
the inputs as `{{name}}`, `{{purpose}}`, `{{PREFIX}}`, `{{port}}` and `{{date}}`, and
PLAN.md's first phase as `{{phase_1}}` and `{{phase_1_done}}`, and its lists as
`{{not_doing}}` and `{{decisions}}` (bullets; an empty list leaves no blank line behind).
Further phases are rows added under phase 1. `<name>`, `<purpose>`, `<owner>`,
`<author>`, `<license>`, `<port>` and `<PREFIX>` are the skill's inputs; `<date>` is
today, ISO.

## `AGENTS.md`

From [assets/AGENTS.md](../assets/AGENTS.md), placeholders filled. It is valycheck's
`AGENTS.md` with valycheck's feature-specific lines taken out, and keeps its sections in
its order: principles, core workflow, Rust implementation guardrails, crate map,
verification, writing tests, backlog, commits and pull requests.

Two sections are load-bearing and must survive any editing:

- **Crate map**: the table from [workspace.md](workspace.md), with the rule that a new
  crate, or a new edge between crates, is a change to the table first.
- **Verification**: gates through `ops` only (`ops verify` when a unit is done, `ops qa`
  once before declaring a task done), the `mise trust` note for fresh checkouts and
  worktrees, no hand-rolled cargo, and the one narrow exception for reproducing a single
  failing test.

## `CLAUDE.md`

One line: `See \`AGENTS.md\` for development workflow and code style guidelines.`

## `plans/PLAN.md`

From [assets/PLAN.md](../assets/PLAN.md). Sections: principles, architecture, phases,
explicitly not doing, decisions. Fill in:

- **Phases.** Phase 0 is the scaffold, done when `ops verify` and `ops qa` are green on an
  empty workspace and the repository is pushed. Further phases come from the user. Ask
  for them in Step 0 only if the request describes the app beyond its purpose; otherwise
  phase 1 is `First slice of <purpose>`, with "done when" written as `to decide`, and
  the report says the user has to fill it in.
- **Decisions.** One dated line per decision this run made: started from valycheck's
  architecture at `<sha>` with the rust-new-webapp skill; licence `<license>`; with or
  without the skeleton.
- **Auth.** The template's auth section stays as written: sign-in, sessions, TOTP and
  API tokens are not included, and whether they are ported per app from valycheck or
  shared as crates is undecided (deferred on 2026-12-06). It holds with or without
  `--skeleton`.

## `README.md`

Short: `# <name>`, `<purpose>`, then **Status** (phase 0: scaffold, nothing to run yet;
with `--skeleton`: serves `/healthz` and a page on `127.0.0.1:<port>`), **Development**
(`mise trust`, `mise install`, `ops verify`, `ops qa`, and a pointer to `AGENTS.md`),
**Licence**.

## `LICENSE`

The full text of `<license>`. For `Apache-2.0`, port the valycheck checkout's
`LICENSE`, which is the unmodified Apache 2.0 text. For any other licence, ask the user for
the text or its canonical source rather than writing it from memory.

## Backlog

Through `ops backlog task create --plain`, never by writing task files; `.ops.toml`'s
`[backlog]` table (from `ops init`) configures it. Labels as shown. Create the parent
first and pass its id with `--parent`.

**Phase 0 parent** — `Phase 0: scaffold workspace, CI and repo`, label `phase-0`,
priority high, `To Do` until its last child is done. AC: `ops verify` and `ops qa`
green on an empty workspace; the repository pushed and CI green on `main`.

Children:

| Title | Status | Label |
|-------|--------|-------|
| Scaffold the Cargo workspace and ops foundation | `Done` | `phase-0` |
| Write LICENSE, README, AGENTS.md, CLAUDE.md and PLAN.md | `Done` | `phase-0` |
| Add CI, release and packaging workflows | `Done` | `phase-0` |
| Create the GitHub repository and push (the checklist from the run) | `To Do` | `phase-0` |
| Adopt ops's `<file>` once ops TASK-NNNN ships — one per ported fallback entry, if any | `To Do` | `ops-fallback` |

A `Done` child carries `--notes` saying what the run did and which gate reported what.
The GitHub child's description is the checklist with names filled in. An `ops-fallback`
child names the entry's source in valycheck and the SHA it was ported at, and its AC is
"the file comes from `ops init` and `ops init --rust --release --check` passes".

**Phase 1 parent** — the first phase in PLAN.md, label `phase-1`, depending on the
phase-0 parent. Without `--skeleton` its first child is `Serve /healthz on <port>`
(priority high), since `docker.yml` and the CI `deb` job need it. With `--skeleton`,
file a `Done` child `Port the app skeleton from valycheck` instead.

Further phases get a parent each only when the user gave them.
