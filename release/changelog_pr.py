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

"""The changelog PR of a final release: add its section to main, and merge it at once.

The branch changelog/vX.Y.Z is main plus one commit that adds the release's section to
CHANGELOG.md and, after X.Y.0, sets the version files to X.(Y+1).0.dev0 (see
release.development). The section was reviewed in the release PR, so the PR merges
itself with the release bot's bypass of the main ruleset, without waiting for a review
or the PR checks; CI runs on main after the merge.
"""

import os
import sys

from release.actions import fail
from release.changelog import sync_changelog
from release.development import develop
from release.git import attempt, run
from release.tagging import version_files


def body(tag: str, development: str) -> str:
    """Return the description of the changelog PR of TAG.

    DEVELOPMENT is the version the PR sets the version files to, or an empty string.
    """
    text = f"Adds the {tag} section of `CHANGELOG.md` to `main`."
    if development and version_files():
        text += (
            f" Sets the version files to {development}: `main` develops the next"
            " release."
        )
    return text


def delete_branch(branch: str) -> None:
    """Delete BRANCH through the API, after its PR was merged.

    `gh pr merge --delete-branch` is never used: gh refuses it when main has a merge
    queue, even with --admin, and the merge would not happen at all. A repository that
    deletes head branches itself has done it already: GitHub answers 422 "Reference does
    not exist", which is fine. Any other failure only warns, as the merge succeeded.
    """
    repository = os.environ.get("GITHUB_REPOSITORY", "")
    result = attempt(
        "gh",
        "api",
        "-X",
        "DELETE",
        f"repos/{repository}/git/refs/heads/{branch}",
        capture=True,
    )
    if result.returncode != 0 and "Reference does not exist" not in result.stdout:
        print(  # noqa: T201 - the annotation and gh's answer go to the job log
            f"::warning::Merged the changelog PR, but could not delete {branch}.",
            result.stdout.rstrip("\n"),
            sep="\n",
            file=sys.stderr,
        )


def merge(branch: str) -> None:
    """Merge the changelog PR of BRANCH, or enable auto-merge, or fail.

    The bot's bypass of the main ruleset (--admin) merges at once; the next step reads
    main, not the branch, so the branch is deleted afterwards. If the bypass is missing,
    auto-merge waits for a review and the checks: the merge comes later, there is
    nothing to delete yet, and the branch may stay unless the repository deletes head
    branches itself.
    """
    if attempt("gh", "pr", "merge", branch, "--squash", "--admin").returncode == 0:
        delete_branch(branch)
        return
    print(  # noqa: T201 - the annotation goes to the job log
        "::warning::Could not merge with the ruleset bypass; enabling auto-merge.",
        file=sys.stderr,
    )
    if attempt("gh", "pr", "merge", branch, "--squash", "--auto").returncode != 0:
        # A green run would hide that main gets no development tag. After a merge by
        # hand, re-running the job finds the section on main, opens no PR and goes on
        # to tag the development.
        fail(
            "Could not merge the changelog PR. Merge it by hand, then re-run this job."
        )


def changelog_pr(tag: str) -> None:
    """Open the changelog PR of the final release TAG into main, and merge it.

    Run in a checkout of main. If main already has TAG's section and version (a re-run
    after the PR was merged, by this job or by hand), say so and stop: there is no PR.
    """
    branch = f"changelog/{tag}"
    title = f"chore: update changelog for {tag}"
    run("git", "checkout", "-B", branch)
    # Only the release's own section: main keeps every release of every line.
    sync_changelog(tag)
    # After X.Y.0, the version files on main say X.(Y+1).0.dev0.
    development = develop(tag)["version"]
    run("git", "add", "CHANGELOG.md", *version_files())
    if attempt("git", "diff", "--cached", "--quiet").returncode == 0:
        print(f"main already has {tag}.", flush=True)  # noqa: T201 - the job log
        return
    run("git", "commit", "--quiet", "-m", title)
    run("git", "push", "--quiet", "--force", "origin", branch)
    # When the job is re-run while the PR is still open (to rebuild a conflicting one),
    # the force-push above updated it, and creating it again would fail before the
    # merge.
    number = run(
        "gh",
        "pr",
        "list",
        "--head",
        branch,
        "--base",
        "main",
        "--state",
        "open",
        "--json",
        "number",
        "--jq",
        ".[0].number // empty",
        strip=True,
    )
    if not number:
        created = run(
            "gh",
            "pr",
            "create",
            "--head",
            branch,
            "--base",
            "main",
            "--title",
            title,
            "--body",
            body(tag, development),
        )
        print(created, end="", flush=True)  # noqa: T201 - gh prints the PR's URL
    merge(branch)
