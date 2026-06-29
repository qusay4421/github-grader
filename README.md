# github-grader

Point it at a GitHub profile and it scrapes the public data through the GitHub API,
grades the projects strictly against a researched rubric, flags problems, and suggests
realistic roles and a company tier. It is built to be skeptical, not flattering, and it
says where it is uncertain.

Zero runtime dependencies (Python standard library only).

## Run

```sh
python cli.py <github-username-or-url>
python cli.py torvalds
python cli.py https://github.com/qusay4421 --json
```

Set `GITHUB_TOKEN` to raise the API rate limit from 60 to 5000 requests/hour:

```sh
GITHUB_TOKEN=ghp_xxx python cli.py someuser
```

## What it scores

Six weighted dimensions: depth (tests/CI/build files in the top repos), signal
(originality vs forks and tutorial clones), documentation (profile and repo READMEs),
activity (recency and commit-message quality), breadth (languages), and reception (stars
and forks, weighted low). The weights and heuristics are grounded in what recruiters say
they look at; the rubric and its sources are in [RUBRIC.md](RUBRIC.md).

The output is a grade, a per-dimension breakdown with confidence, red flags, a likely
level and roles, and a company tier, followed by an explicit list of what the tool could
not assess.

## Honest limits

This grades public metadata and repository structure, not actual code quality. It cannot
see private repos, employer work, or contributions to other projects, and stars are a
weak signal. Treat the grade as one rough input, not a verdict. Depth and reception are
reported as low-confidence on purpose, so the result is never overstated.

## How it is strict

- Forks and tutorial/clone-named repos subtract from the originality score.
- A profile with no substantial original projects is capped at D no matter what.
- Reception (stars) is only 8% of the grade, so fame cannot carry a thin portfolio.
- Bands are set so a typical student profile lands around C.

## Layout

```
grader/github.py    fetch profile, repos, top-repo file lists and commit samples
grader/analyze.py   the strict scoring engine (pure, unit tested)
grader/roles.py     role and company-tier mapping
grader/report.py    text report rendering
cli.py              command-line entry (text or --json)
RUBRIC.md           the rubric and its cited sources
tests/              scoring tests on synthetic profiles
```

## Test

```sh
python tests/test_analyze.py     # or: python -m pytest tests/
```
