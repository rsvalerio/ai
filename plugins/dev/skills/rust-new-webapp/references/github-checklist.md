# GitHub Checklist

Printed at the end of the run with `<owner>`, `<name>` and `<port>` filled in. The skill
does **none** of it (contract 1): each step publishes something or grants access, and is
the user's to take. The sources are forge's `docs/consuming.md` at `v1` ("bump",
"Prerequisites", "publish-deb-dist", "publish-ghcr").

1. **Repository.** Create `<owner>/<name>`, add it as `origin`, push `main`. Until then
   no workflow runs.
2. **The GitHub App** (`my-cloud-ci`, or whichever App the key belongs to) installed on
   `<owner>/<name>` with **Contents: write** (bump commits and tags) and
   **Issues: write** (bump-failure issues).
3. **`GH_APP_CLIENT_ID`** as a repository (or organisation) variable and
   **`GH_APP_PRIVATE_KEY`** as a secret. `bump.yml` and `publish-deb-dist.yml` read
   them.
4. **A `main` ruleset**, when you add one: give the App a bypass (`bypass_mode =
   "always"`, an `Integration` actor) on every ruleset that would block a direct push,
   or every bump fails at "Push the bump as a signed commit". Require the `rust / verify`
   and `rust / qa` checks there.
5. **The apt pool.** `publish-deb-dist` commits the .debs to `rsvalerio/apt`: the App
   must be installed there with **Contents: write**.
6. **GHCR.** `publish-ghcr` pushes `ghcr.io/<owner>/<name>` with `GITHUB_TOKEN`. After
   the first release, link the package to the repository and set its visibility; GHCR
   creates it private.
7. **Actions policy.** If `<owner>` restricts which actions run, allow
   `rsvalerio/forge/*` and the SHA-pinned third-party actions the workflows use.
8. **Before the first push**, without `--skeleton`: the binary must serve
   `http://127.0.0.1:<port>/healthz`, or `docker.yml` and the CI `deb` job fail.
