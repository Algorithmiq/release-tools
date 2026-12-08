# Changelog

All notable changes to this project are listed here.

## 1.8.0 (2026-12-08)

### Fixes

- **examples:** Pin the stubs to a release that has every action they use ([#145](https://github.com/Algorithmiq/release-tools/pull/145))
- **release:** Accept a single-quoted version in pyproject.toml ([#146](https://github.com/Algorithmiq/release-tools/pull/146))
- **release:** Let the final release job be re-run after its tag was pushed ([#147](https://github.com/Algorithmiq/release-tools/pull/147))

### Performance

- **workflows:** Clone the caller blobless in the jobs that don't run git-cliff ([#154](https://github.com/Algorithmiq/release-tools/pull/154))

## 1.7.1 (2026-12-08)

### Fixes

- **release:** Let the final release job be re-run after its tag was pushed ([#156](https://github.com/Algorithmiq/release-tools/pull/156))

## 1.7.0 (2026-12-04)

### Features

- **license-check:** Allow MIT-0 and free-text license names, pass internal packages ([#142](https://github.com/Algorithmiq/release-tools/pull/142))

### Fixes

- **pr-checks:** Report the PR checks in a merge queue ([#105](https://github.com/Algorithmiq/release-tools/pull/105))

  Only repositories with a merge queue on their default branch are affected; nothing changes without one.

  To use a merge queue with the PR checks required, add `merge_group:` under `on:` in `.github/workflows/pr-checks.yml` (see the stub in `docs/adopting.md`) and pin the release of release-tools that contains this change in that stub: the reusable workflow of an older pin fails the title check on `merge_group`.

  ```yaml
  on:
    pull_request_target:
      types: [opened, edited, reopened, synchronize]
    merge_group:
  ```

- **draft-release:** Make the draft step safe to re-run after a failed upload ([#116](https://github.com/Algorithmiq/release-tools/pull/116))
- **release:** Merge the changelog PR when main has a merge queue ([#115](https://github.com/Algorithmiq/release-tools/pull/115))
- **license-check:** Allow Apache-2.0 WITH LLVM-exception in the open-source preset ([#114](https://github.com/Algorithmiq/release-tools/pull/114))
- **changelog:** Leave out Migration sections that say there is nothing to migrate ([#122](https://github.com/Algorithmiq/release-tools/pull/122))

  Delete the `## Migration` section from any open PR where it only says there is nothing to migrate ("None", "N/A", "None needed: …"). The "PR checks / Migration notes" check of this release fails such a PR the next time it runs, which is when the PR is edited or pushed to. A real note that starts with one of those words ("None of the inputs change, but …") has to start with what users must change instead.

- **publish-release:** Wait for GitHub to list a draft created a moment ago ([#126](https://github.com/Algorithmiq/release-tools/pull/126))
- **sbom:** Write the SBOM on Python 3.14, which has lxml's wheels ([#132](https://github.com/Algorithmiq/release-tools/pull/132))
- **pr-checks:** Run the PR checks stub on pull_request ([#139](https://github.com/Algorithmiq/release-tools/pull/139))

  - **Public repositories:** change the trigger of `.github/workflows/pr-checks.yml` from `pull_request_target` to `pull_request` (same `types`, and keep `merge_group`), and ask an organisation owner to add the repository to the Actions policy that allows `pull_request_target`, which the backport stub needs. Private and internal repositories aren't blocked: their stubs can stay as they are.

- **backport:** Leave the backport checklist item out of backport PRs ([#141](https://github.com/Algorithmiq/release-tools/pull/141))

## 1.6.4 (2026-11-30)

### Fixes

- **sbom:** Write the SBOM on Python 3.14, which has lxml's wheels ([#133](https://github.com/Algorithmiq/release-tools/pull/133))

## 1.6.3 (2026-11-19)

### Fixes

- **publish-release:** Wait for GitHub to list a draft created a moment ago ([#127](https://github.com/Algorithmiq/release-tools/pull/127))

## 1.6.2 (2026-11-19)

### Fixes

- **draft-release:** Make the draft step safe to re-run after a failed upload ([#117](https://github.com/Algorithmiq/release-tools/pull/117))
- **release:** Merge the changelog PR when main has a merge queue ([#118](https://github.com/Algorithmiq/release-tools/pull/118))
- **license-check:** Allow Apache-2.0 WITH LLVM-exception in the open-source preset ([#119](https://github.com/Algorithmiq/release-tools/pull/119))
- **changelog:** Leave out Migration sections that say there is nothing to migrate ([#123](https://github.com/Algorithmiq/release-tools/pull/123))

  Delete the `## Migration` section from any open PR where it only says there is nothing to migrate ("None", "N/A", "None needed: …"). The "PR checks / Migration notes" check of this release fails such a PR the next time it runs, which is when the PR is edited or pushed to. A real note that starts with one of those words ("None of the inputs change, but …") has to start with what users must change instead.

## 1.6.1 (2026-11-13)

### Fixes

- **pr-checks:** Report the PR checks in a merge queue ([#106](https://github.com/Algorithmiq/release-tools/pull/106))

  Only repositories with a merge queue on their default branch are affected; nothing changes without one.

  To use a merge queue with the PR checks required, add `merge_group:` under `on:` in `.github/workflows/pr-checks.yml` (see the stub in `docs/adopting.md`) and pin the release of release-tools that contains this change in that stub: the reusable workflow of an older pin fails the title check on `merge_group`.

  ```yaml
  on:
    pull_request_target:
      types: [opened, edited, reopened, synchronize]
    merge_group:
  ```

## 1.6.0 (2026-11-13)

### Fixes

- **changelog:** Keep the Migration section below footer-like lines ([#73](https://github.com/Algorithmiq/release-tools/pull/73))
- **actions:** Recover the release workflow from re-runs, wrong branches and dropped runs ([#95](https://github.com/Algorithmiq/release-tools/pull/95))
- **actions:** Run the sbom action on bash 3.2 (macOS) ([#96](https://github.com/Algorithmiq/release-tools/pull/96))
- Show why a release command failed in the job log ([#98](https://github.com/Algorithmiq/release-tools/pull/98))
- Stop the release job when a merged release PR was never tagged ([#101](https://github.com/Algorithmiq/release-tools/pull/101))

## 1.5.1 (2026-11-12)

### Fixes

- **changelog:** Keep the Migration section below footer-like lines ([#74](https://github.com/Algorithmiq/release-tools/pull/74))

## 1.5.0 (2026-11-12)

### Features

- **actions:** Install git-cliff with install-action instead of pipx ([#41](https://github.com/Algorithmiq/release-tools/pull/41))
- **release:** Move main on to X.(Y+1).0.dev0 after each X.Y.0 ([#42](https://github.com/Algorithmiq/release-tools/pull/42))

  When you bump release-tools to this version, add `"!v*.dev*"` to the tag triggers of the release stub, of the publish workflow and of any other workflow that runs on `push: tags`:

  Before:

  ```yaml
  on:
    push:
      tags: ["v*"]
  ```

  After:

  ```yaml
  on:
    push:
      tags: ["v*", "!v*.dev*"]
  ```

  Without it, the publish workflow runs for the development tag after each `X.Y.0` and fails in `release-notes`, before publishing anything.

- **actions:** Add the sbom action and an SBOM job to publish stubs ([#43](https://github.com/Algorithmiq/release-tools/pull/43))
- **actions:** Add a license-check action and a licenses stub for PRs ([#44](https://github.com/Algorithmiq/release-tools/pull/44))
- **workflows:** Run the jobs that only call APIs on ubuntu-slim ([#61](https://github.com/Algorithmiq/release-tools/pull/61))
- **changelog:** Show the migration notes of every PR ([#65](https://github.com/Algorithmiq/release-tools/pull/65))
- **actions:** Write the notes of a final release from CHANGELOG.md ([#66](https://github.com/Algorithmiq/release-tools/pull/66))
- **changelog:** Take the changelog entries from the PR descriptions ([#67](https://github.com/Algorithmiq/release-tools/pull/67))

  When you bump the pin to this version, add `pull-requests: read` to the permissions of the job that runs the `release-notes` action in your publish workflow (`draft_release` in the stubs):

  ```yaml
      permissions:
        contents: write
        pull-requests: read  # release-notes reads the PR descriptions
  ```

  Without it, a repository whose PRs the token cannot read still gets the notes of a pre-release, built from the commit bodies, with a warning per commit.

### Fixes

- **skill:** Read the rulesets of main again after the merge ([#49](https://github.com/Algorithmiq/release-tools/pull/49))
- **skill:** Leave the development tags of main out of the adoption ([#54](https://github.com/Algorithmiq/release-tools/pull/54))
- **skill:** Choose version-files by what reads each version file ([#58](https://github.com/Algorithmiq/release-tools/pull/58))
- **skill:** Leave the generated CHANGELOG.md out of linters ([#63](https://github.com/Algorithmiq/release-tools/pull/63))

  If your repository adopted release-tools before this version, leave the generated `CHANGELOG.md` out of your linters and formatters, as docs/adopting.md, "Linters and formatters: leave out `CHANGELOG.md`" shows. Otherwise a PR whose Migration section holds a code block that `ruff format` would change makes the next release PR fail `lint`.

  ```yaml
  # .pre-commit-config.yaml (top level)
  exclude: ^CHANGELOG\.md$
  ```

  ```toml
  # pyproject.toml
  [tool.ruff]
  extend-exclude = ["CHANGELOG.md"]
  ```

### Documentation

- Explain main's versions in a release cycle, and version-files ([#56](https://github.com/Algorithmiq/release-tools/pull/56))
- Accept the versions of main during a release cycle ([#69](https://github.com/Algorithmiq/release-tools/pull/69))

## 1.4.1 (2026-11-11)

### Fixes

- **skill:** Read the rulesets of main again after the merge ([#50](https://github.com/Algorithmiq/release-tools/pull/50))

## 1.4.0 (2026-11-05)

### Features

- **examples:** Add a publish workflow for AWS CodeArtifact ([#27](https://github.com/Algorithmiq/release-tools/pull/27))
- **skill:** Add the adopt-release-tools agent skill ([#29](https://github.com/Algorithmiq/release-tools/pull/29))

### Fixes

- Small follow-ups from the reviews of the leak checks, adoption docs and skill ([#36](https://github.com/Algorithmiq/release-tools/pull/36))

### Documentation

- **setup:** Adopt with existing releases and earlier changelog sections ([#28](https://github.com/Algorithmiq/release-tools/pull/28))

## 1.3.0 (2026-10-30)

### Fixes

- **actions:** Refuse to publish anything but a release tag ([#14](https://github.com/Algorithmiq/release-tools/pull/14))
- **workflows:** Merge the changelog PR with the bot's ruleset bypass ([#21](https://github.com/Algorithmiq/release-tools/pull/21))

### Documentation

- **site:** Record what the v1.2.0 release answered ([#20](https://github.com/Algorithmiq/release-tools/pull/20))

## 1.2.0 (2026-10-30)

### Features

- **release:** Add alphas and betas, and backport to both lines during pre-releases ([#9](https://github.com/Algorithmiq/release-tools/pull/9))

### Fixes

- **actions:** Refuse to publish anything but a release tag ([#15](https://github.com/Algorithmiq/release-tools/pull/15))

### Documentation

- **site:** Move the README into a versioned documentation site ([#11](https://github.com/Algorithmiq/release-tools/pull/11))

## 1.1.1 (2026-10-30)

### Fixes

- **actions:** Refuse to publish anything but a release tag ([#16](https://github.com/Algorithmiq/release-tools/pull/16))

## 1.1.0 (2026-10-28)

### Features

- **changelog:** Link each entry to its PR ([#6](https://github.com/Algorithmiq/release-tools/pull/6))

### Documentation

- **readme:** Describe the release process here instead of the internal guide ([#4](https://github.com/Algorithmiq/release-tools/pull/4))
- **examples:** Remove the AEGISS migration example ([#5](https://github.com/Algorithmiq/release-tools/pull/5))

## 1.0.0 (2026-10-28)

### Features

- **release:** Add the central release.py with tests of every command
- **changelog:** Add the central cliff.toml with tests on a scratch history
- **workflows:** Add reusable release, backport and PR checks workflows
- **actions:** Add composite actions for release notes, draft and publish

### Documentation

- **readme:** Add the adoption guide, the stubs and the AEGISS migration
