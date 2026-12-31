# Measurement Method

How the survey times things, and what it records alongside every timing. A
build timing is slow to take and noisy to read. A number with no date, no
machine state and no command attached cannot be compared with anything, so the
rules below are about making every number comparable.

## The record that goes with every timing

Every timing in a task or in the report carries this record. Most of it comes
from one `ops about machine --json` call, taken before the timing and again
after it for the load. That command is portable to macOS, and it resolves
`jobs`, the wrapper and the target dir across every cargo config layer and the
environment, naming the source of each:

| Field | Source |
|-------|--------|
| Date | `date -u +%F` |
| Host profile | `linux` or `macos`, from Step 1 ([hosts.md](hosts.md)) |
| Command | The exact cargo invocation, including any `--config` override |
| Wall time | `python3 -c 'import time; print(time.time())'` before and after. Not `date +%s.%N`, whose `%N` is GNU-only (macOS prints a literal `N`), and not `time`, whose output format differs between shells. Capture the build's exit code right after it (`cmd; rc=$?`), before the second timestamp overwrites `$?` |
| Load | `loadAverage[0]` at the start and at the end |
| Cores | `cores` |
| Jobs | `cargo.jobs.value`, or `default` when absent, plus `cargo.jobs.source` |
| Wrapper | `cargo.rustcWrapper.value`, or `none` |
| Incremental | `cargo.incremental.value`, or the `dev` entry of `cargo.incrementalProfiles` when it is `profile` |
| Target dir | `targetDir.path` and `targetDir.fsType` |
| Toolchain | `cargo --version` |

Write it in one line, for example:
`2026-09-26 · linux · 16 cores, jobs=2 · load 2.9→7.4 · sccache on · /home ext4 · cargo 1.98.0`.

**Other builds decide it before load does.** Before every timing, check
`buildProcesses` in the same output, at a moment when none of your own builds
is running.

Any other build running means every timing you take is **loaded**, even when
the load average looks low. A build capped at `jobs=2` barely moves the load
on 16 cores. That is exactly how the ops/dbsec eval ran alongside another
session's cold event0 benchmark without its load check ever tripping. Wait
for the other build to finish, or mark the timings.

**Load decides whether a number can be trusted.** If the 1-minute load at the
start is above half the core count, mark the timing **loaded**. It still goes
in the task, but it cannot back a trade-off recommendation. Wait for the load
to drop, then take the measurement again, or say in the task that it is
unreliable. Do not scale a loaded number by some correction factor. There is no
honest factor to use.

## Default mode: cheap probes only

The default mode reads files and runs commands that finish quickly on a warm
target directory. It **never runs a cold build**. A cold event0 build took more
than 30 minutes under load, and a survey nobody can afford to run gets skipped.

| Probe | Command | Feeds |
|-------|---------|-------|
| Machine | `ops about machine --json` | the timing record, ENV-1, ENV-2, CACHE-1 |
| Profiles, config | Read the root `Cargo.toml` and the files in `cargo.configFiles` | PROF-*, CACHE-1 |
| Gates | `ops explain <gate>… --json`, `Makefile`/`justfile`, `.github/workflows/*.yml` | TEST-*, GATE-* |
| nextest | `.config/nextest.toml`, `cargo nextest --version` | TEST-1, TEST-4 |
| Runner comparison | See below, after the warm build | TEST-1 |
| Members | `ops about crates --json` | PROF-5 |
| Graph | `ops about dependencies --duplicates --json`; `cargo metadata --locked --format-version 1` for the transitive count | DEP-1, PROF-1 |
| Unused deps | `cargo machete` or `cargo shear`, if installed | DEP-2 |
| Disk | `du -sh target`, then `du -sh target/*/` separately, `targetDir.availableBytes`, the stale share (TGT-2) | TGT-2 (report-only) |
| Cache | The `sccache` object of `ops about machine --json`, before and after the warm build | CACHE-1 |
| Warm build | See below | PROF-4, GATE-3, DIRTY-1 |
| Build scripts | See below | DIRTY-2 |
| Ping-pong | See below | TGT-1, GATE-3 |

### Warm build

Run it in the project's own `target/`. That directory is a cache that git
ignores, so building into it leaves the repository byte-identical, and a warm
number has to come from a warm directory. Run the command the per-edit gate
runs (usually `cargo build --workspace --all-features --all-targets --locked`),
with `--timings` added, **twice**:

1. The **catch-up** run brings `target/` up to date with HEAD. Record its wall
   time and the dirty/total unit counts from the report. This is not a finding.
   In ops, a checkout a few commits behind took 134s to rebuild 63 of 418
   units, and that number describes when someone last built, not the
   workspace.
2. The **no-op** run should finish in a second or two. If it rebuilds
   anything, run the same command once more with `-vv` added, and read the
   `Dirty <crate> v<version> (<path>): <reason>` lines from stderr. `-vv`
   changes no fingerprint. Still dirty on that third run means something
   invalidates the build every time:
   [DIRTY-1](checks.md#dirty-1--the-no-op-build-is-not-a-no-op). Clean means a
   one-off, which is not a finding.

   | Reason on the `Dirty` line | Cause |
   |---------------------------|-------|
   | `the env variable X changed` | Invocations that share `target/` run with different environments: a gate step's `env`, an editor's check against a terminal build |
   | `the file … has changed` | A generated file, or a build script that watches a file it writes |
   | `the file … is missing` | A `rerun-if-changed` path that does not exist. Cargo reruns the script on every build |
   | `the precalculated components changed` | A build script with no rerun rules, in a package where some file changed. On a no-op build, usually the script itself writing into the package instead of `OUT_DIR` |
   | `the dependency … was rebuilt` | Nothing of its own. Follow that crate to the first one whose reason is a row above |

   On an older cargo the line names the unit without a reason.

   A clean no-op does not clear a build script that has no rerun rules: it
   reruns only after a file in its package changes. The
   [build-script probe](#build-script-probe) finds those.

**If the catch-up run compiles nothing** (0 dirty units, which is normal for a
checkout someone built recently), no unit has a timing. Since cargo 1.99 the
report lists only units that actually ran, so `UNIT_DATA` is an empty array
(older cargo listed every unit at 0.0s). Either way there is no list of
slowest units or per-unit cost for this run.
Record that as **unmeasured — target was up to date**, and let every
unit-level cost wait for `--measure-cold`. Do not force a rebuild by touching a
source file, because that modifies the tree. Do not quote an older report
left in `target/cargo-timings/` as this run's measurement either: it was taken
at another commit, under another load. You may mention it in the report with
its own timestamp and dirty-unit count, labelled as historical.

When a run compiled something, read the per-unit timings from **its own**
report: the path on that run's `Timing report saved to` line. The newest file in
`target/cargo-timings/` may belong to a later run or another build. The HTML
embeds the units as a JSON array:

```bash
python3 - "<the saved report path>" <<'EOF'
import json, re, sys
html = open(sys.argv[1]).read()
units = json.loads(re.search(r'const UNIT_DATA = (\[.*?\]);\n', html, re.S).group(1))
for u in sorted(units, key=lambda u: -u["duration"])[:15]:
    print(f'{u["duration"]:7.1f}s  {u["name"]} {u["version"]} {u["target"].strip()}')
ran = [u for u in units if u["duration"] > 0]
if ran:
    print(f'span {max(u["start"] + u["duration"] for u in ran) - min(u["start"] for u in ran):.1f}s')
EOF
```

As of cargo 1.100 (checked 2026-12-13, regex above unchanged), the fields you
can use are:

- `name`, `version`, and `start` and `duration` in seconds.
- `target`, a display string with quotes and a `(test)` suffix, such as
  `ops_core "lib" (test)`. Strip it before printing.
- `sections`, which is `null` for most units and otherwise holds only
  `frontend` and `codegen`. **There is no link section**: [Link time](#link-time)
  takes it from rustc instead.

`mode` is always `todo` or `run-custom-build`, so it is useless. The format is
internal to Cargo. If the regex stops matching after a toolchain upgrade,
report the wall times alone and say the per-unit breakdown was unavailable.
Do not guess.

### Link time

The `--timings` report cannot separate linking from codegen. When the report
is about to say something about the linker
([Not findings](checks.md#not-findings)), take the linker's share from rustc's
own pass timings for one final unit:

```bash
RUSTC_BOOTSTRAP=1 cargo rustc --bin <name> --locked -- -Ztime-passes 2>&1 \
  | rg '^time:.*\s(run_linker|total)$'
```

`-Z` flags need nightly. `RUSTC_BOOTSTRAP=1` keeps the user's stable toolchain;
`cargo +nightly` would rebuild every unit under another compiler. The command
recompiles that one unit into the project's `target/` and leaves the others
fresh, and the next ordinary build compiles it once more. `run_linker`
against `total` is the linker's share of that unit.

### Build-script probe

For DIRTY-2, after the warm build. List the members' build scripts; with none,
stop here:

```bash
cargo metadata --locked --no-deps --format-version 1 \
  | jq -r '.packages[] | .name as $p | .targets[] | select(.kind | index("custom-build")) | "\($p) \(.src_path)"'
```

Judge each script by what it **printed**, not by its source: a helper crate can
emit the rules, and a comment or an inactive branch can mention them. Its output
is under `<target dir>/<profile dir>/build/`, with the target directory from
`ops about machine`. The profile directory is `debug` for `dev` and `test`,
`release` for `release` and `bench`, and the profile's name for a custom one. A
`<triple>/` level comes before it when the build passed `--target`:

- cargo 1.100 and newer: `<package>/<hash>/run/stdout`
- older: `<package>-<hash>/output`

Any `cargo:rerun-if-` or `cargo::rerun-if-` line clears that script. Several
hashes are several configurations or stale builds. If they disagree and the warm
build did not just run the script, report it as undecided and do not file. An
**empty** file means the script printed no rules, so DIRTY-2 fires. Only when the
file is **missing** read the source instead, and report without filing.

The cost is the `build-script (run)` unit plus the crate's own unit, from a
`--timings` report this run produced. Call it an **upper bound per non-source
edit**: those units also run when a source file changes, which rerun rules do not
save, and a cold unit takes longer than an incremental one.

### Ping-pong probe

For two cargo invocations A and B that share a target directory (the two doc
builds, `clippy` and `clippy-default`, `build` and a `--release` lint):

1. Run A, so it is warm.
2. Run B.
3. Run A again, and time it.

If step 3 is close to a no-op, the two coexist. If it rebuilds, B evicted A's
output, and the cost of step 3 is paid on every alternation: that is TGT-1.
Step 2's time tells you whether B has a GATE-3 problem: the first time B runs
it pays for a full second fingerprint.

### Runner comparison

Times the test suite under `cargo test` and under nextest, for TEST-1. It runs
tests and builds nothing, so it belongs to the default mode, but only when the
warm build left both runners' binaries in `target/`. Three conditions, in
order. The first two are read from what the survey already has; the third
confirms them:

1. `cargo nextest --version` works.
2. The warm build covered the test targets: it ran with `--all-targets` and
   the same feature flags as the gate's test step (`steps[].args` in
   `ops explain`), and PROF-2 did not fire, so `test` compiles as `dev` does.
3. `--no-run` under each runner prints no `Compiling` line:

   ```bash
   cargo test <the gate step's args> --locked --no-run 2>&1 | grep -c '^ *Compiling'       # 0
   cargo nextest run <the stack `next` step's args> --locked --no-run 2>&1 | grep -c '^ *Compiling'   # 0
   ```

If condition 1 or 2 fails, do not run `--no-run`: it would start the build the
default mode promises not to run. Record **unmeasured — run with
`--measure-cold`** and name the condition. If condition 3 compiles something
after 1 and 2 held, the build has already happened. Record its wall time as a
catch-up, which is not a finding, and carry on.

Then time what the gate runs today against what `gate-nextest` would put in
its place, each with the gate's own arguments:

| Side | Command |
|------|---------|
| Today | The gate's test step, for example `cargo test --workspace --all-features` |
| After | The stack's `next` step, plus `test-doc` when the template would add it |

Every run has a deadline of five minutes, set as the timeout of the command
that runs it. A side that reaches it is stopped and has no time: record
**unmeasured — the suite exceeds the default-mode deadline**, do not run the
other side, and leave the comparison to `--measure-cold`, which has no
deadline. The default mode stays cheap, and a hung test cannot hold the survey.

Run the first side once. A run over 60 seconds is taken once per side and
marked **single run**. Anything shorter is taken three times per side, and the
median is reported, per the [noise](#noise) rule. Both sides carry the timing
record.

A side that fails has no comparable time. Record the failing test names and
leave the cost **unmeasured**. Check `git status --porcelain` afterwards, as
after any gate run: a suite that writes into the tree is reported, not cleaned
up.

The task records both medians. They are what Step 9 compares the gate against
after `--apply`.

## `--measure-cold`: the opt-in cold measurement

This is the only mode that runs a cold build, and it runs one only for the
checks that need it: PROF-1 to PROF-4, and TEST-1 when its
[runner comparison](#runner-comparison) needs the test binaries built first.
PROF-3 is evaluated nowhere else. List those checks first,
state in the report how many cold builds they will take, and then run them.
Each one costs as much as the project's full cold build.

### Cold target directory

**Never under `/tmp` and never on tmpfs.** `mktemp -d` defaults to `TMPDIR`,
which is often a tmpfs sized to a fraction of RAM. A cold all-features build
filled event0's 16 GB `/tmp`, and cargo exited 101 without printing a compile
error. Use a directory on real disk, and check it before using it:

```bash
COLD_BASE="<the profile's cold base>"   # linux: ${XDG_CACHE_HOME:-$HOME/.cache}/rust-make-build-fast
                                        # macos: $HOME/Library/Caches/rust-make-build-fast
mkdir -p "$COLD_BASE"
COLD="$(mktemp -d -p "$COLD_BASE")/target"   # cargo creates the leaf itself, with CACHEDIR.TAG
CARGO_TARGET_DIR="$COLD" ops about machine --json | jq '.targetDir'
# .tmpfs must be false; .availableBytes must exceed the fresh target/debug size, with margin
```

`ops about machine` reports the filesystem of whatever `CARGO_TARGET_DIR`
points at, on Linux and macOS alike. State `fsType` in the timing record.
Delete `$COLD` when the run ends, whether it succeeded or failed, with
`cargo clean --target-dir "$COLD"`, then `rmdir` its empty parent. It is tens
of gigabytes that belong to nobody. Since cargo 1.97, `cargo clean` refuses a
directory without a valid `CACHEDIR.TAG`, so a wrong variable cannot delete
anything else. That is also why `$COLD` is a leaf **inside** the `mktemp -d`
directory: Cargo writes `CACHEDIR.TAG` only into a target directory it creates
itself, and refuses to clean the `mktemp -d` directory directly (checked on
cargo 1.100). If `cargo clean` refuses anyway, report the path and its size,
and do not remove it some other way.

### Cold means cold

- **Turn the compiler cache off**: set `RUSTC_WRAPPER=` and
  `CARGO_BUILD_RUSTC_WRAPPER=` to empty. A "cold" build with a warm sccache
  measures the cache, not the compiler. If the user asks for the cached number
  as well, take it as a separate labelled measurement.
- **Keep the user's `jobs` setting** and record it. The point is to measure
  what the user will experience. If the cap distorts the result (ENV-2), say
  so in the report. Don't remove the cap on your own initiative.
- **Measure variants with `--config`, never by editing a file.** For example:
  `cargo build … --config 'profile.dev.package."*".opt-level=0'`. The
  repository stays byte-identical, and the override is written in the command
  field of the timing record, where it can be reproduced exactly.
- **Each variant starts from an empty target directory.** Give each variant
  its own `$COLD`, made as above. A variant that reuses the previous
  variant's artifacts is not cold.

### Both sides of a trade-off

A trade-off finding needs two measurements, one for each side:

| Check | Build side | Other side |
|-------|-----------|------------|
| PROF-1 | Cold build, project setting vs `opt-level=0` for dependencies | Test suite wall time under each build (`cargo nextest run`, already built) |
| PROF-2 (opt-level) | `nextest run --no-run` after a warm `build`, project vs aligned | Test suite wall time under each |
| PROF-3 | Cold build wall time and `du` of `target/`, full vs `line-tables-only` | Not measurable; name what the debugger loses |
| PROF-4 | Warm rebuild of one workspace crate, project vs dev defaults | Test suite wall time under each |
| CACHE-1 | Hit rate before and after, from sccache stats | Not measured locally. The cost is incremental rebuilds, which the survey does not touch the source to trigger |

Put the numbers in the task as a two-column comparison under the same timing
record. If one side is missing because the mode was not requested, write
**unmeasured** and say which flag measures it. Don't fill it with an estimate.

### Noise

Take a cold build once. They are too slow to repeat, which is why the load
record matters. Take a warm timing of a few seconds three times and report the
median. Differences smaller than 10% of the larger number, or smaller than two
seconds, are noise: do not file a finding on them.
