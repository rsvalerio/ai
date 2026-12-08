# Workspace

The layout valycheck started from (its commit `ac7a7e1`), minus the crates only an uptime
monitor needs. Written in Step 1, before `ops init --rust`, so the lint policy lands as
`[workspace.lints]`.

`<name>`, `<purpose>`, `<owner>`, `<author>` and `<license>` are the skill's inputs.

## Crates

| Path | Package | Holds | May depend on (workspace) |
|------|---------|-------|---------------------------|
| `crates/core` | `<name>-core` | Domain types and the pure rules over them. No I/O: no tokio, no sqlx, no HTTP | nothing |
| `crates/store` | `<name>-store` | sqlx on SQLite: migrations, repositories | `core` |
| `crates/web` | `<name>-web` | axum routes, maud views, embedded assets | `core`, `store` |
| `<name>` (root) | `<name>` | The binary: settings, wiring, graceful shutdown | all of the above |

This table is the crate map the new `AGENTS.md` carries
([project-docs.md](project-docs.md)). The edges are a rule about direction, not
dependencies to declare now: a member adds `<name>-core.workspace = true` when its code
first uses `core`. A declared edge nothing uses is reported by `ops deps`
(cargo-machete) as an unused dependency.

A third-party dependency is added the same way, when code first needs it, never in
advance.

## Root `Cargo.toml`

Sections, in this order. ops appends its own tables in Step 2; never write those here.

1. `[package]`: `name = "<name>"`, `description = "<purpose>"`, `publish = false`, and
   `version`, `edition`, `authors`, `license`, `rust-version`, `repository` each as
   `.workspace = true`.
2. `[lints] workspace = true`.
3. `[dependencies]`: empty until the binary uses a member.
4. `[workspace]` with `members = ["crates/core", "crates/store", "crates/web"]`.
5. `[workspace.package]`: `authors = ["<author>"]`,
   `repository = "https://github.com/<owner>/<name>"`, `edition = "2024"`,
   `license = "<license>"`, `version = "0.1.0"`. `rust-version` is added in Step 2, see
   below.
6. `[workspace.dependencies]`: the three members, each declared once with
   `{ path = "crates/<crate>", version = "0.1.0", default-features = false }`, under
   valycheck's comment: each member is declared once here and inherited with
   `<crate>.workspace = true`, so no member spells a sibling's path, and
   `default-features = false` makes a default feature a member adds later something each
   consumer opts into. Third-party dependencies follow later, alphabetically, with
   features enabled only where every consumer needs them.

`rust-version`: right after `ops init --rust --release`, add
`rust-version = "<rust pin>"` to `[workspace.package]`, the `rust` version in the
`mise.toml` ops just wrote, then run `ops init --rust --release --force` once so ops
writes the matching `msrv` into `clippy.toml` (it writes it only when `rust-version` is
set). The gate toolchain and the MSRV then start equal, and `ops msrv --install` in `qa`
builds on that version.

## Member crates

Each `crates/<crate>/Cargo.toml`: `[package]` with `name = "<name>-<crate>"`,
`description = "<name> <crate>: <one line from the crate map>"`, `publish = false`, the
same six `.workspace = true` keys as the root, and `[lints] workspace = true`. No
`[dependencies]` yet.

Each `crates/<crate>/src/lib.rs`: a `//!` line saying what the crate holds (core's says
"Pure: no I/O"), then `#![forbid(unsafe_code)]`. Nothing else: no placeholder items.

## Binary and smoke test

`src/main.rs`: a `//!` line with `<name>` and `<purpose>`, `#![forbid(unsafe_code)]`,
and a `main` that prints `<name> <version>` (`env!("CARGO_PKG_VERSION")`) to stdout.

`tests/cli.rs`: one test that runs `env!("CARGO_BIN_EXE_<name>")` with `--version`,
asserts it exits successfully and prints exactly `<name> <version>`. The empty
`main` ignores the argument; the skeleton's clap `#[command(version)]` prints the same
line, so the test holds after Step 5 unchanged. It gives `ops test` a test to run, and
`expect` is allowed there by the `allow-expect-in-tests` key in ops's `clippy.toml`.

## Profiles and compiler cache

Step 3, after the forced render in Step 2 (which would overwrite `mise.toml`). ops's
foundation leaves the build profiles and the compiler cache to each repo (ops TASK-2918),
so these are this skill's choice, ported from the valycheck checkout with their comments.
Port them together, never one without the others.

- **`Cargo.toml` profiles.** From valycheck's root `Cargo.toml`, `[profile.release]` and
  `[profile.dev]` with their comments, after the tables ops added. Not `[profile.dist]`:
  ops wrote it. `[profile.dev]` (`opt-level = 0`, `debug = false`,
  `incremental = false`) is tuned for build cost: incremental is off so sccache can cache
  the workspace crates, and `debug = false` makes cargo strip with `rust-objcopy`, which
  needs `llvm-tools`.
- **sccache.** From valycheck's `mise.toml`: the `sccache` pin under `[tools]`, and
  `[env] RUSTC_WRAPPER = "sccache"` with its comment on why the wrapper lives in mise's
  `[env]` and not in `.cargo/config.toml` (ops `docs/foundation.md`, "Compiler cache:
  sccache"). Both are keys the repo adds, so ops's check ignores them. CI's `deb` job,
  written by ops, already sets `env: false` on `mise-action`, so it builds without it.
- **`llvm-tools`.** Append it to the `rust` pin's `components`, with valycheck's comment
  on why `debug = false` needs it. This changes a value ops's check holds, so also port
  the one matching waiver from valycheck's `.ops.toml`,
  `"mise.toml:tools.rust.components"`, into a `[foundation.waivers]` table. It is the
  only waiver ported: the others are valycheck's decisions about its own code.
- **The `ops` pin.** In the same `mise.toml`, raise `ops` to the version Step 0 ran
  (see SKILL.md Step 3).
