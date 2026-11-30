"""The scope gate: files the agreed plan did not name.

The contract gate (`kuli contract`) already makes a producer and a reviewer
agree what will be built before it is built. This reads the same contract and
asks the cheaper question afterwards: **did the change stay inside what was
agreed.**

Sharing the contract rather than inventing a second plan file is the whole
design. Two descriptions of the agreed work would disagree, and the one the
gate reads would quietly become the real one while the one people read stayed
decorative.

The contract declares its scope in an optional section:

    ## Which files may change
    - kuli/scope.py
    - tests/**

Absent, this gate **abstains**. A contract written before this section existed
is not a contract that agreed to everything; it is one that did not say, and
the honest answer to a question nobody asked is that it was not asked.

A path outside the list is reported with the globs it failed, so the response
is either to move the file or to say out loud that the plan changed. Widening
the list is an edit to the contract, and `kuli contract verify` refuses an
edit after the work began — which is the point: the bar does not move because
the work arrived somewhere unexpected.
"""

import fnmatch
import re

from . import contract
from .review_cost import git

HEADING = re.compile(r"^##\s+Which files may change\s*$", re.M | re.I)
ITEM = re.compile(r"^\s*[-*]\s+(?P<glob>\S+)\s*$", re.M)
NEXT_HEADING = re.compile(r"^##\s", re.M)


def declared(text):
    """The globs the contract agreed to, or None when it did not say."""
    found = HEADING.search(text or "")
    if not found:
        return None
    rest = text[found.end():]
    end = NEXT_HEADING.search(rest)
    return [m.group("glob") for m in ITEM.finditer(rest[:end.start() if end
                                                        else len(rest)])]


def covers(globs, path):
    """Whether any agreed glob covers this path. `tests/**` covers below it."""
    for glob in globs:
        if fnmatch.fnmatch(path, glob):
            return True
        if glob.endswith("/**") and path.startswith(glob[:-2]):
            return True
    return False


def changed(base, root="."):
    out = git(["diff", "--name-only", base + "...HEAD"], root)
    return [line.strip() for line in out.splitlines() if line.strip()]


def run(slug, base, root=".."):
    """Returns (ok, report). None means the contract named no scope."""
    text = contract.path_for(slug, root).read_text(encoding="utf-8")
    globs = declared(text)
    if globs is None:
        return None, {"error": "contract %r has no 'Which files may change' "
                               "section, so it agreed to nothing in "
                               "particular and this gate cannot judge." % slug}
    if not globs:
        return None, {"error": "contract %r lists no files under 'Which files "
                               "may change'." % slug}
    touched = changed(base, root)
    outside = [path for path in touched if not covers(globs, path)]
    return (not outside), {"agreed": globs, "changed": len(touched),
                           "outside": outside}
