# Developing release-tools

```bash
just build    # uv sync: pytest, ruff, ty, prek, git-cliff, cyclonedx-py, shellcheck
just lint     # every hook: ruff, ty, actionlint (+ shellcheck), workflow and action schemas
just test     # the release package, cliff.toml, the actions, and that the examples match
just test -n 0   # the same, serially: for a debugger (-s, --pdb) or readable output
```

`just test` runs the tests in parallel (pytest-xdist: `-n auto` is in the addopts of
`pyproject.toml`), about four times faster than serially; extra arguments go to pytest, and
a later `-n` overrides the default.

ruff and ty have one pin each, in `pyproject.toml` and `uv.lock`, which Dependabot's `uv`
ecosystem bumps: `just fmt`, `just typecheck` and `just lint` all run those versions. The
ruff and ty hooks of `prek.toml` are `local` hooks that call `uv run --no-sync`, like the
others of this repository that need the project's tools, so run `just build` before
`just lint`. `shellcheck-py` is still pinned twice, in `pyproject.toml` (for the tests)
and in the `actionlint` hook of `prek.toml`, because that hook installs its own
environment: change both together.

- `tests/test_release.py` covers each command of the `release` package
  (`tests/test_cli.py` its entry points and help);
  `tests/test_release_e2e.py` drives whole release flows (two series; alphas, betas,
  candidates and two release lines with the changelog on `main`) the way `release.yml`
  and `backport.yml` do, against a scratch repository with a local bare `origin` and a
  stand-in for `gh`; `tests/test_release_pr.py` runs its `release-pr` command, and
  `tests/test_changelog_pr.py` its `changelog-pr` command (the changelog PR into `main`:
  the merge with the bypass, the fallback to auto-merge, the deletion of the branch and
  the re-runs); `tests/test_workflows.py` checks that the workflows only read outputs
  the package writes and pass its commands their arguments, and runs the Migration
  notes check of `pr-checks.yml`, whose pattern for a
  section that says there is nothing to migrate must be the one of `cliff.toml`.
- `tests/test_cliff.py` runs git-cliff 2.14.2 on scratch histories: gitmoji stripping,
  migration notes (and sections that say there is nothing to migrate), blank lines, ignored pre-releases, two release lines, `--current`,
  `--prepend`, and a squash commit body wrapped at 72 columns whose PR description is
  intact.
