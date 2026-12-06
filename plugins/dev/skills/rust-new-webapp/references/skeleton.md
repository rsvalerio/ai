# App Skeleton

Step 5, opt-in with `--skeleton`. valycheck's first week was the same for any app of this
shape: an axum server with graceful shutdown and `/healthz`, a maud layout with
embedded, checksummed assets, clap settings with an env prefix, logging to stderr, and a
store that opens SQLite and runs embedded migrations. This step ports that slice, so the
Dockerfile's `HEALTHCHECK` and CI's .deb smoke job have something to hit.

**This file names sources and what to strip; it holds no code.** valycheck keeps changing
under review waves, and a snapshot here would miss those fixes. Read each source from the
checkout at the SHA Step 0 recorded, port it, and record that SHA in PLAN.md's decisions.

Names: `valycheck` → `<name>`, `valycheck_<crate>` → `<name>_<crate>` (Rust paths use
`_`), `VALYCHECK_` → `<PREFIX>_`, `3001` → `<port>`. Comments that describe monitors,
checks, alerts or auth are cut or rewritten, never left describing another app.

## Out of scope

Sign-in, sessions, CSRF, TOTP and API tokens. Whether they are ported per app or
shared as crates is undecided (deferred on 2026-12-06), so the skeleton is an
unauthenticated app on a localhost default, and PLAN.md's Auth section says so (it does
with or without this step). Also out: Postgres, metrics, SSE, backups, the scheduler,
config files and reload. Each is a feature the new app adds when it needs it.

## Lint allowances

valycheck's code is written under the allowances in its root `Cargo.toml`, the block
under `# Pedantic and nursery lints this workspace does not hold itself to` in
`[workspace.lints.clippy]`: without `redundant_pub_crate`, `option_if_let_else` and
`similar_names` the ported web crate fails Clippy. Port that block, comments included,
into the `[workspace.lints.clippy]` ops wrote, above its `# Panics and silent
wrap-around` group. ops's check accepts it: lints a repo adds are its own. Do not port
the stricter levels valycheck sets elsewhere unless the ported code needs them.

## Dependencies

Add to `[workspace.dependencies]`, under valycheck's comment for third-party
dependencies and at the versions and base features valycheck's root `Cargo.toml`
declares: `axum`, `clap`, `data-encoding`, `maud`, `rust-embed`, `sqlx`, `tempfile`,
`tokio`, `tokio-util`, `tower`, `tower-http`, `tracing`, `tracing-subscriber`.
Nothing else: an entry nobody uses is an `ops deps` warning.

Each member enables only what the slice uses:

| Member | Dependencies | Dev-dependencies |
|--------|--------------|------------------|
| `web` | `axum` (`http1`, `matched-path`, `tokio`), `data-encoding`, `maud` (`axum`), `rust-embed`, `tokio` (`net`), `tokio-util`, `tower-http` (`trace`), `tracing` | `tokio` (`macros`, `rt`), `tower` (`util`) |
| `store` | `sqlx` (`macros`, `migrate`, `runtime-tokio`, `sqlite-bundled`) | `tempfile`, `tokio` (`macros`, `rt`) |
| root | `clap`, `<name>-store`, `<name>-web`, `tokio` (`fs`, `macros`, `net`, `rt-multi-thread`, `signal`, `time`), `tokio-util`, `tracing`, `tracing-subscriber` (`env-filter`, `fmt`) | — |

`web` does not depend on `store` yet, and nothing on `core`: the first page that reads
data adds the edge, as the crate map says. Run `cargo generate-lockfile` again after
the manifests change.

## Sources and what to strip

### `crates/web/src/lib.rs`

Port: the crate doc (rewritten), `CONTENT_SECURITY_POLICY`, `router`,
`security_headers`, `request_span`, `serve` and `healthz`.

Strip: every `mod` but `assets` and `views`, and every re-export; `AppState` and
`Latest`, so `router()` and `serve(listener, shutdown)` take no state; from the router
every `.merge(...)`, the auth, CSRF and session layers and the metrics layer; the
connect-info service (it exists for login rate limiting); the `test_support` module.

Add: a `GET /` handler that renders one page in the layout with `<name>` and
`<purpose>`, and tests for `/healthz` (`200`, body `ok`), `/` (`200`, the layout's
title) and the security headers on a page, `/healthz` and a `404`, driven with
`tower::ServiceExt::oneshot`.

### `crates/web/src/assets.rs` and `crates/web/assets/`

Port `assets.rs` whole, minus `HTMX_SSE` and every use of it. Its tests build the router
through valycheck's `test_support::state`; call `router()` instead.

Port from `assets/`: `basecoat.cdn.min.css`, `htmx.min.js`, `theme.js`, `fonts/` (both
`.woff2` files and the licence), `app.css` and `README.md`. Not
`htmx-ext-sse.min.js`. The vendored files are copied byte for byte: the checksum test
pins them.

