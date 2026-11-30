"""The absence gate: things this project has decided must not appear.

A ratchet asks whether a number got worse. This asks a different and simpler
question — **is this specific thing here at all** — and it is the cheapest
gate in the set to write and the easiest to argue with, so both halves matter.

Every rule carries a **reason**, and the reason is required. A forbidden
pattern with no explanation becomes folklore within a month: the next person
finds the rule, cannot discover why, and either deletes it or works around it.
A rule that says *why* survives the person who wrote it.

Rules live in `kuli.json`, so forbidding something is an edit to a rule file —
which means `kuli duties` requires it to arrive alone, in its own commit, with
a name on it. Adding a prohibition and the code that would have violated it in
one diff is exactly the move that gate exists to stop.

It abstains when nothing is configured. An empty prohibition list is not a
pass; it is a project that has not said what it forbids.
"""

import re
from pathlib import Path

DEFAULT_IN = ("**/*.py", "**/*.js")

#: Directories whose contents are not this project's code.
SKIP = (".git", "__pycache__", "node_modules", ".venv", "venv", "dist",
        "build", ".kuli")


class AbsenceError(Exception):
    """A rule that cannot be used. Never run on a half-understood list."""


def rules(config):
    return (config or {}).get("absence") or []


def _check_rule(rule):
    if not rule.get("pattern"):
        raise AbsenceError("an absence rule has no pattern: %r" % (rule,))
    if not rule.get("why"):
        raise AbsenceError(
            "the absence rule %r has no 'why'. A forbidden pattern with no "
            "reason becomes folklore; say what it is for."
            % rule["pattern"])
    return re.compile(rule["pattern"])


def _wanted(path):
    return not any(part in SKIP for part in path.parts)


def files_for(root, globs):
    base = Path(root)
    found = []
    for pattern in globs:
        found.extend(p for p in base.glob(pattern) if p.is_file() and _wanted(p))
    return sorted(set(found))


def targets(root, rule):
    """The files this rule looks at, minus the ones it exempts.

    `not_in` exists because the useful prohibitions are nearly always
    *almost* universal: no printing anywhere except the one module whose job
    is printing. Without an exemption the rule has to be weakened to a glob
    that no longer says what it means.
    """
    exempt = set(files_for(root, rule.get("not_in") or ()))
    return [p for p in files_for(root, rule.get("in") or DEFAULT_IN)
            if p not in exempt]


def hits(root, rule):
    """Every place this rule's pattern appears, as (path, line number, text)."""
    found = []
    expression = _check_rule(rule)
    for path in targets(root, rule):
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, line in enumerate(text.splitlines(), start=1):
            if expression.search(line):
                found.append((str(path.relative_to(Path(root))), number,
                              line.strip()[:120]))
    return found


def run(root=".", config=None):
    """Returns (ok, report). None means nothing is forbidden yet."""
    configured = rules(config)
    if not configured:
        return None, {"error": "no absence rules in kuli.json. An empty list "
                               "is not a pass; it is a project that has not "
                               "said what it forbids."}
    broken = []
    for rule in configured:
        found = hits(root, rule)
        if found:
            broken.append({"pattern": rule["pattern"], "why": rule["why"],
                           "found": found})
    return (not broken), {"rules": len(configured), "broken": broken}
