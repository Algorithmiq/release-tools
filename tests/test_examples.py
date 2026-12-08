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

"""Tests that stubs in examples/, docs/adopting.md and dogfooding workflows agree.

The consumer stubs in examples/stubs are the source: docs/adopting.md shows them
verbatim, and .github/workflows/self-*.yml are the same files calling the local
reusable workflows.
"""

import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml
from conftest import ROOT

STUBS = ROOT / "examples" / "stubs"
WORKFLOWS = ROOT / ".github" / "workflows"
REUSABLE = ("release", "backport", "pr-checks")
# The placeholder tag of the stubs: the newest final release, so every action exists.
STUB_TAG = "v1.7.0"
RELEASE_TOOLS_REF = re.compile(r"Algorithmiq/release-tools/([\w./-]+)@([\w.-]+)")
THIRD_PARTY_USES = re.compile(r"uses:\s*(?!Algorithmiq/)([\w.-]+/[\w./-]+)@([\w.-]+)")
# `git-cliff==X` for uv and pip, `git-cliff@X` for taiki-e/install-action.
GIT_CLIFF_PIN = re.compile(r"git-cliff(?:==|@)([\d.]+)")


def load(path: Path) -> dict[Any, Any]:
    """Load a workflow; PyYAML reads its `on:` key as True."""
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def text_files() -> list[Path]:
    """Return every file tracked or to be tracked here, except lock and cache files."""
    skip = {
        ".git",
        ".venv",
        ".pytest_cache",
        ".ruff_cache",
        "__pycache__",
        "site",
        ".cache",
    }
    return [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and not skip.intersection(path.relative_to(ROOT).parts)
        and path.name not in {"uv.lock", "LICENSE"}
    ]


@pytest.mark.parametrize("name", REUSABLE)
def test_dogfooding_stub_is_the_consumer_stub(name: str) -> None:
    stub = (STUBS / f"{name}.yml").read_text(encoding="utf-8")
    pinned = f"uses: Algorithmiq/release-tools/.github/workflows/{name}.yml@{STUB_TAG}"
    assert pinned in stub
    local = stub.replace(pinned, f"uses: ./.github/workflows/{name}.yml")
    assert (WORKFLOWS / f"self-{name}.yml").read_text(encoding="utf-8") == local


@pytest.mark.parametrize(
    "name",
    [
        "release.yml",
        "backport.yml",
        "pr-checks.yml",
        "deploy.yml",
        "deploy-codeartifact.yml",
        "licenses.yml",
        "justfile",
        "justfile-internal",
    ],
)
def test_adopting_page_shows_the_stub(name: str) -> None:
    adopting = (ROOT / "docs" / "adopting.md").read_text(encoding="utf-8")
    stub = (STUBS / name).read_text(encoding="utf-8")
    assert (
        f"```{'just' if name.startswith('justfile') else 'yaml'}\n{stub}```" in adopting
    )


@pytest.mark.parametrize("name", REUSABLE)
def test_stub_passes_what_the_reusable_workflow_declares(name: str) -> None:
    called = load(WORKFLOWS / f"{name}.yml")[True]["workflow_call"] or {}
    (job,) = load(STUBS / f"{name}.yml")["jobs"].values()
    declared_inputs = called.get("inputs") or {}
    declared_secrets = called.get("secrets") or {}
    passed_inputs = set(job.get("with") or {})
    passed_secrets = set(job.get("secrets") or {})
    assert passed_inputs <= set(declared_inputs)
    assert passed_secrets <= set(declared_secrets)
    for key, spec in declared_inputs.items():
        assert key in passed_inputs or not spec.get("required"), key
    for key, spec in declared_secrets.items():
        assert key in passed_secrets or not spec.get("required"), key


def test_pr_checks_stub_also_runs_in_a_merge_queue() -> None:
    # A merge queue waits for the required checks on its merge_group event; without
    # the trigger they never report there. The job calling the reusable workflow has
    # no `if`: a skipped caller reports "PR checks" only, never "PR checks / PR title".
    stub = load(STUBS / "pr-checks.yml")
    assert stub[True] == {
        "pull_request": {"types": ["opened", "edited", "reopened", "synchronize"]},
        "merge_group": None,
    }
    (job,) = stub["jobs"].values()
    assert "if" not in job


@pytest.mark.parametrize("name", REUSABLE)
def test_reusable_workflow_has_no_other_trigger(name: str) -> None:
    assert list(load(WORKFLOWS / f"{name}.yml")[True]) == ["workflow_call"]


def test_every_reference_uses_one_release_tools_tag() -> None:
    refs = {
        (path.relative_to(ROOT), target, ref)
        for path in text_files()
        for target, ref in RELEASE_TOOLS_REF.findall(path.read_text(encoding="utf-8"))
    }
    assert refs
    assert {ref for _, _, ref in refs} == {STUB_TAG}
    for path, target, _ in refs:
        assert (ROOT / target).exists() or (ROOT / target / "action.yml").exists(), (
            path,
            target,
        )


