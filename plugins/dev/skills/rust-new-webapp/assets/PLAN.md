# {{name}}: plan

Status: draft, {{date}}.

{{name}} is {{purpose}}.

## Principles

1. **One language.** Rust end to end, so no Node toolchain, no SPA build and no WASM.
2. **Low cognitive load.** Few crates, few concepts, and boring dependencies. When unsure,
   pick the idiomatic Rust construct over a feature.
3. **Types carry the rules.** States and kinds are enums, not `type: string` plus nullable
   columns. Configuration is parsed into types once, at the edge.
4. **Single binary, single file of state.** `{{name}}` plus one SQLite file.

## Architecture

```text
                ┌──────────── {{name}} (one binary) ────────────┐
 browser ──────▶│ web: axum + maud (HTML) + htmx                │
                │        │ reads/writes                         │
                │        ▼                                      │
                │ store: sqlx/SQLite                            │
                │                                               │
                │ core: domain types and rules, no I/O          │
                └───────────────────────────────────────────────┘
```

### Frontend

Server-rendered HTML with **maud**: a compile-checked Rust `html!` macro, so templates are
ordinary Rust functions taking typed values. **htmx** for forms and partial updates.
Static assets are vendored, checksummed and embedded in the binary.

### Crates

| Crate | Holds | Depends on |
|---|---|---|
| `crates/core` | domain types and the pure rules over them | — |
| `crates/store` | sqlx SQLite, migrations, repositories | `core` |
| `crates/web` | axum routes, maud views, embedded assets | `core`, `store` |
| `{{name}}` (root) | binary: settings, wiring, graceful shutdown | all of the above |

### Config

`clap` derive with `env`, so every flag also reads from `{{PREFIX}}_*`:
`{{PREFIX}}_LISTEN` (default `127.0.0.1:{{port}}`), `{{PREFIX}}_DATA_DIR` and
`{{PREFIX}}_LOG` (tracing filter).

### Auth

Not included. Sign-in, sessions, TOTP and API tokens exist in valycheck, but whether a
new app ports them from there or they become shared crates is undecided (deferred on
2026-12-06). Until a decision is recorded below, every route is unauthenticated, so the
default listen address stays on localhost.

## Phases

| # | Delivers | Done when |
|---|---|---|
| 0 | Scaffold: workspace, ops foundation, CI, release, packaging, docs, backlog | `ops verify` + `ops qa` green on an empty workspace; repository pushed |
| 1 | {{phase_1}} | {{phase_1_done}} |

## Explicitly not doing

- Authentication, until the decision above is made.
{{not_doing}}

## Decisions

{{decisions}}
