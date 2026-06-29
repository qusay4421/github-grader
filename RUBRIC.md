# Grading rubric

The grader is deliberately strict and skeptical. It scores six dimensions of a public
GitHub profile, weights them, and applies hard ceilings for missing fundamentals. The
weights and heuristics are grounded in what technical recruiters and hiring managers say
they actually look at, not in star counts.

## Sources

These shaped the rubric (read on 2026-06-29):

- gitshare.me, "How Recruiters Actually Evaluate Your GitHub Profile" —
  https://gitshare.me/blog/how-recruiters-actually-evaluate-your-github-profile
  Key points used: recruiters spend 30-60 seconds; the profile README frames the
  narrative; quality over quantity, and forked tutorial repos and abandoned experiments
  *hurt* a profile by diluting signal; each strong repo needs a README that reads like a
  mini case study; commit-message quality and consistency are real signals; star counts
  and streaks matter less than developers assume.
- DEV Community, "What Recruiters Look For in a GitHub Profile" —
  https://dev.to/hexshift/what-recruiters-look-for-in-a-github-profile-and-how-to-optimize-yours-j0e
- Flatiron School, "GitHub Profile and Git Practices for Job Seekers" —
  https://flatironschool.com/blog/github-profile-and-git-practices-for-job-seekers/

General developer-hiring consensus also reflected: pinned repos should show range and
depth (for example a full-stack app, a CLI tool, an API, a data project), tests and CI
signal engineering maturity, and original work matters far more than volume.

## Dimensions and weights

| Dimension | Weight | What it measures |
|-----------|--------|------------------|
| Depth | 25% | Tests, CI, and real build manifests in the strongest repos; a few substantial originals. Confidence is **low**: structure is only a proxy for code quality. |
| Signal | 22% | Originality and signal-to-noise. Forks and tutorial/clone-named repos subtract. |
| Documentation | 18% | Profile README, repo descriptions, READMEs on top repos, licensing. |
| Activity | 15% | Recency, repos updated in the last year, and commit-message quality. |
| Breadth | 12% | Distinct languages across substantial repos (only lightly rewarded). |
| Reception | 8% | Stars and forks, log-scaled and weighted low because they are gameable. |

## Hard ceilings

- No substantial original projects caps the grade at D, regardless of the average.
- Reception can never carry a profile on its own (8% weight).

## Grade bands

A >= 88, A- >= 82, B >= 73, B- >= 66, C >= 58, D >= 48, F below. The bands are set so a
typical student profile lands around C, and A/B require genuine depth, documentation,
consistency, and some real reception.

## What the tool cannot do (stated on every report)

- It judges metadata and repo structure, not actual code quality.
- It cannot see private repos, employer work, or pull requests to other projects.
- Stars and forks are weak signals.
- Commit-message judgement is a small recent sample.

Every dimension reports its own confidence, and "depth" and "reception" are explicitly
low-confidence so the output is never overstated.
