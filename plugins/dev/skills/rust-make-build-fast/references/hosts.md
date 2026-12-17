# Host Profiles

The survey runs on two kinds of machine, and they differ in what can go wrong
before any timing is taken: where scratch space lives, which filesystem tricks
exist, which linker Rust uses, and which commands behave the same. A **host
profile** collects those differences in one place, so the rest of the skill can
say "the profile's cold base" instead of hard-coding a Linux path.

"Host profile" is not a Cargo profile. Cargo profiles are `[profile.*]` tables
and the PROF checks. Host profiles are `linux` and `macos`, and they describe
the machine.

## Choosing the profile

Step 1 picks the profile once, before anything else is measured:

```bash
uname -s                                  # Linux → linux, Darwin → macos
ops about machine --json | jq -r '.os'    # recorded alongside ("linux" on Linux)
```

`uname -s` decides. Any other answer (Windows under MSYS, a BSD) stops the run at
preflight with `unsupported host: <uname -s>`: the paths and ENV checks below have
not been worked out for it, and a survey that guesses produces numbers nobody can
compare. Record `ops about machine`'s `os` next to it. It reads `linux` on
Linux; its macOS spelling has not been checked against this file yet, so a
mismatch there is a note in the report, not a reason to stop.

The profile goes in the timing record and in the first line of the report.

## What each profile decides

| Aspect | `linux` | `macos` |
|--------|---------|---------|
| Cold base (`COLD_BASE`) | `${XDG_CACHE_HOME:-$HOME/.cache}/rust-make-build-fast` | `$HOME/Library/Caches/rust-make-build-fast` |
| ENV checks | ENV-1, ENV-2, ENV-4 | ENV-2, ENV-3, ENV-4 |
| Default linker (host target) | `rust-lld` on `x86_64-unknown-linux-gnu` since Rust 1.90; the system `cc` → `ld.bfd` on every other Linux target | Apple's `ld` (ld-prime since Xcode 15) through `cc` |
| Linker advice | See [Not findings](checks.md#not-findings) | Never recommend `lld`, `mold` or `sold`. Chromium measured ld-prime faster than `lld` for local macOS builds, so there is nothing to gain |
| Debuginfo default in `dev` | `split-debuginfo = "off"`: debuginfo goes into every object and through the linker | `split-debuginfo = "unpacked"`: debuginfo stays in the objects and the linker skips it |
| Filesystem to expect under `target/` | ext4, btrfs, xfs. **tmpfs is the hazard** (ENV-1) | APFS. No tmpfs; a RAM disk (`hdiutil`) or a synced folder is the hazard |

### Commands that differ

The skill's commands are chosen to behave the same on both profiles. When editing
the skill, keep to this list:

| Need | Use | Not |
|------|-----|-----|
| Wall clock | `python3 -c 'import time; print(time.time())'` | `date +%s.%N` (`%N` is GNU-only) |
| Date | `date -u +%F` | — |
| Sizes | `du -sk`, `du -sh`, and `targetDir.availableBytes` from `ops about machine` | `df --output`, `du -b`, `find -printf` (GNU-only) |
| File age and size sums | The `python3` snippet in [TGT-2](checks.md#tgt-2--oversized-target-directory-report-only) | `find … -printf '%s'` |
| A deadline on a command | The shell tool's own timeout | `timeout(1)`, which macOS does not ship |
| Cores, load, other builds | `ops about machine --json` | `nproc`, `/proc/loadavg`, `sysctl` |

`ops about machine` already resolves cores, load, cargo settings and the target
directory's filesystem on both profiles, so most of the survey never has to ask
which host it is on. The profile matters for the few things below that `ops` does
not cover.

## `linux`

- **ENV-1 applies.** Ubuntu, Fedora and Arch mount `/tmp` as tmpfs sized to half
  of RAM. A scratch build made with a bare `mktemp -d` lands there.
- **The linker is a machine choice.** `mold` set through `cargo.linker` /
  `cargo.rustflags` (`-fuse-ld=mold`) at user level is ENV-2 context, not a
  finding. Record it in the timing record, because it changes every link time.
- **Non-x86_64 Linux still links with `ld.bfd`.** On `aarch64-unknown-linux-gnu`,
  a link-dominated build is the one case where linker advice belongs in the report
  (never filed: the linker is per-machine configuration).

## `macos`

- **ENV-1 does not apply.** `/tmp` is a symlink to `/private/tmp` on the system
  APFS volume. Still check `targetDir.fsType`: a RAM disk shows as `hfs` or
  `apfs` on a `/Volumes/…` path with a small `totalBytes`.
- **ENV-3 applies.** XProtect scans every new or changed executable the first
  time it runs, and a Rust build makes many: every build script, every test
  binary, and the project's own binaries after each rebuild. Proc macros are
  loaded as libraries and are not affected.
- **Synced folders.** A checkout under `~/Desktop` or `~/Documents` with iCloud
  Drive "Desktop & Documents" on, or under `~/Library/Mobile Documents`, syncs
  `target/` unless Cargo excluded it. Cargo 1.96 and newer marks `target/` as
  excluded from iCloud, and every Cargo writes `CACHEDIR.TAG` for backups. On an
  older toolchain, say so in the report.
- **`jobs`.** A user-level `jobs` cap is less common here than on Linux laptops,
  but ENV-2 reads it the same way.
