# Copyright 2026 Algorithmiq
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests of the changelog-pr command, run in-process with a stand-in for gh."""

import os
from dataclasses import dataclass
from pathlib import Path

import pytest
from conftest import Repo

from release.cli import main

BRANCH = "changelog/v0.1.0"
BRANCH_REF = f"repos/Algorithmiq/example/git/refs/heads/{BRANCH}"
LIST = (
    f"pr list --head {BRANCH} --base main --state open --json number"
    " --jq .[0].number // empty"
)
CREATE = (
    f"pr create --head {BRANCH} --base main --title chore: update changelog for"
    " v0.1.0 --body Adds the v0.1.0 section of `CHANGELOG.md` to `main`."
)
MERGE = f"pr merge {BRANCH} --squash --admin"
AUTO_MERGE = f"pr merge {BRANCH} --squash --auto"
DELETE = f"api -X DELETE {BRANCH_REF}"
URL = "https://github.com/Algorithmiq/example/pull/7"
# What `git checkout -B` writes on standard error, first in the log.
SWITCHED = f"Switched to a new branch '{BRANCH}'\n"
SECTION = "## 0.1.0 (2026-01-01)\n\n### Fixes\n\n- A fix (#1)\n"

# The stand-in for gh. It records its arguments, answers `gh pr list` with the number
# OPEN_PR of an open changelog PR (none if empty), as its --jq prints it, and prints
# the PR's URL for `gh pr create`. It fails the `gh pr merge` calls whose arguments
# contain FAILING, and refuses `--delete-branch` in them, as gh does when main has a
# merge queue. It fails `gh api` with the response DELETE_ERROR (none if empty), and
# gh's message on standard error.
GH = f"""#!/usr/bin/env bash
echo "$*" >> "$GH_CALLS"
if [[ "$1 $2" == "pr list" ]]; then
  echo "$OPEN_PR"
fi
if [[ "$1 $2" == "pr create" ]]; then
  echo "{URL}"
fi
if [[ "$1 $2" == "pr merge" && "$*" == *--delete-branch* ]]; then
  echo "X Cannot use -d or --delete-branch when merge queue enabled" >&2
  exit 1
fi
if [[ "$1" == "api" && -n "$DELETE_ERROR" ]]; then
  echo "$DELETE_ERROR"
  echo "gh: refused (HTTP 422)" >&2
  exit 1
fi
if [[ "$1 $2" == "pr merge" && -n "$FAILING" && "$*" == *"$FAILING"* ]]; then
  echo "X merge refused: $*" >&2
  exit 1
fi
"""


@dataclass(frozen=True)
class Result:
    """What the changelog-pr command did: its exit status, output and gh calls."""

    status: int
    out: str
    err: str
    calls: list[str]


@pytest.fixture
def released(repo: Repo) -> Repo:
    """Return a repository with v0.1.0 tagged on release/0.1, and main checked out.

    The tag has the release's section in CHANGELOG.md; main has no CHANGELOG.md yet.
    """
    repo.commit("chore: start", {"VERSION": "0.0.0\n"})
    repo.git("push", "--quiet", "origin", "HEAD:refs/heads/main")
    repo.git("checkout", "--quiet", "-b", "release/0.1")
    repo.commit(
        "chore: release v0.1.0 (#2)",
        {"CHANGELOG.md": f"# Changelog\n\n{SECTION}", "VERSION": "0.1.0\n"},
    )
    repo.git("tag", "-a", "v0.1.0", "-m", "Release 0.1.0")
    repo.git("checkout", "--quiet", "main")
    return repo


def changelog_pr(  # noqa: PLR0913
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
    *,
    tag: str = "v0.1.0",
    failing: str = "",
    version_files: str = "",
    open_pr: str = "",
    delete_error: str = "",
) -> Result:
    """Run changelog-pr for TAG with the stand-in gh (see GH for the arguments)."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    gh = bin_dir / "gh"
    gh.write_text(GH, encoding="utf-8")
    gh.chmod(0o755)
    calls = tmp_path / "gh-calls"
    calls.unlink(missing_ok=True)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("GH_CALLS", str(calls))
    monkeypatch.setenv("GH_TOKEN", "token")
    monkeypatch.setenv("GITHUB_REPOSITORY", "Algorithmiq/example")
    monkeypatch.setenv("FAILING", failing)
    monkeypatch.setenv("OPEN_PR", open_pr)
    monkeypatch.setenv("DELETE_ERROR", delete_error)
    monkeypatch.setenv("VERSION_FILES", version_files)
    capfd.readouterr()
    try:
        main(["changelog-pr", tag])
        status = 0
    except SystemExit as error:
        status = int(error.code or 0)
    out, err = capfd.readouterr()
    return Result(
        status=status,
        out=out,
        err=err,
        calls=calls.read_text(encoding="utf-8").splitlines() if calls.exists() else [],
    )


