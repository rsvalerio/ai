# Files ops Does Not Write Yet

Each entry is a file, or part of one, that a new repo of this shape needs and
`ops init --rust --release` (ops 0.98.2) does not write. Until it does, Step 3 ports it
from the valycheck checkout. **This list is temporary by design**: every entry names the
ops task that retires it, and when that task ships the entry is deleted here, so the skill
never becomes a second source for files ops owns.

Rules for every entry:

- **Retired already?** If Step 2 wrote the file, skip the entry, keep ops's file, and say
  in the report that the entry should be deleted from this list.
- **Port, do not paste from memory.** Read the file from the checkout at the SHA Step 0
  recorded. Keep its comments: they carry the reasons.
- **Replace** `valycheck` with `<name>`, `VALYCHECK` with `<PREFIX>`, `valycorp` with
  `<owner>`, `3001` with `<port>`, and valycheck's description with `<purpose>`.
  Then reread every comment you kept: one that describes an uptime monitor (ping
  checks, monitors, alerting, SMTP, backups) is cut or rewritten, never left
  describing an app this is not.
- **File one backlog task per entry** in the new repo, Step 6: "Adopt ops's <file>
  once ops TASK-NNNN ships", labelled `ops-fallback`, so the new repo also drops its copy.

## ops TASK-2918 — house gates and baseline files

### `.gitignore`

Source `.gitignore`. Port as is; it names nothing app-specific.

### `trivy.yaml`

Source `trivy.yaml`. Port as is. Its `pkg.relationships` list stops `ops sec` matching
unpublished workspace members by name against crates.io advisories.

### `.ops.toml` house gates

Source `.ops.toml`. Append to the `.ops.toml` ops wrote, keeping ops's tables. Port the
block from the `# Pin every cargo gate` comment through `[extend.verify]`:
`[cargo] locked = true`, the `doc` composite with its `doc-public` and `doc-private`
legs, `release-lint`, `default-features`, `msrv-install`, `foundation-release`,
`[extend.qa]` and `[extend.verify]`.

Do not port `[foundation.waivers]` beyond the `llvm-tools` one the next entries need:
each other waiver is a decision valycheck made about its own code, and a new repo records
its own when it makes one. Do not port `[output]` or
`[lint_actions]`: ops wrote both.

### `mise.toml` ops pin

The house gates call ops built-ins newer than the ops floor ops writes into `mise.toml`
(`doc-ids`, `release-check`, `init --rust --release --check`), and forge's rust-ci
installs ops from that pin, so CI would run an ops that lacks them. Raise the `ops` pin
to the ops Step 0 ran. ops's check treats that pin as a floor, so this is not drift.
Retired together with the `.ops.toml` entry.

### `Cargo.toml` profiles

Source the root `Cargo.toml`. Port `[profile.release]` and `[profile.dev]` with their
comments, after the tables ops added. Not `[profile.dist]`: ops wrote it.

`[profile.dev]` (`opt-level = 0`, `debug = false`, `incremental = false`) is tuned for
build cost and leans on the next entry: incremental is off so sccache can cache the
workspace crates, and `debug = false` makes cargo strip with `rust-objcopy`, which needs
`llvm-tools`. Port the two together, never one without the other.

### `mise.toml` compiler cache and `llvm-tools`

Source `mise.toml`. Three additions to the file ops wrote, each with valycheck's comment:

- **sccache**: the `sccache` pin under `[tools]`, and `[env] RUSTC_WRAPPER =
  "sccache"` with its comment on why the wrapper lives in mise's `[env]` and not in
  `.cargo/config.toml` (ops `docs/foundation.md`, "Compiler cache: sccache"). Both are
  keys the repo adds, so ops's check ignores them.
- **`llvm-tools`**: append it to the `rust` pin's `components`, with valycheck's comment
  on why `debug = false` needs it. This changes a value ops's check holds, so also port
  the one matching waiver from valycheck's `.ops.toml`,
  `"mise.toml:tools.rust.components"`, into a `[foundation.waivers]` table. It is the
  only waiver ported: the others are valycheck's decisions about its own code.

ops's foundation leaves the compiler cache to each repo, so if TASK-2918 decides
`[profile.dev]` stays per-repo, this entry and the dev profile move into
[workspace.md](workspace.md) as the skill's own choice instead of being deleted.

## ops TASK-2919 — CI workflow

### `.github/workflows/ci.yml`, the `rust` job

