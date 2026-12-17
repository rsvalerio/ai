# rust-meta Evaluation — 2026-12-17 (Corrode / faster Rust compile times)

**Source**: [Tips For Faster Rust Compile Times](https://corrode.dev/blog/tips-for-faster-rust-compile-times/), Matthias Endler, corrode.dev. Published 2024-01-12, last updated 2026-03-14.

**Target**: `plugins/dev/skills/rust-make-build-fast`, not `code-review-rust`. The mapping in `agent-mapping.md` does not cover build cost, so each piece was mapped to the target skill's own layout: `checks.md` (the catalog), `measurement.md` (how things are timed) and `hosts.md`.

## Executive Summary

| | Count |
|---|---|
| Tips in the article | 42 |
| Approved (integrated) | 3 — rebuild cause, link time, editor lock (ENV-4) |
| Rejected | 36 |
| Needs clarification | 3 — build-override, integration-test binaries, CI build settings |

Rust version compatibility: everything integrated runs on stable. The one `-Z` flag (item 6) is reached with `RUSTC_BOOTSTRAP=1` on the stable toolchain, so no nightly toolchain is needed.

**Overall assessment.** Most of the article is already in the skill or deliberately kept out of it. What it adds is three diagnostics and one report-only entry, and all three integrated items differ from the article's form after testing on cargo 1.100.1. The four proposed new checks do not meet the catalog's own rule (a check enters only after it has cost a real workspace time), and none has a measured cost behind it.

## Verification performed

All on a throwaway project in `~/.cache`, deleted afterwards, cargo 1.100.1, Linux.

| Claim in the article | Result |
|---|---|
| `CARGO_LOG=cargo::core::compiler::fingerprint=info` and `RUST_LOG=trace` show the rebuild cause | **Printed nothing**, with or without `-vv`. Plain `cargo build -vv` prints `Dirty <crate> v<version> (<path>): <reason>` on stderr, for an env change and for a changed file, and it changes no fingerprint |
| `cargo +nightly rustc -- -Z time-passes` | `-Ztime-passes` on stable fails with `the option Z is only accepted on the nightly compiler`. With `RUSTC_BOOTSTRAP=1` it works and recompiles one unit, the rest stay `Fresh`. The article's `cargo clean` first is not needed |
| rust-analyzer's own target dir fixes cache invalidation (30s to 3.8s) | rust-analyzer's configuration book documents `rust-analyzer.cargo.targetDir` as preventing **lock contention** on the target directory, "at the expense of duplicating build artifacts". The invalidation claim and the numbers come from a Reddit comment and were not carried over |
| `[profile.dev.build-override]` reaches build scripts and proc macros | Confirmed: both got `-C opt-level=3` under `--config 'profile.dev.build-override.opt-level=3'`. Their dependencies were not tested (the fetch failed offline). Toggling the override rebuilds those units |
| Lock-wait line | cargo 1.100 prints `Blocking waiting for file lock on artifact directory` on stderr |

Read-only survey of the three workspaces behind the catalog:

| | ops | dbsec | event0 |
|---|---|---|---|
| `build-override` | none | none (`[profile.dev.package.dbsec-derive] debug = false` is a different tuning) | none |
| Integration-test binaries | 8 in 8 crates | 24 in 7 crates | 58 in 13 crates |
| CI build settings | Forge's reusable `rust-ci.yml` | Own `ci.yml`: `RUSTC_WRAPPER: sccache`, `CARGO_INCREMENTAL: "0"`, no debuginfo setting | No workflows in the repo |
| `rust-version` | 1.100.0 | 1.100.0 | 1.100.0 |
| Dockerfile | none | none | none |

## Detailed Results

### Approved

#### 1. Find the root cause for rebuilds

- **Status**: Approved, with the method replaced
- **Reasoning**: Makes Sense — the no-op run already reports "something invalidates the build" and nothing in the skill says how to find it. Still Valid — `-vv` is stable. Worth Adding — fills a gap in `measurement.md`'s warm build
- **Already expressed**: the trigger ("If it rebuilds anything … Report that"), not the cause
- **Target**: `references/measurement.md`, Warm build, step 2
- **Modifications**: `CARGO_LOG`/`RUST_LOG` dropped (printed nothing on 1.100.1); the reasons are mapped to causes in a three-row table

#### 6. Isolate link time

- **Status**: Approved, with the command changed
- **Reasoning**: Makes Sense — rustc reports `run_linker` against `total`. Still Valid — needs nightly, which is why the form changed. Worth Adding — the skill's linker entry asks for "a timed relink" and gives no way to take one
- **Target**: `references/measurement.md`, new "Link time" subsection; one link from `checks.md` Not findings
- **Modifications**: `cargo clean` dropped (the survey never cleans), `+nightly` replaced by `RUSTC_BOOTSTRAP=1` (the survey never installs a tool, and another toolchain rebuilds every unit). The linker stays per-machine and is never filed

#### 7. Separate target directory for rust-analyzer

- **Status**: Approved as ENV-4, report-only, with the mechanism corrected
- **Reasoning**: Makes Sense — the setting and its purpose are in rust-analyzer's own documentation. Still Valid — yes. Worth Adding — the ENV section exists to say what each timing includes, and a held lock sits inside every wall time taken under it
- **Target**: `references/checks.md`, ENV-4; the Scan Checklist in `SKILL.md`; the ENV row in `hosts.md`
- **Modifications**: signal is the `Blocking waiting for file lock` line in the warm build's stderr, which the survey already keeps for DEP-2. The article's cache-invalidation claim and its timing numbers were not carried over. This is the borderline call of the three: the cost has not been measured on any of the three workspaces, as ENV-3's had not either when it entered

### Needs clarification

#### 2. `[profile.dev.build-override] opt-level` for proc macros and build scripts

- **Reasoning**: Makes Sense — yes, both ways: it slows the cold build of every host unit and speeds up each macro expansion. Still Valid — stable. Worth Adding — **not yet**: none of the three workspaces sets it, so no measured cost exists, and the catalog says a check enters only after it has cost a real workspace time
- **Proposed shape, if a case exists**: `BF-PROF-6`, trade-off, evaluated only under `--measure-cold`. Build side: cold build with and without `--config 'profile.dev.build-override.opt-level=3'`. Other side: proc-macro execution time, which the survey has no way to time today
- **Question**: has a workspace lost time to this, in either direction? If the only interest is the article's claim, the check should stay out

#### 3. Combine integration tests into one binary

- **Reasoning**: Makes Sense — each `tests/*.rs` file is its own link. Still Valid — yes. Worth Adding — **not yet**: the signal is present (58 binaries in event0, 24 in dbsec) but no link time has been measured, and the survey cannot read link time from `--timings`
- **Proposed shape, if a case exists**: `BF-TEST-5`, trade-off (internals become `pub`), manual. The new "Link time" probe could measure one integration binary, but not 58 of them
- **Question**: has linking the integration tests been a felt cost in event0 or dbsec?

#### 5. CI build settings (debuginfo off, incremental off, compile and test split)

- **Reasoning**: Makes Sense — yes. Still Valid — partly: since cargo 1.99 incremental is off by default when `CI` is set, and CACHE-1 already covers forcing it back on. Worth Adding — **unclear**: a check can only read what is in the repository, and for ops and dbsec the build jobs live in Forge's reusable `rust-ci.yml`, outside the surveyed repo. dbsec's own workflow already sets `CARGO_INCREMENTAL: "0"`
- **Question**: should the survey read a reusable workflow it cannot see, or is CI wall time out of its scope? If CI is in scope, the check probably belongs in Forge, not here

### Rejected

| Tip | Reason |
|---|---|
| `cargo check` instead of `cargo build`, `--timings`, nextest, sccache, unused dependencies, duplicates, update dependencies, lto/opt-level in dev, Gatekeeper, `split-debuginfo` on macOS, incremental off in CI | Already expressed: Step 4, TEST-1, CACHE-1, DEP-2, DEP-1, PROF-1, PROF-4, ENV-3, `hosts.md`, CACHE-1 |
| Cranelift, parallel frontend (`-Zthreads`), `-Zmacro-stats`, `-Zself-profile`, `samply`, `-Zprint-mono-items` | In Not findings: nightly-only, never filed against a stable workspace |
| mold, lld, zld | In Not findings, and zld is deprecated. The timed link is item 6 |
| Put slow tests behind an environment variable | Reduces coverage, which TEST-2 already treats as a trade-off that is never applied. dbsec and event0 already manage their heavy tests with nextest `test-groups` and `slow-timeout`, and no case has cost a workspace its edit loop |
| Update the toolchain | Already recorded in every timing record and in the report's toolchain line. The article's "30-40%" has no source, and all three workspaces are on 1.100 |
| Disable unused dependency features (`cargo-features-manager`), make serde optional in a shared crate, add features for expensive code, hakari, watt, `cargo-add-dynamic` | Code-structure decisions with no mechanical signal and no case in the three workspaces. The article itself hedges that disabling features does not always help |
| Generics: inner non-generic function, `cargo-llvm-lines` | Code-level advice for `code-review-rust`, not a build setting. Not routed there: PERF already covers monomorphization cost |
| `cargo-udeps` | Nightly. DEP-2 uses cargo's own lint on 1.100 and `machete`/`shear` before it |
| Scratch ext4 volume, tmpfs, better hardware, cloud builds, faster GitHub runners, `criner`, Earthly, Dev Drive | Machine or infrastructure choices, and Windows has no host profile. The survey builds cold into real disk on purpose (ENV-1) |
| `cargo-chef` | No Dockerfile in any of the three workspaces |
| CI dependency cache (`Swatinem/rust-cache`) | dbsec already uses `sccache-action`; CACHE-1 covers the cache |
| `RUSTFLAGS: -D warnings` in CI | Changes the fingerprint against local builds. `[lints.rust]` or the gate's `-D warnings` does the same without one |
| Fewer breakpoints, close unrelated projects | Not a property of a workspace |

## Summary

**Approved**: 1 (rebuild cause → `measurement.md`), 6 (link time → `measurement.md`, linked from `checks.md`), 7 (ENV-4 → `checks.md`, `SKILL.md`, `hosts.md`).

**Rejected**: 36 tips, per the table above.

**Needs clarification**: 2 (build-override), 3 (integration-test binaries), 5 (CI build settings). None is integrated.

## Updated files

| File | Change |
|---|---|
| `references/measurement.md` | Warm build step 2 names the cause through `-vv` and maps each reason. New "Link time" subsection |
| `references/checks.md` | New ENV-4. The linker entry links to "Link time" |
| `references/hosts.md` | ENV-4 on both profiles |
| `SKILL.md` | Scan Checklist row for ENV-4. Its body was 4,987 tokens before this change and the validator fails at 5,000, so the row is as short as it is and one redundant sentence in Step 6 ("They are not findings.") came out. The body is now 4,999 tokens: the next addition needs a cut first |

## Open point outside the article

A no-op run that rebuilds can now be explained, but it has no check ID unless the cause is TGT-1 or GATE-3. Contract rule 6 files findings only by check ID, so a cause such as a build script without `rerun-if-changed` stays in the report. Whether that deserves a check is the same question as items 2, 3 and 5: it needs a workspace that lost time to it.
