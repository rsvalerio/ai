---
name: rust-new-webapp
description: Starts a new Rust web app repository in valycheck's architecture, from a project name, a one-line purpose and an empty target directory. It lays out the workspace (root binary plus pure core, store and web crates), has ops scaffold every mechanical file (gate configs, CI, release config with dist's own release.yml, container and service .deb files), adds valycheck's build profiles and compiler cache from a valycheck checkout, writes AGENTS.md with the crate map and the ops-only verification rule, a PLAN.md skeleton and a phase-0 backlog, then runs ops verify and ops qa and prints the GitHub-side checklist. An optional skeleton step ports valycheck's unauthenticated axum, maud and SQLite slice so /healthz and a layout page are served. Creates no remote repository and pushes nothing. Use when the user wants to start, bootstrap or scaffold a new Rust web app, service or server repo.
license: Apache-2.0
---

# New Rust Web App

Leave a new repository where `ops verify` and `ops qa` pass on an empty workspace and
the first feature can start, shaped like valycheck: one binary, one SQLite file,
server-rendered HTML, gates through `ops` only. There is no template repository. ops
writes the mechanical files; this skill does the parts that need judgement — the
workspace layout, the house choices ops leaves to each repo, the project documents, the
plan and the backlog.

## Invocation

Ask once, in one message, for whatever the request did not give. Never guess `owner`.

