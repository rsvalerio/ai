---
id: TASK-0027
title: 'rust-new-webapp: adopt ops 0.102.0, scaffold with --service and retire the ops-fallback entries ops now writes'
status: Triage
assignee: []
created_date: '2026-12-08 17:32'
labels:
  - skill
  - rust-new-webapp
dependencies: []
modified_files: []
priority: high
ordinal: 1000
dedup_key: 'rust-new-webapp-ops-0102'
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
**Files**: plugins/dev/skills/rust-new-webapp/SKILL.md, references/ops-fallback.md, assets/openai.yaml, plugins/dev/evals/new-webapp-empty-dir/graders/checks-ops-version.md, AGENTS.md, README.md

**What**: the skill was written against ops 0.98.2. ops v0.102.0 now scaffolds what references/ops-fallback.md still ports from valycheck: the house gates and .gitignore (ops TASK-2918, #191), the ci.yml wrapper (TASK-2919, #192), the dist config plus a plain dist-generated release.yml (TASK-2920, #193), and with --service the Dockerfile, .dockerignore, docker.yml, publish-ghcr wrapper, packaging/deb files and the CI deb job (TASK-2921/2922, #194). The "Retired already?" rule avoids duplicates, but the skill never passes --service, so those files are still ported by hand, and its TASK-2920 section still describes hand-editing release.yml, which is now dist's output.

**Fix**: raise the skill's ops floor to 0.102.0; run ops init --rust --release --service (with --port when the app has one); drop the TASK-2918 to TASK-2922 sections from ops-fallback.md, keeping only what ops still does not write (for example [profile.dev], sccache and llvm-tools if 0.102.0 does not cover them; check against a fresh scaffold); update the eval grader and the floor mentions in AGENTS.md and README.md for this skill.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The skill checks for ops 0.102.0 or newer and runs ops init --rust --release --service
- [ ] #2 ops-fallback.md lists only files a fresh ops 0.102.0 scaffold does not write, each verified against one
- [ ] #3 No step hand-edits release.yml; the skill relies on dist generate output and dist plan
- [ ] #4 The eval grader and the floor notes in AGENTS.md and README.md match
<!-- AC:END -->
