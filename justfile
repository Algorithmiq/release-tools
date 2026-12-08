set shell := ["bash", "-eu", "-o", "pipefail", "-c"]
set positional-arguments := true

# The uv environments and the hooks' environments must only see their own packages: a
# PYTHONPATH from the shell (Nix sets one) would shadow them and break source builds.
unexport PYTHONPATH

# List the recipes.
default:
    @just --list

# Install the tools (pytest, pytest-xdist, ruff, ty, prek, git-cliff); extra arguments go to `uv sync`.
build *ARGS:
    uv sync "$@"

# Format the code and apply the safe lint fixes.
fmt:
    uv run --no-sync ruff format .
    uv run --no-sync ruff check --fix .

# Run every hook on the whole tree: ruff, ty, actionlint, the workflow and action schemas.
lint:
    uv run --no-sync prek run --all-files

# Install the git hooks: lint before each commit; before each push, also the check for names of non-public repositories.
hooks:
    uv run --no-sync prek install --hook-type pre-commit --hook-type pre-push

# Type-check with ty.
typecheck:
    uv run --no-sync ty check

# Run the tests of the release package, cliff.toml and the workflows, in parallel; extra arguments go to pytest (`-n 0` runs them serially, for a debugger).
test *ARGS:
    uv run --no-sync pytest "$@"

# Preview the changelog entry of the next release of this repository.
changelog:
    GITHUB_REPOSITORY="${GITHUB_REPOSITORY:-Algorithmiq/release-tools}" uv run --no-sync git-cliff --unreleased

# Preview the documentation site with live reload.
docs:
    uv run --no-sync zensical serve

# Build the documentation site, failing on warnings such as broken links.
docs-build:
    uv run --no-sync zensical build --strict