def test_stub_references_exist_at_the_placeholder_tag() -> None:
    # An action added after the placeholder tag would make every stub fail to resolve.
    refs = {
        (path.name, target, ref)
        for path in STUBS.glob("*.yml")
        for target, ref in RELEASE_TOOLS_REF.findall(path.read_text(encoding="utf-8"))
    }
    assert refs
    assert {ref for _, _, ref in refs} == {STUB_TAG}
    known = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{STUB_TAG}^{{commit}}"],
        capture_output=True,
        check=False,
        cwd=ROOT,
    )
    if known.returncode != 0:
        pytest.skip(f"tag {STUB_TAG} is not in this clone (shallow checkout?)")
    for name, target, _ in sorted(refs):
        path = target if target.startswith(".github/") else f"{target}/action.yml"
        exists = subprocess.run(
            ["git", "cat-file", "-e", f"{STUB_TAG}:{path}"],
            capture_output=True,
            check=False,
            cwd=ROOT,
        )
        assert exists.returncode == 0, f"{name}: {path} is missing at {STUB_TAG}"


def test_third_party_pins_in_stubs_share_the_repository_own_major() -> None:
    # Dependabot watches / and /actions/*, not examples/stubs or their copies in
    # docs/adopting.md, so the stubs drift. Only the major version must match: the exact
    # tag would fail every Dependabot PR that updates an action the stubs use too.
    def pins(paths: list[Path]) -> dict[str, set[str]]:
        found: dict[str, set[str]] = {}
        for path in paths:
            for action, version in THIRD_PARTY_USES.findall(path.read_text("utf-8")):
                found.setdefault(action, set()).add(version.split(".")[0])
        return found

    own = pins([*WORKFLOWS.glob("*.yml"), *ROOT.glob("actions/*/action.yml")])
    stubs = pins(sorted(STUBS.glob("*.yml")))
    shared = stubs.keys() & own.keys()
    assert shared
    assert {action: stubs[action] for action in shared} == {
        action: own[action] for action in shared
    }


def test_every_git_cliff_pin_is_the_same() -> None:
    pins = {
        path.relative_to(ROOT): set(GIT_CLIFF_PIN.findall(path.read_text("utf-8")))
        for path in text_files()
    }
    pins = {path: versions for path, versions in pins.items() if versions}
    expected = {
        Path("pyproject.toml"),
        Path(".github/workflows/release.yml"),
        Path("actions/release-notes/action.yml"),
        Path("examples/stubs/justfile"),
        Path("examples/stubs/justfile-internal"),
        Path("docs/adopting.md"),
        Path("tests/test_actions.py"),
    }
    assert expected <= set(pins)
    assert set().union(*pins.values()) == {"2.14.2"}


@pytest.mark.skipif(shutil.which("just") is None, reason="just is not installed")
@pytest.mark.parametrize("name", ["justfile", "justfile-internal"])
def test_justfile_recipes_parse(name: str) -> None:
    result = subprocess.run(
        ["just", "--justfile", str(STUBS / name), "--summary"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout.split() == ["changelog"]


def test_changelog_recipe_finds_the_pinned_tag(tmp_path: Path) -> None:
    # The sed expression of the recipe, run on the release stub.
    recipe = (STUBS / "justfile").read_text(encoding="utf-8")
    (expression,) = re.findall(r"sed -nE '([^']+)'", recipe)
    result = subprocess.run(
        ["sed", "-nE", expression, str(STUBS / "release.yml")],
        capture_output=True,
        text=True,
        check=True,
        cwd=tmp_path,
    )
    assert result.stdout == f"{STUB_TAG}\n"


def tag_triggered_workflows() -> list[Path]:
    """Return the stubs and the dogfooding workflows that run on pushed tags."""
    paths = sorted(STUBS.glob("*.yml")) + sorted(WORKFLOWS.glob("self-*.yml"))
    return [path for path in paths if "tags" in (load(path)[True].get("push") or {})]


@pytest.mark.parametrize(
    "path", tag_triggered_workflows(), ids=lambda path: path.relative_to(ROOT)
)
def test_tag_triggers_skip_the_development_tags(path: Path) -> None:
    # vX.Y.0.dev0 on main publishes nothing and isn't a release.
    assert load(path)[True]["push"]["tags"] == ["v*", "!v*.dev*"]


def test_every_tag_triggered_workflow_is_checked() -> None:
    names = {path.name for path in tag_triggered_workflows()}
    assert names == {
        "deploy.yml",
        "deploy-codeartifact.yml",
        "release.yml",
        "self-publish.yml",
        "self-release.yml",
    }


def test_release_stub_offers_every_stage() -> None:
    inputs = load(STUBS / "release.yml")[True]["workflow_dispatch"]["inputs"]
    assert inputs["stage"]["options"] == ["rc", "beta", "alpha"]
    assert inputs["stage"]["default"] == "rc"
    assert "backport label" in inputs["bump"]["description"]


def test_readme_links_to_every_page() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    pages = sorted(path.name for path in (ROOT / "docs").glob("*.md"))
    assert len(pages) == 14
    for page in pages:
        assert f"(docs/{page})" in readme, page


def test_docs_link_to_repository_files_absolutely() -> None:
    # Relative links out of docs/ work on GitHub but 404 on the published site.
    for page in sorted((ROOT / "docs").glob("*.md")):
        assert "](../" not in page.read_text(encoding="utf-8"), page.name
