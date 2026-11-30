"""The evidence gate: is `evidence/` describing the code that exists now.

Committed evidence — a test transcript, a reconciliation report, screenshots —
is the thing a reviewer reads instead of running the project. That makes stale
evidence worse than none: absent evidence is an open question, while stale
evidence is a confident answer to a question whose code has since changed.

The check is deliberately crude. **If any source file is newer than the newest
file in `evidence/`, the evidence is older than the code it claims to
describe.** It does not try to decide whether the change mattered. A gate that
guessed which edits invalidate a transcript would be wrong in both directions,
and the cost of regenerating evidence is a command.

Timestamps come from **git**, not the filesystem, because a fresh clone gives
every file the same mtime and a gate that passes only because of how a
checkout works is not a gate. Outside a repository this abstains.

It abstains when there is no `evidence/` directory: a project that does not
publish evidence has not failed to keep it current.
"""

from pathlib import Path

from .review_cost import git

EVIDENCE = "evidence"
DEFAULT_SOURCES = ("src", "kuli", "scripts", "lib", "app")


class EvidenceError(Exception):
    """A question this gate could not ask. Never a pass."""


def last_change(paths, root="."):
    """The newest commit time across these paths, as an integer, or None."""
    existing = [p for p in paths if (Path(root) / p).exists()]
    if not existing:
        return None
    out = git(["log", "-1", "--format=%ct", "--"] + existing, root).strip()
    return int(out) if out.isdigit() else None


def sources(config):
    return (config or {}).get("evidence_sources") or DEFAULT_SOURCES


def run(root=".", config=None):
    """Returns (ok, report). None means there is nothing to judge."""
    if not (Path(root) / EVIDENCE).is_dir():
        return None, {"error": "no evidence/ directory. A project that does "
                               "not publish evidence has not failed to keep "
                               "it current."}
    recorded = last_change([EVIDENCE], root)
    written = last_change(list(sources(config)), root)
    if recorded is None or written is None:
        return None, {"error": "git has no commit time for the evidence or "
                               "the sources, so this cannot be judged from "
                               "timestamps a checkout invented."}
    return (recorded >= written), {
        "evidence_at": recorded, "sources_at": written,
        "behind_by_seconds": max(0, written - recorded),
    }
