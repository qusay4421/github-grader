"""Tests for the scoring engine on synthetic profiles (no network)."""

import os
import sys
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from grader.analyze import analyze, grade_letter, score_signal, score_activity, red_flags  # noqa: E402

NOW = datetime.now(timezone.utc)


def iso(days_ago):
    return (NOW - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


def repo(name, **kw):
    base = dict(name=name, fork=False, size=500, description="a real project", language="Python",
                license={"key": "mit"}, stargazers_count=0, forks_count=0,
                pushed_at=iso(20), topics=[])
    base.update(kw)
    return base


def detail(name, readme=True, tests=True, ci=True, manifest=True, msgs=None):
    return dict(name=name, has_readme=readme, has_tests=tests, has_ci=ci, has_manifest=manifest,
                commit_messages=msgs or ["Add WAL recovery for torn writes", "Refactor ring buffer indexing"])


def strong_profile():
    repos = [repo(f"proj-{i}", language=l, stargazers_count=s, size=800)
             for i, (l, s) in enumerate([("Go", 40), ("Python", 12), ("Rust", 5), ("TypeScript", 3), ("C", 1)])]
    details = {r["name"]: detail(r["name"]) for r in repos}
    return {"profile": {"login": "strong", "created_at": iso(1400), "public_repos": 5, "followers": 30},
            "repos": repos, "details": details, "has_profile_readme": True}


def weak_profile():
    repos = [repo("tutorial-react", fork=True), repo("learning-python", fork=True),
             repo("todo-app", size=20, description="", license=None, pushed_at=iso(900)),
             repo("clone-twitter", fork=True)]
    details = {"todo-app": detail("todo-app", readme=False, tests=False, ci=False, manifest=False,
                                  msgs=["update", "fix", "wip", "."])}
    return {"profile": {"login": "weak", "created_at": iso(300), "public_repos": 4, "followers": 1},
            "repos": repos, "details": details, "has_profile_readme": False}


def test_strong_outscores_weak():
    s, w = analyze(strong_profile()), analyze(weak_profile())
    assert s["overall"] > w["overall"] + 25, f"{s['overall']} vs {w['overall']}"
    assert s["grade"] in ("A", "A-", "B", "B-")
    assert w["grade"] in ("D", "F")


def test_weak_profile_raises_flags():
    w = analyze(weak_profile())
    joined = " ".join(w["flags"]).lower()
    assert "fork" in joined and "tests" in joined and "profile readme" in joined
    assert len(w["flags"]) >= 4


def test_no_substantial_originals_caps_grade():
    only_forks = {"profile": {"login": "f", "created_at": iso(200)},
                  "repos": [repo("a", fork=True), repo("b", fork=True)],
                  "details": {}, "has_profile_readme": False}
    res = analyze(only_forks)
    assert res["grade"] in ("D", "F")
    assert any("substantial original" in f.lower() for f in res["flags"])


def test_forks_penalize_signal():
    many_forks = {"repos": [repo("x", fork=(i % 2 == 0)) for i in range(10)],
                  "details": {}, "has_profile_readme": False}
    clean = {"repos": [repo(f"x{i}") for i in range(10)], "details": {}, "has_profile_readme": False}
    assert score_signal(many_forks).score < score_signal(clean).score


def test_generic_commit_messages_lower_activity():
    good = {"repos": [repo("a")], "details": {"a": detail("a", msgs=["Implement quorum reads with read repair"] * 5)}}
    bad = {"repos": [repo("a")], "details": {"a": detail("a", msgs=["update", "fix", "wip", "."])}}
    assert score_activity(good).score > score_activity(bad).score


def test_depth_confidence_is_low():
    # Structure cannot prove code quality, so depth must never claim high confidence.
    assert analyze(strong_profile())["dimensions"]["depth"].confidence == "low"


def test_grade_bands_are_strict():
    assert grade_letter(95, []) == "A"
    assert grade_letter(70, []) == "B-"
    assert grade_letter(60, []) == "C"
    assert grade_letter(30, []) == "F"
    # A profile with no real projects cannot exceed D however high the average.
    assert grade_letter(95, ["No substantial original projects (the core of any portfolio)"]) in ("D", "F")


def _run():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fails = 0
    for t in tests:
        try:
            t()
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            fails += 1
            print(f"FAIL {t.__name__}: {e}")
    print(f"\n{len(tests)-fails}/{len(tests)} passed")
    return fails


if __name__ == "__main__":
    sys.exit(1 if _run() else 0)