| Input | Required | Default | Used for |
|-------|----------|---------|----------|
| `name` | yes | — | Package, binary, crate prefix (`<name>-core`), system user, image name. Lowercase letters, digits and `-`, starting with a letter |
| `purpose` | yes | — | One line: `description` in Cargo.toml, README, PLAN.md, the .deb |
| `target` | yes | — | The new repository's directory. Absent, or empty |
| `owner` | yes | — | GitHub owner: `repository`, `homepage`, the GHCR image, the changelog |
| `author` | no | `git config user.name` `<user.email>` | `[workspace.package] authors`, the .deb maintainer |
| `license` | no | `Apache-2.0` | `[workspace.package] license`, `LICENSE` |
| `port` | no | `3000` | The default listen address `127.0.0.1:<port>`, passed to `ops init --port` |
| `env prefix` | no | `name` upper-cased, `-` → `_` | Every setting's environment variable, `<PREFIX>_LISTEN` |
| `valycheck` | no | `~/projects/valycheck` | The checkout the build profiles, the compiler cache and the skeleton are ported from |
| `--skeleton` | no | off | Run [Step 5](#step-5--app-skeleton---skeleton-only) |

## Purpose

- A workspace laid out per valycheck's crate map, which lands in the new `AGENTS.md`
- Every file ops can scaffold comes from `ops init`, never from this skill or a copy
- What ops deliberately leaves to each repo (the build profiles, the compiler cache) is
  ported from valycheck as this skill's choice; a file ops does not write yet would be
  ported too, tracked by the ops task that retires it (none as of ops 0.102.0)
- `AGENTS.md`, `CLAUDE.md`, `plans/PLAN.md`, `README.md`, `LICENSE` and a phase-0
  backlog, so the next session starts from written decisions
- Both gates run and reported; the GitHub-side setup listed, not done

## Execution Contract (MUST follow)

1. **Nothing leaves the machine.** No `gh repo create`, no `git remote add`, no
   `git push`, no secret or variable set, no ruleset. The GitHub side is a printed
   checklist ([Step 8](#step-8--report)).
2. **Never write outside `target`.** The valycheck checkout is read-only: `git -C`,
   `cat` and `Read` only.
3. **Never restate a file ops writes.** If `ops init` wrote it, it stays as ops wrote it
   (per-repo values aside, where ops's own check allows them). A gate that fails on an
   ops-written file is reported, not patched around.
4. **Never write into a non-empty `target`.** Stop and say so; do not merge into an
   existing tree.
5. **Gates only through ops.** `ops fmt`, `ops verify`, `ops qa`; no raw `cargo build`,
   `test`, `clippy` or `fmt`. The one raw cargo call is `cargo generate-lockfile`, which
   no gate does.
6. **Report what ran.** The report names each gate and what it said. Never "verified"
   for a gate that did not run.

## Process

### Step 0 — Preflight

```bash
ops --version        # must be 0.102.0 or newer
dist --version       # cargo-dist: ops runs `dist generate` to write release.yml
mise --version
cargo --version      # any; mise installs the pinned toolchain in Step 2
git --version
ls -A "$TARGET" 2>/dev/null   # must print nothing (absent or empty)
```

- **ops 0.102.0 or newer.** `ops init --rust --release --service` scaffolds the CI
  wrapper, the release config with `release.yml` as plain `dist generate` output, the
  container files and the service .deb (0.102.0). Older, or missing: stop and say so.
- **dist, mise, cargo, git** missing: stop and say so. Without `dist` ops writes no
  `release.yml`.
- **`target` not empty**: stop (contract 4).
- **The valycheck checkout.** Needed for [Step 3](#step-3--house-choices-and-files-ops-does-not-write)
  and [Step 5](#step-5--app-skeleton---skeleton-only). It is valycheck when
  `git -C <path> rev-parse HEAD` works and its root `Cargo.toml` has
  `name = "valycheck"`. Record the short SHA: the report names it, since valycheck keeps
  changing under review waves. If it is missing, ask for the path once. If the user says
  to go without it, Step 3's ports and Step 5 are skipped and the report lists every file
  they would have written.

### Step 1 — Workspace

`git init -b main` in `target`, then write the workspace per
[workspace.md](references/workspace.md): the root manifest with `[workspace]`,
`[workspace.package]` and the members in `[workspace.dependencies]`, the three member
crates and the smoke test.

**Before Step 2**: `ops init --rust` writes the lint policy as `[workspace.lints]` only
when the manifest already has a `[workspace]` table. Run it on a bare package and it
writes `[lints]`, which the members cannot inherit.

### Step 2 — Mechanical files through ops

```bash
ops init                     # .ops.toml (output, [backlog]) and .backlog/tasks/
ops init --rust              # foundation: mise.toml, gate configs, ci.yml, house gates
mise trust && mise install   # before the release render: it runs dist through mise
# add rust-version = mise.toml's rust pin to [workspace.package] (workspace.md)
ops init --rust --release --service --port <port> --force
cargo generate-lockfile      # every gate runs --locked
```

The order is load-bearing. The release render runs `dist generate --mode=ci` to write
`release.yml`, and that fails while `mise.toml` is untrusted, so `mise trust` comes
between the two renders. And `ops init --rust` writes `clippy.toml`'s `msrv` only when
`rust-version` is already set, which `ops msrv` in `qa` needs. Nothing but ops output
exists yet, so `--force` overwrites nothing of this run's. Always pass `--port`: ops
defaults to 8080, and the port lands in the `Dockerfile`, `docker.yml`, the .deb's env
file and CI's `deb` job.

Between them the two renders write `clippy.toml`, `deny.toml`, `rustfmt.toml`,
`.config/nextest.toml`, `mise.toml`, `.gitignore`, the `[workspace.lints]` policy,
`.github/workflows/ci.yml` (forge's rust-ci plus the `deb` job), the house gates in
`.ops.toml` (`[cargo] locked`, `release-lint`, `default-features`, `msrv-install`,
`foundation-release`, `[extend.qa]`, `[lint_actions]`), `cog.toml`,
`dist-workspace.toml`, `.github/dist-build-setup.yml`, `[profile.dist]`,
`[package.metadata.dist]`, `.github/workflows/release.yml`, `bump.yml`,
`publish-deb-dist.yml`, `publish-ghcr.yml`, `docker.yml`, `Dockerfile`, `.dockerignore`
and `packaging/deb/` (`package.yml`, `<name>.service`, `<name>.env`). Keep its output:
the report lists what it created.

**`release.yml` is dist's output.** Never edit it. A release change goes into
`dist-workspace.toml` and is regenerated with `dist generate --mode=ci`; `dist plan`,
which `ops init --rust --release --check` runs, fails when the two disagree.

The backlog configuration is the `[backlog]` table `ops init` writes into `.ops.toml`;
do not add a `backlog.config.yml` beside it.

### Step 3 — House choices and files ops does not write

What ops leaves to each repo on purpose, this skill's choice, per
[workspace.md](references/workspace.md#profiles-and-compiler-cache):

- **The `ops` pin in `mise.toml`.** ops writes a floor (0.77.0) that predates the house
  gates it scaffolds, and forge's rust-ci installs ops from that pin, so CI would run an
  ops without `init --rust --release --check`. Raise it to the ops Step 0 ran. The pin
  is a floor to ops's check, so this is not drift. Needs no checkout.
- **`[profile.release]`, `[profile.dev]`, sccache and `llvm-tools`**, ported together
  from the valycheck checkout.

Then port each entry in [ops-fallback.md](references/ops-fallback.md), if any, replacing
valycheck's names and values with this repo's as that file says. As of ops 0.102.0 it
has none.

- **An entry whose file ops already wrote in Step 2 is retired.** Skip it, keep ops's
  file, and say in the report that the entry should be deleted from `ops-fallback.md`.
- For each entry ported, file one backlog task in the new repo
  ([Step 6](#step-6--backlog)) so the port is replaced by `ops init` once its ops task
  ships, instead of drifting from forge.
- Skipped for want of a checkout: list what was not written in the report.

### Step 4 — Project documents

Write `AGENTS.md`, `CLAUDE.md`, `plans/PLAN.md`, `README.md` and `LICENSE` per
[project-docs.md](references/project-docs.md), from the templates in `assets/`.
`AGENTS.md` must carry the crate map and the ops-only verification rule; they are what
keep the next agent from hand-rolling cargo or adding a crate edge silently.

### Step 5 — App skeleton (`--skeleton` only)

Opt-in. Port valycheck's unauthenticated slice — axum server with graceful shutdown and
`/healthz`, maud layout with embedded, checksummed assets, clap settings with the env
prefix, logging to stderr, a store that opens SQLite and runs embedded migrations — per
[skeleton.md](references/skeleton.md). It names the source files and what to strip; the
code comes from the checkout, never from this skill. Sign-in, sessions, TOTP and API
tokens are out: record that in PLAN.md as skeleton.md says.

Without it the scaffold still ends green, but the image's `HEALTHCHECK` and CI's .deb
smoke job have no `/healthz` to hit. Step 6 then files serving `/healthz` as phase 1's
first task, and the report says those two CI jobs fail until it lands.

### Step 6 — Backlog

Through `ops backlog task create --plain`, never by writing task files. Per
[project-docs.md](references/project-docs.md#backlog): a phase-0 parent whose children
record what this run did (`Done`) and what is left (`To Do`: the GitHub repository,
and one task per ported fallback entry), then one parent per further phase in PLAN.md.

### Step 7 — Gates

```bash
ops fmt                   # formats the Rust this run wrote
ops end-of-file-fixer     # and normalises what the ports and templates left
ops trailing-whitespace
ops verify
ops qa
```

A failure in a file this run wrote (workspace, docs, ports, skeleton) is fixed and the
gate run again. A failure in a file `ops init` wrote is reported as is (contract 3).
Record each gate's last line (`Done n/n` or the failing step).

Then commit locally, in groups shaped like valycheck's own phase 0:
`chore(workspace): scaffold cargo workspace`, `build(tooling): add ops foundation, release
config and gates`, `ci: run ops verify and ops qa, release with forge`, `docs: add licence,
README, AGENTS.md, CLAUDE.md and plan`, `chore(backlog): file phase 0`, and with
`--skeleton` `feat(web): serve /healthz and the layout page`. No AI attribution in any
message. Never push (contract 1).

### Step 8 — Report

Print, in this order:

1. **Created** — the target path, the valycheck SHA ported from, the files by origin:
   `ops init`, ported from valycheck (house choices; fallback entries with the retiring
   ops task), written by this skill.
2. **Gates** — `ops verify` and `ops qa`: what each reported.
3. **Not done** — fallback entries skipped, retired entries to delete from
   `ops-fallback.md`, and, without `--skeleton`, the CI jobs that need `/healthz`.
4. **GitHub checklist** — from [github-checklist.md](references/github-checklist.md),
   with this repo's names filled in. Printed only; none of it is done.

## References

- [workspace.md](references/workspace.md) — root manifest, member crates, smoke test,
  build profiles and compiler cache
- [ops-fallback.md](references/ops-fallback.md) — files ops does not write yet, each with
  the ops task that retires it (none as of ops 0.102.0), and where the retired entries went
- [project-docs.md](references/project-docs.md) — AGENTS.md, CLAUDE.md, PLAN.md, README,
  LICENSE and the phase-0 backlog
- [skeleton.md](references/skeleton.md) — the optional app slice ported from valycheck
- [github-checklist.md](references/github-checklist.md) — the GitHub-side setup, printed
  at the end
- [assets/AGENTS.md](assets/AGENTS.md), [assets/PLAN.md](assets/PLAN.md) — templates for the new
  repo's two key documents
- [OpenAI agent metadata](assets/openai.yaml) — Optional agent configuration for compatible runtimes
