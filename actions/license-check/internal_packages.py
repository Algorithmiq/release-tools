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

"""Print the packages of the SBOMs that uv.lock takes from an internal index.

Usage: internal_packages.py INDEX SBOM...

INDEX names an index of pyproject.toml's [[tool.uv.index]], in the current directory,
that serves only the organisation's own packages. It must be explicit: uv then takes a
package from it only where [tool.uv.sources] says so, never a public package that the
index happens to mirror. The packages that uv.lock takes from its URL are printed one
per line, as the SBOMs name them (grant matches the name as it is), for the
license-check action to pass. Errors go to standard error as GitHub Actions annotations.
"""

# Run with the runner's own python3, maybe older than 3.9, where `dict[str, Any]` fails.
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any, NoReturn

# The names the license-check action accepts in ignore-packages.
PACKAGE_NAME = re.compile(r"^[A-Za-z0-9._-]+$")


def fail(message: str) -> NoReturn:
    """Report MESSAGE as a GitHub Actions error annotation and exit with status 1."""
    print(f"::error::{message}", file=sys.stderr)
    sys.exit(1)


def normalize(name: str) -> str:
    """Return the normalized form of a package NAME (PEP 503), as uv.lock writes it."""
    return re.sub(r"[-_.]+", "-", name).lower()


def index_url(pyproject: dict[str, Any], index: str) -> str:
    """Return the URL of the explicit INDEX of PYPROJECT, without a trailing slash."""
    indexes = pyproject.get("tool", {}).get("uv", {}).get("index", [])
    matches = [entry for entry in indexes if entry.get("name") == index]
    if not matches:
        fail(f"pyproject.toml has no [[tool.uv.index]] named '{index}'.")
    entry = matches[0]
    if entry.get("explicit") is not True:
        fail(
            f"The index '{index}' of pyproject.toml is not explicit: uv could take any"
            " package from it, public ones too. Set explicit = true, and name its"
            " packages in [tool.uv.sources]."
        )
    return str(entry["url"]).rstrip("/")


def components(bom: dict[str, Any]) -> list[str]:
    """Return the names of the components of BOM, nested ones too."""
    names = []
    pending = list(bom.get("components", []))
    while pending:
        component = pending.pop()
        names.append(component["name"])
        pending.extend(component.get("components", []))
    return names


def load_toml(path: str) -> dict[str, Any]:
    """Return the TOML file at PATH, in the working directory, parsed."""
    try:
        import tomllib  # noqa: PLC0415 - fails on a Python older than 3.11
    except ModuleNotFoundError:
        fail("internal-index needs python3 3.11 or newer on the runner, for tomllib.")
    if not Path(path).is_file():
        fail(f"internal-index needs {path} in the working directory.")
    with Path(path).open("rb") as f:
        return tomllib.load(f)


def internal_names(index: str) -> set[str]:
    """Return the normalized names of the packages that uv.lock takes from INDEX."""
    url = index_url(load_toml("pyproject.toml"), index)
    lock = load_toml("uv.lock")
    names = {
        normalize(package["name"])
        for package in lock.get("package", [])
        if str(package.get("source", {}).get("registry", "")).rstrip("/") == url
    }
    if not names:
        print(
            f"::warning::uv.lock takes no package from the index '{index}' ({url}).",
            file=sys.stderr,
        )
    return names


def main(argv: list[str]) -> None:
    """Print the packages of the SBOMs in ARGV[1:] that come from the index ARGV[0]."""
    if len(argv) < 2:  # noqa: PLR2004 - the index and at least one SBOM
        fail("Usage: internal_packages.py INDEX SBOM...")
    index, *sboms = argv
    internal = internal_names(index)
    found = set()
    for sbom in sboms:
        bom = json.loads(Path(sbom).read_text(encoding="utf-8"))
        for name in components(bom):
            if normalize(name) in internal:
                if not PACKAGE_NAME.match(name):
                    fail(f"'{name}' of {sbom} is not a package name.")
                found.add(name)
    for name in sorted(found):
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
