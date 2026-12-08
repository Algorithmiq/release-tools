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

"""Run commands (git, git cliff, gh) in the current directory."""

import subprocess
import sys


def run(*command: str, strip: bool = False, quiet: bool = False) -> str:
    """Run COMMAND in the current directory and return its standard output.

    The output is stripped if STRIP is true. Stderr is inherited, so the errors of git,
    gh and git cliff reach the job log; with QUIET, it is captured instead, for a caller
    that catches the failure and reports it in its own words. A failure raises
    CalledProcessError, which carries the captured stderr.
    """
    result = subprocess.run(  # noqa: S603 - fixed executables, arguments are ours
        list(command),
        check=True,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE if quiet else None,
    )
    return result.stdout.strip() if strip else result.stdout


def attempt(*command: str, capture: bool = False) -> subprocess.CompletedProcess[str]:
    """Run COMMAND in the current directory and return its result, even if it fails.

    For a failure that the caller tolerates, or reports in its own words: run() raises
    instead. Without CAPTURE, the output and the errors of COMMAND reach the job log, as
    from a shell `if`. With it, both are captured in the result's stdout, in the order
    COMMAND wrote them, as `2>&1` does.
    """
    if not capture:
        # COMMAND writes to the same log: what this process printed comes first.
        sys.stdout.flush()
        sys.stderr.flush()
    return subprocess.run(  # noqa: S603 - fixed executables, arguments are ours
        list(command),
        check=False,
        text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.STDOUT if capture else None,
    )


def git(*args: str, quiet: bool = False) -> str:
    """Run git with ARGS and return its stripped standard output (see run)."""
    return run("git", *args, strip=True, quiet=quiet)
