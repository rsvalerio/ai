---
id: TASK-0026
title: 'rust-new-webapp: an optional app skeleton step, ported from valycheck (server, healthz, layout, assets, config, store)'
status: Done
assignee: []
created_date: '2026-12-06 10:07'
updated_date: '2026-12-06 10:25'
labels:
  - skill
  - rust-new-webapp
dependencies:
  - TASK-0025
modified_files: []
priority: medium
ordinal: 1000
dedup_key: 'skill-rust-new-webapp-skeleton'
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
**File**: `plugins/dev/skills/rust-new-webapp/references/skeleton.md` (new)

**What**: after the scaffold, the first week of valycheck was the same for any app of this shape: an axum server with graceful shutdown and `/healthz`, a maud layout with embedded, checksummed assets (htmx, Basecoat, theme.js), clap settings with an env prefix, structured logging to stderr, and a store that opens SQLite and runs embedded migrations. Add a step that ports that slice from a valycheck checkout into the new workspace, so the Dockerfile's healthcheck and the .deb smoke test have something to hit.

The reference names the source files and what to strip, rather than holding a copy of the code: valycheck is still changing under review waves, and a snapshot here would miss those fixes. Starting points: `crates/web/src/lib.rs` (router, security headers, `serve`), `crates/web/src/assets.rs` and `assets/`, `crates/web/src/views/layout.rs` and `views/mod.rs`, `crates/store/src/database.rs`, `error.rs` and `test_support.rs`, `src/main.rs`, `src/app.rs`, `src/config.rs`.

Out of scope: sign-in, sessions, TOTP and API tokens. Whether those are ported per app or shared as crates is undecided (deferred on 2026-12-06), so the skeleton stops at an unauthenticated app and says so in the new repo's PLAN.md.

**Origin**: review of valycheck's bootstrap (2026-11-28 to 2026-12-05) and the decision on 2026-12-06 to make new Rust web apps start from valycheck's architecture, with no template repository. The mechanical files are ops's job (rsvalerio/ops TASK-2917 and its children TASK-2919, TASK-2920, TASK-2921, TASK-2922, TASK-2918); this skill covers what needs judgement.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The step is opt-in and the scaffold alone still ends green
- [x] #2 With the skeleton, the binary serves /healthz and a layout page, and ops verify and ops qa pass
- [x] #3 The reference lists source files and what to remove, with no copied Rust source in the skill
- [x] #4 The new repo's PLAN.md records that auth is not included and why

<!-- AC:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
references/skeleton.md names valycheck sources and what to strip; no Rust source in the skill. Tested by porting into a scratch copy of the scaffold: ops verify Done 10/10, ops qa Done 10/10; the binary answered /healthz with ok, / with the layout page, /assets/app.css 200, created demoapp.db and exited 0 on SIGTERM. The port needs valycheck's pedantic/nursery allow block (redundant_pub_crate, option_if_let_else, similar_names) which ops's template lacks; skeleton.md says to port it. PLAN.md template carries the Auth section (not included, deferred 2026-12-06) with or without the skeleton.
<!-- SECTION:NOTES:END -->
