---
id: TASK-0027
title: 'rust-new-webapp: adopt ops 0.102.0, scaffold with --service and retire the ops-fallback entries ops now writes'
status: Done
assignee: []
created_date: '2026-12-08 17:32'
updated_date: '2026-12-08 19:05'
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
- [x] #1 The skill checks for ops 0.102.0 or newer and runs ops init --rust --release --service
- [x] #2 ops-fallback.md lists only files a fresh ops 0.102.0 scaffold does not write, each verified against one
- [x] #3 No step hand-edits release.yml; the skill relies on dist generate output and dist plan
- [x] #4 The eval grader and the floor notes in AGENTS.md and README.md match

<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Verified with a real scaffold: ops 0.102.0 release binary (scratch, checksum-checked) on the Step 1 workspace, ops init; ops init --rust; mise trust/install; rust-version; ops init --rust --release --service --port 3000 --force. It wrote .gitignore, ci.yml (rust + deb jobs), the house gates in .ops.toml, release.yml via dist generate, Dockerfile, .dockerignore, docker.yml, publish-ghcr.yml, packaging/deb/*, spec-based publish-deb-dist.yml. With the house choices added (ops pin 0.102.0, release/dev profiles, sccache, llvm-tools + its waiver) ops init --rust --service --check, ops verify (10/10) and ops qa (9/9) passed there.
Order matters: a one-shot ops init --rust --release --service fails to write release.yml while mise.toml is untrusted (dist runs through mise), so the skill renders --rust first, trusts mise, then renders --release --service --force.
ops-fallback.md now has no entries; a Retired table records where each TASK-2918..2922 entry went. Profiles/sccache/llvm-tools moved to workspace.md as the skill's choice (ops TASK-2918 decided they stay per repo); the mise.toml ops pin raise (ops still writes 0.77.0) is a Step 3 house choice. skeleton.md no longer ports valycheck's lint allow block: ops's lint template carries it.
Open (ops side): the foundation-release command ops writes runs ops init --rust --release --check, not --service --check, so a deleted Dockerfile is not reported as drift in a --service repo; and ops writes an ops pin (0.77.0) older than the gates it scaffolds.
<!-- SECTION:NOTES:END -->