Source `.github/workflows/ci.yml`. Port the header comment, `on:` (push and
pull_request on main, `paths-ignore: [".backlog/**"]`), `permissions`, `concurrency`
and the `rust` job calling `rsvalerio/forge/.github/workflows/rust-ci.yml@v1`. The
`deb` job is the next entry. The workflow's `name: CI` must stay: ops's `bump.yml`
triggers on a workflow of that name.

## ops TASK-2920 — release workflow

### `.github/workflows/release.yml`

Source `.github/workflows/release.yml`, valycheck's copy of forge's canonical file
(`templates/.github/workflows/release.yml` in rsvalerio/forge at `v1`: dist's output plus
edits marked `# forge edit N`). valycheck's copy already drops the `publish-homebrew` job
this repo does not have either. Port it as is, then check every line marked
`# forge per-repo` against this repo:

- the cargo-dist version in the installer URL equals `cargo-dist-version` in the
  `dist-workspace.toml` ops wrote — they differ when ops's template pins another
  dist than valycheck; change the URL, never ops's file;
- one `custom-publish-<job>` job, and one `needs` entry and one `if` clause in
  `announce`, per entry in `publish-jobs`: `publish-deb-dist` and, with the next group,
  `publish-ghcr`.

`dist-workspace.toml` already carries `allow-dirty = ["ci"]` from ops, which is what lets
dist accept a hand-hardened `release.yml`.

## ops TASK-2921 — container files

### `Dockerfile`

Source `Dockerfile`. Replace names, the env prefix and the port. Keep the digest pins,
and check the builder's `rust:<tag>` equals the `rust` pin in `mise.toml`. The
`HEALTHCHECK` asks `/healthz` on `<port>`.

### `.dockerignore`

Source `.dockerignore`. Port as is.

### `.github/workflows/docker.yml`

Source `.github/workflows/docker.yml`. Replace the image tag, container name and port.

### `.github/workflows/publish-ghcr.yml` and its `publish-jobs` entry

Source `.github/workflows/publish-ghcr.yml`. Replace the image
(`ghcr.io/<owner>/<name>`) and the licence label (`<license>`). Add
`"./publish-ghcr"` to `publish-jobs` in `dist-workspace.toml`: an added list item, which
ops's check allows.

## ops TASK-2922 — service .deb

### `packaging/deb/package.yml`

Source `packaging/deb/package.yml`. Keep the keys; rewrite the values: `app`, a
`description` whose first line is `<purpose>`, `maintainer` from `<author>`,
`homepage`, `section` (`web` unless another Debian section fits), `systemd-units`,
`system-user` and `state-dir`. `conffiles` lists only `packaging/deb/<name>.env`;
drop valycheck's `.toml` conffile and its `files:` example unless the app has a config
file of its own.

### `packaging/deb/<name>.service`

Source `packaging/deb/valycheck.service`. Keep `Type=exec`, the static user and group,
`EnvironmentFile=`, `StateDirectory=`, `UMask=` and the whole sandboxing block. Drop
`ExecReload` (no reload until the app has one) and the `CAP_NET_RAW` lines, leaving
`CapabilityBoundingSet=` empty: no capability by default.

### `packaging/deb/<name>.env`

Source `packaging/deb/valycheck.env`. Keep the header and two settings:
`<PREFIX>_LISTEN=127.0.0.1:<port>` and `<PREFIX>_DATA_DIR=/var/lib/<name>`, plus
`#<PREFIX>_LOG=info`. Drop every other setting: they configure valycheck features.

### `.github/workflows/publish-deb-dist.yml`, the spec

ops wrote this wrapper with the fields inline. Add valycheck's `spec:
packaging/deb/package.yml` and `runs-on: ubuntu-24.04` inputs and its header comment, so
the release and CI build the package from one spec. ops's check allows the added inputs.

### `.github/workflows/ci.yml`, the `deb` job

Source the `deb` job of `.github/workflows/ci.yml`. Replace names, paths and the port.
Keep `env: false` and `add_shims_to_path: false` on `mise-action` with their comment:
the ported `mise.toml` `[env]` sets sccache, which a fresh runner's empty cache does not
help.
In `deb-service-smoke`, `paths` lists the env file and the state directory only;
`health-url` is `http://127.0.0.1:<port>/healthz`; drop `setup` and `checks`, which
configure and probe uptime monitors; `kept-on-upgrade` is the state directory. Add
`reload: false`: the action defaults to `systemctl reload`, which fails on a unit with no
`ExecReload`.
