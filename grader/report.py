"""Render the analysis as a strict, readable text report."""

from __future__ import annotations

from .analyze import WEIGHTS
from .roles import fit

BAR_WIDTH = 24


def _bar(score: float) -> str:
    filled = round(score / 100 * BAR_WIDTH)
    return "[" + "#" * filled + "-" * (BAR_WIDTH - filled) + f"] {score:5.1f}"


def render(data: dict, analysis: dict) -> str:
    p = data["profile"]
    dims = analysis["dimensions"]
    out = []

    name = p.get("name") or p.get("login")
    out.append("=" * 64)
    out.append(f"  GITHUB GRADE: {name}  (@{p.get('login')})")
    out.append("=" * 64)
    out.append(f"  public repos: {p.get('public_repos')}   followers: {p.get('followers')}")
    if p.get("bio"):
        out.append(f"  bio: {p['bio'].strip()}")
    out.append("")

    out.append(f"  OVERALL: {analysis['grade']}   ({analysis['overall']}/100)   "
               f"confidence: {analysis['confidence']}")
    out.append("")

    out.append("  Breakdown (weight in parentheses):")
    for k in sorted(WEIGHTS, key=lambda x: -WEIGHTS[x]):
        d = dims[k]
        out.append(f"    {k:<14} {_bar(d.score)}  ({int(WEIGHTS[k]*100)}%, conf {d.confidence})")
        for note in d.notes[:2]:
            out.append(f"        - {note}")
    out.append("")

    if analysis["flags"]:
        out.append("  RED FLAGS:")
        for f in analysis["flags"]:
            out.append(f"    ! {f}")
        out.append("")

    f = fit(data, analysis)
    out.append("  LIKELY FIT:")
    out.append(f"    level:     {f['seniority']}")
    out.append(f"    roles:     {', '.join(f['roles'])}")
    out.append(f"    companies: {f['companies']}")
    out.append("")

    out.append("  WHERE THIS IS UNCERTAIN:")
    for c in analysis["caveats"]:
        out.append(f"    * {c}")
    out.append(f"    * {f['caveat']}")
    out.append("=" * 64)
    return "\n".join(out)