- `app.css`: keep the header comment (rewritten), both `@font-face` rules, `:root` and
  `.dark` without the state colours (`--up` to `--none-ink`), the page layout rules
  (`html` through `.hint, .note`) and the `.site-header`, `.brand` and `.theme-toggle`
  rules. Drop everything else (badges, bars, tables, forms, charts, monitor pages).
  Keep the fonts' `?v=` values: a test checks them.
- `README.md`: drop the SSE extension's row and section, and every sentence about
  monitors, latencies or uptimes.

### `crates/web/src/views/mod.rs` and `views/layout.rs`

`mod.rs`: keep `mod layout`, the re-export of `page`, `error_page` and `not_found` and
its test. Strip the other modules, `encode`, `internal` and the time formatters.

`layout.rs`: keep `head_assets`, `page` and `nav`. Strip `Flash`, `FlashKind`,
`alert` and `no_store` (no form, no credential page yet), so `page(title, content)`
loses its flash parameter and the `#flash` slot; the SSE script tag; from `nav` the link
list and the logout form, leaving the brand and the theme toggle. The snapshot tests
need `insta`: replace them with one test asserting the head's order (theme script, the
stylesheets in cascade order, deferred htmx), the title and that content is escaped.

### `crates/store/src/lib.rs`, `error.rs`, `test_support.rs`, `database.rs`

`lib.rs`: keep `Result`, `BUSY_TIMEOUT`, `Store` over a `SqlitePool` (not the `Pool`
enum), `Store::open` as `open_sqlite` does it with `create_if_missing(true)`, and
`close`. Strip the Postgres half (`connect`, `Pool`, `LOCK_TIMEOUT`,
`STATEMENT_TIMEOUT`, `with_pool!`), `open_existing`, `ready` and its legacy rewrite,
the `store_tests!` macro, every repository module and re-export. Keep the tests
`migrations_run_on_a_fresh_database`, `reopening_is_a_no_op` and
`wal_and_foreign_keys_are_on`, as plain `#[tokio::test]`s on SQLite.

`error.rs`: keep `Error::Db` and `Error::Migrate`, their `Display` arms, the
source-less `std::error::Error` impl with its comment, and both `From` impls. Strip every
other variant, `CorruptRow` and the helpers.

`test_support.rs`: keep `fresh()` alone. Strip `TestDb`, Postgres, `Container`,
`docker` and `concurrently`.

`database.rs`: not ported. It is the SQLite-or-Postgres choice and `PostgresUrl`; with
SQLite alone the store opens a path.

`migrations/`: one `0001_init.sql` whose comment says the schema is empty until the
first feature adds its tables (`STRICT`, as valycheck's), and one harmless statement such
as `SELECT 1;`. Not valycheck's migrations.

### `src/main.rs`, `src/app.rs`, `src/config.rs`

`main.rs`: keep parsing the settings, the stderr `tracing_subscriber` with the env filter
and its comment, and the `ExitCode` mapping of `app::run`. Strip the subcommands, the
config file, the rustls provider, backups, the mailer and `--check-config`.

`app.rs`: keep `#[tokio::main] run`: create the data directory (the error names it),
open the store, register SIGINT and SIGTERM, bind the listener (errors name the
address), log `listening`, serve until a signal or the server ending, cancel the
token, drain with a deadline, close the store. The `Tasks` supervisor, `stop`'s second
signal and `NextSignal` exist for many tasks; with one server task a `select!` and a
`timeout` do it. Strip `Parts`, `Reloader`, SIGHUP, the scheduler and alerting.

`config.rs`: keep `Settings` with `#[command(version, about)]` and three settings,
`data_dir` (`<PREFIX>_DATA_DIR`, default `data`), `listen` (`<PREFIX>_LISTEN`, default
`127.0.0.1:<port>`) and `log` (`<PREFIX>_LOG`, default `info`), plus `DB_FILE` and
`LogFilter`. Strip every other setting, `Secret`, the parsers, `Retention`, `Every`,
`FileConfig` and the subcommands. Test that an invalid log filter is refused and that
the default listens on localhost.

`tests/cli.rs` stays as Step 1 wrote it: clap's `--version` prints the same line.

## Done when

- `ops verify` and `ops qa` pass.
- The binary, started with `<PREFIX>_DATA_DIR` on a temporary directory, answers
  `curl -fsS http://127.0.0.1:<port>/healthz` with `ok` and `/` with the layout page,
  serves `/assets/app.css`, creates `<name>.db`, and exits 0 on SIGTERM. Check this
  once, poll for readiness rather than sleep, and stop it after.
- Commit as `feat(web): serve /healthz and the layout page`, and file the phase-1
  `Done` child per [project-docs.md](project-docs.md#backlog).
