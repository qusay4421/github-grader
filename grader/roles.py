"""Map a graded profile to realistic roles and a company tier. Deliberately strict: a
portfolio is one input among many, and most profiles are not big-tech competitive on
GitHub alone."""

from __future__ import annotations

from collections import Counter

ML_HINTS = ("ml", "machine-learning", "deep-learning", "cv", "opencv", "tensorflow",
            "pytorch", "neural", "vision", "nlp", "model", "classifier", "detection")
SYSTEMS_LANGS = {"Go", "Rust", "C", "C++", "Zig"}
WEB_LANGS = {"JavaScript", "TypeScript", "HTML", "CSS", "Vue", "Svelte"}
JVM_NET = {"Java", "Kotlin", "C#", "Scala"}


def _dominant_languages(repos: list[dict]) -> list[str]:
    subs = [r for r in repos if not r.get("fork") and r.get("size", 0) >= 30]
    counts = Counter(r["language"] for r in subs if r.get("language"))
    return [lang for lang, _ in counts.most_common(3)]


def _looks_ml(repos: list[dict]) -> bool:
    for r in repos:
        text = (r.get("name", "") + " " + (r.get("description") or "") + " " + " ".join(r.get("topics") or [])).lower()
        if any(h in text for h in ML_HINTS):
            return True
    return False


def roles_for(data: dict) -> list[str]:
    repos = data["repos"]
    langs = set(_dominant_languages(repos))
    roles = []
    if _looks_ml(repos) and "Python" in langs:
        roles.append("Machine Learning / Computer Vision")
    if langs & SYSTEMS_LANGS:
        roles.append("Backend / Systems / Infrastructure")
    if langs & WEB_LANGS:
        roles.append("Frontend / Full-stack")
    if langs & JVM_NET:
        roles.append("Backend (JVM / .NET)")
    if "Python" in langs and not roles:
        roles.append("Backend / Data")
    if not roles:
        roles.append("Software Engineer (generalist)")
    return roles


def company_tier(grade: str) -> str:
    if grade in ("A", "A-"):
        return ("Competitive for big tech and top startups on the portfolio, pending "
                "interviews. Verify the depth holds up under questioning.")
    if grade in ("B", "B-"):
        return ("Realistic for scale-ups and strong startups. Big tech is a stretch "
                "without more depth, originality, or real-world impact.")
    if grade == "C":
        return ("Startups, co-ops, and new-grad roles at mid-size companies are "
                "realistic. Not yet competitive for big tech on the portfolio alone.")
    return ("Not yet interview-ready for most roles on the portfolio alone. Build two "
            "or three substantial, documented, tested projects before leaning on GitHub.")


def seniority(data: dict, analysis: dict) -> str:
    depth = analysis["dimensions"]["depth"].score
    years = 0.0
    created = data["profile"].get("created_at")
    if created:
        from .analyze import _years_since
        years = _years_since(created)
    if depth >= 70 and years >= 3:
        return "Junior (entry-level full-time)"
    return "Intern / new-grad"


def fit(data: dict, analysis: dict) -> dict:
    return {
        "seniority": seniority(data, analysis),
        "roles": roles_for(data),
        "companies": company_tier(analysis["grade"]),
        "caveat": ("A portfolio is one input. Interviews, referrals, and resume usually "
                   "matter as much or more, and this tool cannot judge any of them."),
    }