def pushed(repo: Repo, *args: str) -> str:
    """Return `git show ARGS` of the changelog branch on origin."""
    repo.git("fetch", "--quiet", "origin")
    return repo.git("show", *args, f"origin/{BRANCH}")


def test_changelog_pr_is_merged_with_the_bypass(
    released: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    result = changelog_pr(tmp_path, monkeypatch, capfd)
    assert result.status == 0
    assert result.calls == [LIST, CREATE, MERGE, DELETE]
    assert result.out == f"{URL}\n"
    assert "::" not in result.err
    assert pushed(released, "--no-patch", "--format=%s") == (
        "chore: update changelog for v0.1.0"
    )
    assert pushed(released, "--name-only", "--format=").split() == ["CHANGELOG.md"]
    assert SECTION in released.git("show", f"origin/{BRANCH}:CHANGELOG.md") + "\n"
    assert released.git("rev-parse", f"origin/{BRANCH}^") == released.git(
        "rev-parse", "origin/main"
    )
    assert released.git("branch", "--show-current") == BRANCH


def test_changelog_pr_moves_the_version_files_on(
    released: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    result = changelog_pr(tmp_path, monkeypatch, capfd, version_files="VERSION")
    assert result.status == 0
    assert result.calls == [
        LIST,
        (
            f"{CREATE} Sets the version files to 0.2.0.dev0: `main` develops the"
            " next release."
        ),
        MERGE,
        DELETE,
    ]
    assert pushed(released, "--name-only", "--format=").split() == [
        "CHANGELOG.md",
        "VERSION",
    ]
    assert released.git("show", f"origin/{BRANCH}:VERSION") == "0.2.0.dev0"


def test_changelog_pr_of_a_patch_release_leaves_the_version_files(
    released: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    released.git("checkout", "--quiet", "release/0.1")
    released.commit(
        "chore: release v0.1.1 (#3)",
        {
            "CHANGELOG.md": "# Changelog\n\n## 0.1.1 (2026-01-02)\n\n### Fixes\n\n"
            f"- Another fix (#4)\n\n{SECTION}",
            "VERSION": "0.1.1\n",
        },
    )
    released.git("tag", "-a", "v0.1.1", "-m", "Release 0.1.1")
    released.git("checkout", "--quiet", "main")
    result = changelog_pr(
        tmp_path, monkeypatch, capfd, tag="v0.1.1", version_files="VERSION"
    )
    assert result.status == 0
    branch = "changelog/v0.1.1"
    assert result.calls[1] == (
        f"pr create --head {branch} --base main --title chore: update changelog for"
        " v0.1.1 --body Adds the v0.1.1 section of `CHANGELOG.md` to `main`."
    )
    released.git("fetch", "--quiet", "origin")
    changed = released.git("show", "--name-only", "--format=", f"origin/{branch}")
    assert changed.split() == ["CHANGELOG.md"]
    assert released.git("show", f"origin/{branch}:VERSION") == "0.0.0"


@pytest.mark.usefixtures("released")
def test_changelog_pr_branch_already_deleted_is_not_an_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    result = changelog_pr(
        tmp_path,
        monkeypatch,
        capfd,
        delete_error='{"message":"Reference does not exist","status":"422"}',
    )
    assert result.status == 0
    assert result.calls == [LIST, CREATE, MERGE, DELETE]
    # gh's answer is no news either.
    assert "::" not in result.out + result.err
    assert "Reference does not exist" not in result.out + result.err


@pytest.mark.usefixtures("released")
def test_changelog_pr_branch_that_cannot_be_deleted_only_warns(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    answer = '{"message":"Resource not accessible by integration"}'
    result = changelog_pr(tmp_path, monkeypatch, capfd, delete_error=answer)
    assert result.status == 0
    assert result.calls == [LIST, CREATE, MERGE, DELETE]
    # The warning, then everything gh wrote, its standard error included.
    assert result.err == (
        f"{SWITCHED}::warning::Merged the changelog PR, but could not delete"
        f" {BRANCH}.\n{answer}\ngh: refused (HTTP 422)\n"
    )
    assert "::error::" not in result.out


@pytest.mark.usefixtures("released")
def test_changelog_pr_falls_back_to_auto_merge(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    result = changelog_pr(tmp_path, monkeypatch, capfd, failing="--admin")
    assert result.status == 0
    # The merge comes later: there is no branch to delete yet.
    assert result.calls == [LIST, CREATE, MERGE, AUTO_MERGE]
    # gh's own error reaches the log, before the warning.
    assert result.err == (
        f"{SWITCHED}X merge refused: {MERGE}\n"
        "::warning::Could not merge with the ruleset bypass; enabling auto-merge.\n"
    )


@pytest.mark.usefixtures("released")
def test_changelog_pr_left_for_a_maintainer_fails_the_step(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    result = changelog_pr(tmp_path, monkeypatch, capfd, failing="--squash")
    assert result.status == 1
    assert result.calls == [LIST, CREATE, MERGE, AUTO_MERGE]
    assert result.err == (
        f"{SWITCHED}X merge refused: {MERGE}\n"
        "::warning::Could not merge with the ruleset bypass; enabling auto-merge.\n"
        f"X merge refused: {AUTO_MERGE}\n"
        "::error::Could not merge the changelog PR. Merge it by hand, then re-run this"
        " job.\n"
    )


def test_rerun_with_the_changelog_pr_open_only_merges_it(
    released: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    # The first run pushed a branch that main has moved away from since.
    changelog_pr(tmp_path, monkeypatch, capfd)
    released.git("checkout", "--quiet", "main")
    released.commit("chore: another change (#3)", {"other.txt": "x\n"})
    released.git("push", "--quiet", "origin", "HEAD:refs/heads/main")

    result = changelog_pr(tmp_path, monkeypatch, capfd, open_pr="7")
    assert result.status == 0
    assert result.calls == [LIST, MERGE, DELETE]
    assert result.out == ""
    # The job rebuilt the branch from the current main and force-pushed it.
    assert released.git("rev-parse", f"origin/{BRANCH}^") == released.git(
        "rev-parse", "origin/main"
    )
    assert SECTION in released.git("show", f"origin/{BRANCH}:CHANGELOG.md") + "\n"


def test_rerun_after_the_merge_stops_quietly(
    released: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    # The PR was merged (by the job, or by hand after it failed): main has the section
    # and the version, and the job is re-run for the development tag.
    changelog_pr(tmp_path, monkeypatch, capfd, version_files="VERSION")
    released.git("checkout", "--quiet", "main")
    released.git("checkout", f"origin/{BRANCH}", "--", ".")
    released.git("commit", "--quiet", "-m", "chore: update changelog for v0.1.0 (#3)")
    released.git("push", "--quiet", "origin", "HEAD:refs/heads/main")

    result = changelog_pr(tmp_path, monkeypatch, capfd, version_files="VERSION")
    assert result.status == 0
    assert result.calls == []
    assert result.out == "main already has v0.1.0.\n"
    assert "::" not in result.err
    assert released.git("status", "--porcelain") == ""


@pytest.mark.usefixtures("released")
def test_changelog_pr_lookup_is_for_its_branch_into_main(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    result = changelog_pr(tmp_path, monkeypatch, capfd)
    assert [call for call in result.calls if call.startswith("pr list")] == [LIST]


def test_changelog_pr_without_a_changelog_at_the_tag_fails(
    repo: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    repo.commit("chore: start")
    repo.git("push", "--quiet", "origin", "HEAD:refs/heads/main")
    repo.git("tag", "-a", "v0.1.0", "-m", "Release 0.1.0")
    result = changelog_pr(tmp_path, monkeypatch, capfd)
    assert result.status == 1
    assert result.calls == []
    assert "::error::v0.1.0 has no CHANGELOG.md." in result.err


def test_changelog_pr_reports_a_failed_push(
    released: Repo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capfd: pytest.CaptureFixture[str],
) -> None:
    released.git("remote", "set-url", "origin", str(tmp_path / "missing.git"))
    result = changelog_pr(tmp_path, monkeypatch, capfd)
    assert result.status == 1
    assert result.calls == []
    assert (
        f"::error::git push --quiet --force origin {BRANCH} failed with exit status"
        in result.err
    )
