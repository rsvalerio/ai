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

## Profiles

`[profile.dev]` and `[profile.release]` are a fallback entry, not part of this layout:
see [ops-fallback.md](ops-fallback.md#cargotoml-profiles), with the sccache and
`llvm-tools` additions to `mise.toml` the dev profile depends on.