- `tests/test_descriptions.py` covers `release/descriptions.py` (the PR descriptions that
  replace the commit bodies in git-cliff's context) against a fake GitHub API: a `gh`
  stand-in in `tests/conftest.py` that answers `gh api graphql` from canned pull requests
  and records the queries. `release-pr` and the `release-notes` action tests use it too.
- `tests/test_actions.py` shellchecks the composite actions and runs them with stand-ins
  for `gh` (its `api` answers a list of releases, filtered with the system's `jq`, and
  records the calls) and git-cliff from the dev dependencies on `PATH`, standing in for
  `taiki-e/install-action`. The `release-notes` action runs on scratch histories: a final
  release gets the section of `CHANGELOG.md` at its tag, hand edits included, or
  git-cliff's notes and a warning when there is none. The `sbom` action runs for real, with uv and the
  cyclonedx-py of the dev dependencies, on a project without dependencies, and
  `license-check` with a stand-in for grant, or with grant itself when it is on `PATH`
  (ten tests of the real policy, skipped without it; see [grant](#grant-and-ci)).
  The `actions` job of CI runs both on release-tools itself.
- `tests/test_examples.py` checks that docs/adopting.md, the `examples/` and the dogfooding
  stubs agree, that the stubs pass what the reusable workflows declare, and that every
  reference uses the same release-tools tag and git-cliff version.
- `tests/test_leaks.py` checks that no tracked file holds an AWS account ID, ARN or
  endpoint, or names an `Algorithmiq/` repository other than the public ones.
- `tests/test_repository_setup.py` runs the jq of docs/repository-setup.md, step 8, on
  sample rulesets: it adds only what is missing, so a second run changes nothing.
- `tests/test_skill.py` checks the agent skill in `skills/adopt-release-tools/`: its
  frontmatter, the major version it is written for, that every release-tools path
  and heading it reads exists, and that it stops for the admin and hands over only
  literal commands.

On Nix, `nix develop` (or [direnv](https://direnv.net) with the tracked `.envrc`) gives a
shell with Python 3.12, uv, just and git; run the same commands inside it. The tools
still come from `uv.lock`, so on NixOS their binary wheels need
[nix-ld](https://github.com/nix-community/nix-ld). Refresh the pinned nixpkgs with
`nix flake update`.

Requires Python 3.12 or later: the `release` package runs on the runner's
system Python (`python3 path/to/release <command>`) and only uses the standard
library. `release/__main__.py` checks the version before it imports the package, so an
older `python3` stops with an `::error::` that says so: keep that file parseable by
older Pythons. The jobs of the reusable workflows run on `ubuntu-slim`, whose Python
is 3.12: keep the package working there, and keep each job under its 15-minute limit. `python3 release --help` lists its commands.

## grant and CI

The tests of `actions/license-check/policies/open-source.yaml` against the real
[grant](https://github.com/anchore/grant) are skipped when `grant` is not on `PATH`. To
run them locally, install the pinned version the way the action does and put it on `PATH`:

```bash
export RUNNER_OS=macOS RUNNER_ARCH=ARM64 RUNNER_TEMP=$(mktemp -d) GITHUB_PATH=$(mktemp)
bash actions/license-check/install-grant.sh   # Linux-X64, Linux-ARM64, macOS-X64 or macOS-ARM64
export PATH="$RUNNER_TEMP/grant:$PATH"
```

`actions/license-check/install-grant.sh` holds the grant version and the SHA-256 of each
archive, and is the only place that does: the first step of the `license-check` action and
the `test` job of `ci.yml` both run it. Bump grant there, with the checksums of the new
release.

The `test` job of `ci.yml` sets `REQUIRE_GRANT=1`: with it, a missing grant fails those
tests instead of skipping them, so they cannot quietly stop running in CI.
`nix.yml`, which also runs `just test` but installs no grant, doesn't set it and keeps
skipping them.

The `test` job is a matrix of Python 3.12 (`.python-version`, the check that keeps the
name `test`) and the newest Python, 3.14, because the package runs on the runner's own
`python3`: the 3.14 check is named `test (Python 3.14)`. Both check out the full history and the
tags (`fetch-depth: 0`), for the tests that read files at a release tag such as `v1.7.0`. To
try another Python locally without touching `.venv`, use a separate environment:
`UV_PROJECT_ENVIRONMENT=/tmp/venv314 uv sync --python 3.14`, then the same variable with
`uv run --no-sync pytest`.

## PR descriptions in the changelog

`release/descriptions.py` puts the description of each squash commit's PR in place of the
commit body, because the web UI wraps the body (see [Caveats](caveats.md)). Both callers
run git-cliff the same way: `git cliff --unreleased --tag vX.Y.Z --context` writes the
changelog context as JSON, `pr_descriptions` (or `release pr-descriptions`, as a filter)
sets each commit's `raw_message` to its title, a blank line and the description, and
`git cliff --from-context` renders it with the same `cliff.toml`. `release-pr` renders
the file twice (`--unreleased --prepend CHANGELOG.md` for the file, `--strip header` for
the PR body); the `release-notes` action pipes the context for a pre-release.

- **Which commits.** Every commit whose message ends with `(#N)`, as `cliff.toml` prints
  the Migration section of every entry. One `gh api graphql` query asks for up to 100
  PRs (`pullRequest(number: N) { body merged mergeCommit { oid } }`, one alias each).
  The description is used only for a merged PR whose merge commit is the commit.
- **Options.** `--from-context` ignores `--tag`, `--unreleased` and `--current`, so they
  go to the `--context` run; `--prepend` still insists on `--unreleased`.
  `commit_preprocessors` do not run again, so the helper strips `\r` and HTML comments
  from the description itself, as the Migration notes check does.
- **Failures.** `gh api graphql` exits with status 1 if any PR is not found, but prints
  the data of the others: the data decides, not the status. Any other failure keeps the
  commit bodies and prints a `::warning::` on standard error. Without
  `GITHUB_REPOSITORY` nothing is asked and nothing changes.
- **Backports.** The backport workflow gives the backport PR the description of the
  original (the `${pull_description}` placeholder of `korthout/backport-action`), so the
  squash commit on the release branch finds it under its own PR number.

## Keeping internal names out

release-tools is public; the organisation's private and internal repositories must not
be named in it. `just hooks` installs the git hooks, among them a pre-push check
([`scripts/check_internal_names.py`](https://github.com/Algorithmiq/release-tools/blob/main/scripts/check_internal_names.py))
that lists the non-public repositories with `gh` and refuses a push in which any commit's
added lines, paths or message name one. Each commit is checked on its own, so a name
that a later commit of the push removes is still caught. A name that is fine to publish goes in
`.git/info/allowed-names`, one per line; that file is never committed. PR titles and
descriptions are not checked: read them before opening the PR.

## How release-tools releases itself

release-tools follows the same process with its own workflows (dogfooding):
[`self-release.yml`](https://github.com/Algorithmiq/release-tools/blob/main/.github/workflows/self-release.yml),
[`self-backport.yml`](https://github.com/Algorithmiq/release-tools/blob/main/.github/workflows/self-backport.yml) and
[`self-pr-checks.yml`](https://github.com/Algorithmiq/release-tools/blob/main/.github/workflows/self-pr-checks.yml) are the
[consumer stubs](adopting.md) with `uses: ./.github/workflows/<file>` instead of a pinned tag, and
[`self-publish.yml`](https://github.com/Algorithmiq/release-tools/blob/main/.github/workflows/self-publish.yml) publishes the GitHub release with
`./actions/*`. A local reference runs the workflow from the same commit as the event, so a
change is exercised by release-tools itself (release candidates included) before any
consumer pins it. Nothing is built or uploaded: the release is the tag and its notes.

It has no version files (`version-files: ""`). Set it up like any other repository
([Per-repository setup](repository-setup.md), without PyPI), tag `v0.0.0` on the first
commit, and start the first release with **major** to get `v1.0.0rc1` and then `v1.0.0`.

## The documentation site

The pages in `docs/` are the source of <https://algorithmiq.github.io/release-tools/>,
built with [Zensical](https://zensical.org) (`zensical.toml`). `just docs` previews it
with live reload; `just docs-build` builds it the way CI does (`--strict`: broken links
fail). Links between pages are relative `.md` links, so they work on GitHub too.

Each release deploys its version with [Zensical's fork of mike](https://github.com/squidfunk/mike)
(the `docs` job of `.github/workflows/self-publish.yml`), which commits to the
`gh-pages` branch:

| Tag | Deployed as |
| --- | --- |
| `vX.Y.Z`, newest final line | `X.Y`, and `latest` moves to it |
| `vX.Y.Z`, an older line | `X.Y` (`latest` stays) |
| `vX.Y.0aN`, `bN`, `rcN` | `X.Y`, titled "X.Y (pre-release)", until its final replaces it |

The site root redirects to `latest` after the first final; until then, it redirects to
the first pre-release's line. If a docs deploy is skipped because several tags were
pushed close together, re-run that tag's docs job (the deploy logic doesn't depend on
order, so it's safe in any order). mike is transitional: when Zensical ships native
versioning, only the deploy step changes.

One-time setup, by a repository admin: Settings → Pages → Source: **Deploy from a
branch**, branch `gh-pages`, folder `/ (root)`. The branch appears with the first
deploy; set the source after it. No ruleset may block pushes of the Actions token to
`gh-pages`.
