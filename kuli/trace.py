"""The traceability gate, in both directions.

Ported from [p2p-lending](https://github.com/mohoatu/p2p-lending), where it
caught a real defect in its first week, and made configurable so it can run
anywhere instead of knowing one project's headings by heart.

**A documented requirement with no test is uncovered.** That direction is the
obvious one and is what a coverage percentage gestures at.

**A test claiming an identifier that no document defines is a stale claim.**
That direction is the one worth having. It catches a renamed section, a
criterion quietly deleted, and the test that still says it is covering
something nobody requires any more — none of which a coverage tool notices,
because the test passes.

**It abstains unless a project opts in.** Identifiers look like `A4.2`, `I2`,
`R5`, and so do plenty of other things: `L2`, `T7`, `MD5`. A gate that guessed
a pattern would spend its life reporting that `L3` is an uncovered
requirement, and a gate that cries wolf is a gate somebody switches off. A
project says what its identifiers look like, or this says it cannot judge.

It asks *is this identifier known to the documents*, not *is it formally
defined there*. A mention counts. That is weaker than parsing structure and it
is the same answer in every project, which is the trade this version makes.
"""

import re
from pathlib import Path

DEFAULT_DOCS = ("docs/**/*.md",)
DEFAULT_TESTS = ("tests/**/*.py",)


def settings(config):
    """The project's opt-in, or None when it has not opted in."""
    found = (config or {}).get("traceability") or {}
    return found if found.get("pattern") else None


def _files(root, globs):
    base = Path(root)
    seen = []
    for pattern in globs:
        seen.extend(sorted(p for p in base.glob(pattern) if p.is_file()))
    return seen


def identifiers(text, pattern):
    return set(re.findall(pattern, text))


def gather(root, globs, pattern):
    """Every identifier found, mapped to the files that mention it."""
    found = {}
    for path in _files(root, globs):
        text = path.read_text(encoding="utf-8", errors="replace")
        for name in identifiers(text, pattern):
            found.setdefault(name, []).append(str(path))
    return found


def run(root=".", config=None):
    """Returns (ok, report). None means the project has not opted in."""
    opted = settings(config)
    if opted is None:
        return None, {"error": "no traceability.pattern in kuli.json, so "
                               "there is nothing to recognise as a "
                               "requirement. This gate abstains rather than "
                               "guessing a pattern."}
    pattern = opted["pattern"]
    ignore = set(opted.get("ignore") or ())
    defined = gather(root, opted.get("documents") or DEFAULT_DOCS, pattern)
    claimed = gather(root, opted.get("tests") or DEFAULT_TESTS, pattern)

    uncovered = sorted(set(defined) - set(claimed) - ignore)
    stale = sorted(set(claimed) - set(defined) - ignore)
    return (not uncovered and not stale), {
        "defined": len(defined), "claimed": len(claimed),
        "uncovered": uncovered, "stale": stale,
        "stale_in": dict((name, claimed[name]) for name in stale),
    }
