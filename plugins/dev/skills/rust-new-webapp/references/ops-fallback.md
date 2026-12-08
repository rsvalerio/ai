# Files ops Does Not Write Yet

Each entry is a file, or part of one, that a new repo of this shape needs and
`ops init --rust --release --service` does not write. Until it does, Step 3 ports it
from the valycheck checkout. **This list is temporary by design**: every entry names the
ops task that retires it, and when that task ships the entry is deleted here, so the skill
never becomes a second source for files ops owns. What ops leaves to each repo on purpose
is not an entry: it is the skill's own choice and lives in
[workspace.md](workspace.md#profiles-and-compiler-cache).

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

## Entries

None as of ops 0.102.0.

## Retired

Checked against a fresh `ops init --rust` then
`ops init --rust --release --service --port 3000 --force` (ops 0.102.0) on the Step 1
workspace, which then passed `ops verify` and `ops qa` with the Step 3 house choices
added. Where each former entry went:

| Former entry | ops task | Now |
|--------------|----------|-----|
| `.gitignore` | TASK-2918 | Written by `ops init --rust` (append-only) |
| `trivy.yaml` | TASK-2918 | Not needed: `ops sec` passes `--pkg-relationships` itself when no `trivy.yaml` exists |
| `.ops.toml` house gates | TASK-2918 | `[cargo] locked`, `release-lint`, `default-features`, `msrv-install`, `foundation-release` and `[extend.qa]` written by ops; the `doc` composite and `doc-ids` in `verify` are stack defaults; `test-ignored` is per repo and a new repo has no ignored tests |
| `mise.toml` ops pin | TASK-2918 | ops still writes 0.77.0; raising it is a Step 3 house choice |
| `Cargo.toml` profiles | TASK-2918 | Per repo by ops's decision; Step 3 house choice |
| `mise.toml` sccache and `llvm-tools` | TASK-2918 | Per repo by ops's decision; Step 3 house choice |
| `ci.yml`, the `rust` job | TASK-2919 | Written by `ops init --rust` |
| `release.yml` | TASK-2920 | Plain `dist generate --mode=ci` output, written by `--release`; `dist plan` is the drift check |
| `Dockerfile`, `.dockerignore`, `docker.yml`, `publish-ghcr.yml` and its `publish-jobs` entry | TASK-2921 | Written by `--service` |
| `packaging/deb/`, the spec in `publish-deb-dist.yml`, `ci.yml`'s `deb` job | TASK-2922 | Written by `--service`, including `reload: false` and `env: false` |
