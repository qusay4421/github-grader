"""Strict, skeptical scoring of a GitHub profile.

Pure functions over the data collected by github.py, so the scoring is testable with
synthetic input and has no network dependency. The rubric and its sources are in
RUBRIC.md. The design bias is harsh: a typical student profile should land around C,
and A/B are reserved for genuine depth, documentation, consistency, and some real
reception. Every dimension reports its own confidence, and structural signals (tests,
CI) are never mistaken for actual code quality.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

# Weights sum to 1. Reception is deliberately small: stars are a weak, gameable signal.
WEIGHTS = {
    "depth": 0.25,
    "signal": 0.22,
    "documentation": 0.18,
    "activity": 0.15,
    "breadth": 0.12,
    "reception": 0.08,
}

GENERIC_MESSAGES = {
    "update", "updates", "fix", "fixes", "fix bug", "bug fix", "wip", "changes",
    "change", "commit", "stuff", "misc", ".", "..", "...", "test", "minor", "edit",
    "final", "done", "asdf", "temp", "cleanup", "update readme", "initial commit",
}

CAVEATS = [
    "This grades public metadata and repository structure, not actual code quality. "
    "A repo can have tests and still be bad, or have none and be excellent.",
    "Stars and forks are weak and gameable signals, so they are weighted low.",
    "Private repos, employer work, and pull requests to other projects are invisible "
    "to this tool and are not counted.",
    "Commit-message quality is judged from a small sample of recent commits.",
]


@dataclass
class Dimension:
    score: float          # 0..100
    confidence: str       # high | medium | low
    notes: list[str] = field(default_factory=list)


def _years_since(iso: str) -> float:
    dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - dt).days / 365.25


def _clamp(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


def _substantial(repos: list[dict]) -> list[dict]:
    # Original (non-fork) repos with more than a trivial amount of content.
    return [r for r in repos if not r.get("fork") and r.get("size", 0) >= 30]


def score_signal(data: dict) -> Dimension:
    """Originality and signal-to-noise: forks and tutorial clones dilute a profile."""
    repos = data["repos"]
    originals = [r for r in repos if not r.get("fork")]
    subs = _substantial(repos)
    total = len(repos)
    forks = total - len(originals)
    tutorialish = [r for r in originals if any(h in r["name"].lower() for h in _TUT)]
    empties = [r for r in originals if r.get("size", 0) < 10]

    notes = []
    score = min(len(subs) * 11, 80)  # roughly 7 substantial repos to reach 80
    if total > 4 and forks / total > 0.5:
        score -= 20
        notes.append(f"{forks}/{total} repos are forks, which dilutes the signal")
    elif total > 4 and forks / total > 0.3:
        score -= 10
    if tutorialish:
        score -= min(len(tutorialish) * 6, 24)
        notes.append(f"{len(tutorialish)} repo name(s) look tutorial/clone-style")
    if empties:
        score -= min(len(empties) * 3, 15)
    if not subs:
        notes.append("no substantial original repositories found")
    return Dimension(_clamp(score), "high", notes)


def score_documentation(data: dict) -> Dimension:
    originals = [r for r in data["repos"] if not r.get("fork")]
    details = list(data["details"].values())
    notes = []

    score = 0.0
    score += 18 if data.get("has_profile_readme") else 0
    if not data.get("has_profile_readme"):
        notes.append("no profile README to frame the work")

    if originals:
        described = sum(1 for r in originals if (r.get("description") or "").strip())
        score += 24 * (described / len(originals))
    if details:
        readme_frac = sum(1 for d in details if d["has_readme"]) / len(details)
        score += 38 * readme_frac
        if readme_frac < 0.6:
            notes.append("several top repos have no README (the part everyone reads)")
    licensed = sum(1 for r in (originals or []) if r.get("license"))
    if originals:
        score += 20 * (licensed / len(originals))

    return Dimension(_clamp(score), "medium",
                     notes or ["README presence is checked, but not its quality"])


def score_depth(data: dict) -> Dimension:
    """Substance: tests, CI, real build manifests in the strongest repos. Confidence is
    low on purpose, because structure is only a proxy for code quality."""
    details = list(data["details"].values())
    subs = _substantial(data["repos"])
    notes = ["structure is a proxy: presence of tests/CI does not prove the code is good"]
    if not details:
        return Dimension(0.0, "low", ["no original repos substantial enough to inspect"])

    tests = sum(1 for d in details if d["has_tests"]) / len(details)
    ci = sum(1 for d in details if d["has_ci"]) / len(details)
    manifest = sum(1 for d in details if d["has_manifest"]) / len(details)

    score = 38 * tests + 22 * ci + 20 * manifest
    score += min(len(subs), 5) * 4  # a few substantial repos, capped
    if tests == 0:
        notes.append("no tests found in any examined repo")
    return Dimension(_clamp(score), "low", notes)


def score_activity(data: dict) -> Dimension:
    repos = data["repos"]
    details = list(data["details"].values())
    notes = []
    if not repos:
        return Dimension(0.0, "low", ["no repositories"])

    most_recent = max((r.get("pushed_at") or "" for r in repos), default="")
    stale_years = _years_since(most_recent) if most_recent else 99
    recent = 35 if stale_years < 0.25 else 22 if stale_years < 1 else 5
    if stale_years > 1:
        notes.append(f"no public push in about {stale_years:.0f} year(s)")

    updated_last_year = sum(1 for r in repos if r.get("pushed_at") and _years_since(r["pushed_at"]) < 1)
    consistency = min(updated_last_year * 5, 30)

    msgs = [m.lower().strip() for d in details for m in d["commit_messages"]]
    descriptive = [m for m in msgs if m not in GENERIC_MESSAGES and len(m) >= 18]
    msg_score = 35 * (len(descriptive) / len(msgs)) if msgs else 0
    if msgs and len(descriptive) / len(msgs) < 0.4:
        notes.append("many commit messages are generic ('update', 'fix')")

    return Dimension(_clamp(recent + consistency + msg_score), "medium", notes)


def score_breadth(data: dict) -> Dimension:
    subs = _substantial(data["repos"])
    langs = {r.get("language") for r in subs if r.get("language")}
    table = {0: 0, 1: 30, 2: 55, 3: 75, 4: 88}
    score = table.get(len(langs), 95)
    return Dimension(float(score), "high",
                     [f"{len(langs)} language(s) across substantial repos"])


def score_reception(data: dict) -> Dimension:
    import math
    originals = [r for r in data["repos"] if not r.get("fork")]
    stars = sum(r.get("stargazers_count", 0) for r in originals)
    forks = sum(r.get("forks_count", 0) for r in originals)
    score = _clamp(math.log2(1 + stars) * 9 + math.log2(1 + forks) * 5)
    return Dimension(score, "low",
                     [f"{stars} stars, {forks} forks across original repos (weak signal)"])


_TUT = ("tutorial", "learning", "practice", "demo", "hello-world", "bootcamp",
        "course", "exercise", "clone", "todo-app", "first-", "test-repo")


def red_flags(data: dict) -> list[str]:
    flags = []
    repos = data["repos"]
    originals = [r for r in repos if not r.get("fork")]
    subs = _substantial(repos)
    details = list(data["details"].values())
    if not subs:
        flags.append("No substantial original projects (the core of any portfolio)")
    if repos and (len(repos) - len(originals)) / len(repos) > 0.5:
        flags.append("Most repositories are forks rather than original work")
    if details and not any(d["has_tests"] for d in details):
        flags.append("No tests in any of the strongest repos")
    if details and sum(1 for d in details if d["has_readme"]) / len(details) < 0.5:
        flags.append("Most top repos lack a README")
    most_recent = max((r.get("pushed_at") or "" for r in repos), default="")
    if not most_recent or _years_since(most_recent) > 1:
        flags.append("No public activity in over a year")
    if not data.get("has_profile_readme"):
        flags.append("No profile README")
    return flags


def grade_letter(overall: float, flags: list[str]) -> str:
    # Hard ceilings: a profile with no real projects cannot score above D no matter what
    # the weighted average says.
    if any("No substantial original" in f for f in flags):
        overall = min(overall, 48)
    if overall >= 88:
        return "A"
    if overall >= 82:
        return "A-"
    if overall >= 73:
        return "B"
    if overall >= 66:
        return "B-"
    if overall >= 58:
        return "C"
    if overall >= 48:
        return "D"
    return "F"


def analyze(data: dict) -> dict:
    dims = {
        "depth": score_depth(data),
        "signal": score_signal(data),
        "documentation": score_documentation(data),
        "activity": score_activity(data),
        "breadth": score_breadth(data),
        "reception": score_reception(data),
    }
    overall = sum(dims[k].score * WEIGHTS[k] for k in WEIGHTS)
    flags = red_flags(data)
    grade = grade_letter(overall, flags)
    # Overall confidence is the weakest-link of the heavily weighted dimensions.
    low = any(dims[k].confidence == "low" for k in ("depth", "signal"))
    confidence = "low" if low else "medium"
    return {
        "dimensions": dims,
        "overall": round(overall, 1),
        "grade": grade,
        "flags": flags,
        "confidence": confidence,
        "caveats": CAVEATS,
    }
