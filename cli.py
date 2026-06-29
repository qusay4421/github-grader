"""Grade a GitHub profile, strictly.

    python cli.py <github-url-or-username>
    python cli.py torvalds --json

Set GITHUB_TOKEN to raise the API rate limit from 60 to 5000 requests/hour.
"""

import argparse
import json
import sys

from grader import collect, analyze, render, UserNotFound
from grader.analyze import WEIGHTS
from grader.roles import fit


def main() -> None:
    p = argparse.ArgumentParser(description="Strictly grade a GitHub profile")
    p.add_argument("user", help="github username or profile URL")
    p.add_argument("--top", type=int, default=8, help="how many top repos to inspect deeply")
    p.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = p.parse_args()

    try:
        data = collect(args.user, top_n=args.top)
    except UserNotFound as e:
        sys.exit(f"GitHub user not found: {e}")
    except RuntimeError as e:
        sys.exit(str(e))

    analysis = analyze(data)

    if args.json:
        out = {
            "user": data["profile"].get("login"),
            "overall": analysis["overall"],
            "grade": analysis["grade"],
            "confidence": analysis["confidence"],
            "dimensions": {k: {"score": v.score, "confidence": v.confidence, "notes": v.notes}
                           for k, v in analysis["dimensions"].items()},
            "weights": WEIGHTS,
            "flags": analysis["flags"],
            "fit": fit(data, analysis),
            "caveats": analysis["caveats"],
        }
        print(json.dumps(out, indent=2))
    else:
        print(render(data, analysis))


if __name__ == "__main__":
    main()
