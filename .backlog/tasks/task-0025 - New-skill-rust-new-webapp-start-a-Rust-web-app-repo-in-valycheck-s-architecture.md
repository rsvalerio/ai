---
id: TASK-0025
title: 'New skill rust-new-webapp: start a Rust web app repo in valycheck''s architecture'
status: Done
assignee: []
created_date: '2026-12-06 10:07'
updated_date: '2026-12-06 10:54'
labels:
  - skill
  - rust-new-webapp
dependencies: []
modified_files: []
priority: high
ordinal: 1000
dedup_key: 'skill-rust-new-webapp'
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
**File**: `plugins/dev/skills/rust-new-webapp/` (new), README overview, AGENTS.md

**What**: a skill that takes a project name, a one-line purpose and a target directory, and leaves a repo where `ops verify` and `ops qa` are green on an empty workspace and the first feature can start. Steps:
1. Preflight: `ops --version` at the floor the scaffold needs, `mise`, an empty or absent target directory.
2. Workspace: root binary crate plus `crates/core` (pure, no I/O), `crates/store` and `crates/web`, with the dependency directions of valycheck's crate map; members declared once under `[workspace.dependencies]` with `default-features = false`; a smoke test so nextest has something to run.
3. Mechanical files through ops: `ops init`, `ops init --rust --release` (and `--service` once it exists), then `mise trust` and `mise install`. The skill never carries its own copy of a file ops scaffolds.
4. Project docs: `AGENTS.md` from valycheck's (principles, core workflow, crate map table, verification through ops, test rules, backlog, commit rules), `CLAUDE.md` pointing at it, a `plans/PLAN.md` skeleton (principles, architecture, phases, not doing, decisions), `README.md`, `LICENSE`, `backlog.config.yml`.
5. Backlog: a phase-0 parent and the first phase tasks from the plan.
6. Finish: run `ops verify` and `ops qa`, report what each gate said, and print the GitHub-side checklist (repository, `GH_APP_CLIENT_ID` and `GH_APP_PRIVATE_KEY`, the App's bypass on a main ruleset, the apt pool and GHCR targets) without doing any of it.

Until the ops children ship, the files ops does not yet write (ci.yml, release.yml, Dockerfile, docker.yml, publish-ghcr.yml, packaging/deb, trivy.yaml, .gitignore, the house gates in .ops.toml) are ported from a valycheck checkout the user points at, with the names replaced. That fallback is listed per file in one reference, and each entry is deleted when its ops task closes, so the skill does not become a second source for them.

The skill creates no remote repository and pushes nothing.

Reference: valycorp/valycheck at HEAD: `AGENTS.md`, `Cargo.toml`, `plans/PLAN.md`, and commits ac7a7e1, 6ebe4a1, 3e2ff68, be729df (its own phase 0).

**Origin**: review of valycheck's bootstrap (2026-11-28 to 2026-12-05) and the decision on 2026-12-06 to make new Rust web apps start from valycheck's architecture, with no template repository. The mechanical files are ops's job (rsvalerio/ops TASK-2917 and its children TASK-2919, TASK-2920, TASK-2921, TASK-2922, TASK-2918); this skill covers what needs judgement.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Running the skill in an empty directory produces a workspace where ops verify and ops qa pass, and the skill reports the gates it ran
- [x] #2 No file that ops init writes is restated in the skill; the temporary fallback list names the ops task that retires each entry
- [x] #3 AGENTS.md of the new repo carries the crate map and the ops-only verification rule
- [x] #4 The skill passes make validate and is listed in the README overview and AGENTS.md
- [x] #5 A plugin eval covers the empty-directory run

<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Skill at plugins/dev/skills/rust-new-webapp (SKILL.md, references/workspace.md, ops-fallback.md, project-docs.md, github-checklist.md, assets/AGENTS.md, assets/PLAN.md). Fallback list covers ops TASK-2918 (.gitignore, trivy.yaml, .ops.toml house gates, mise ops pin, [profile.release]), TASK-2919 (ci.yml rust job), TASK-2920 (release.yml), TASK-2921 (Dockerfile, .dockerignore, docker.yml, publish-ghcr), TASK-2922 (packaging/deb, publish-deb-dist spec, ci deb job); an entry whose file ops already wrote is skipped and reported for deletion. Tested by generating demoapp into a scratch dir per the references against valycheck a7dd8f9-era HEAD: ops verify Done 10/10, ops qa Done 10/10, ops init --rust --release --check clean. Findings folded in: workspace must exist before ops init --rust (else [lints] not [workspace.lints]); mise.toml ops pin 0.77.0 must be raised for the house gates; deb-service-smoke needs reload: false; [profile.dev] left out (sccache/llvm-tools are per-repo build-cost decisions); backlog config is ops init's [backlog] table, so no backlog.config.yml. Eval case plugins/dev/evals/new-webapp-empty-dir added, not run here (it starts agents). ops floor raised to 0.98.2 across skills, README and AGENTS.md per the floor rule.

Correction to the note above: the valycheck checkout ported from was at 9113653; 'a7dd8f9' was a typo.

Follow-up from PR #47 review: [profile.dev] is now ported together with the sccache pin and [env] RUSTC_WRAPPER in mise.toml, llvm-tools in the rust components and the mise.toml:tools.rust.components waiver. Also fixed: ops init --rust writes clippy.toml msrv only when rust-version is set, so Step 2 now adds rust-version and re-runs ops init --rust --release --force (without it ops msrv in qa fails). Fresh scratch app: ops verify 10/10, ops qa 10/10, init --check matches with 1 waived, RUSTC_WRAPPER=sccache active, no strip warnings.

<!-- SECTION:NOTES:END -->
