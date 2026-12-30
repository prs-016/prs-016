"""Count commits in public repositories and write assets/stats.json.

Clones every public, non-fork repository the account owns plus the team
repositories in config.json, and reads the git log. Standard library only.

  python scripts/collect.py                 # list repos through the GitHub API
  python scripts/collect.py --clones DIR    # reuse bare clones named owner@repo
"""
import argparse
import collections
import datetime as dt
import json
import os
import pathlib
import re
import subprocess
import tempfile
import urllib.request
import zoneinfo

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "scripts/config.json").read_text())

HOME = zoneinfo.ZoneInfo("America/Los_Angeles")
LANGS = {
    ".py": "Python", ".ipynb": "Jupyter", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".html": "HTML",
    ".css": "CSS", ".c": "C / C++", ".h": "C / C++", ".cpp": "C / C++", ".hpp": "C / C++",
    ".sql": "SQL", ".sh": "Shell", ".rs": "Rust", ".go": "Go", ".java": "Java", ".r": "R",
}
SKIP = re.compile(r"(^|/)(node_modules|cdk\.out|dist|build|venv|\.venv|vendor|site-packages|__pycache__|\.next)/|\.min\.")


def owned_repos():
    out, page = [], 1
    while True:
        req = urllib.request.Request(
            f"https://api.github.com/users/{CFG['login']}/repos?per_page=100&page={page}")
        if os.environ.get("GITHUB_TOKEN"):
            req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
        with urllib.request.urlopen(req) as r:
            batch = json.load(r)
        out += [x["full_name"] for x in batch if not x["fork"] and not x["private"]
                and x["name"] != CFG["login"]]
        if len(batch) < 100:
            return out
        page += 1


def clone(repos, dest):
    for r in repos:
        d = dest / r.replace("/", "@")
        res = subprocess.run(["git", "clone", "-q", "--bare", "--filter=blob:none",
                              f"https://github.com/{r}", str(d)],
                             env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        if res.returncode:
            # A missing repo would silently shrink every number, so stop instead.
            raise SystemExit(f"could not clone {r}")


def read_log(path):
    out = subprocess.run(
        ["git", "-C", str(path), "log", "HEAD", "--no-merges", "--no-renames", "--name-only",
         "--date=iso-strict", "--format=%x01%H%x02%an%x02%ad"],
        capture_output=True, text=True, errors="replace").stdout
    for chunk in out.split("\x01")[1:]:
        head, _, files = chunk.partition("\n")
        sha, name, date = head.split("\x02")
        if name in CFG["author_names"]:
            when = dt.datetime.fromisoformat(date)
            if not when.utcoffset():      # made on a cloud machine set to UTC
                when = when.astimezone(HOME)
            yield sha, when, [f for f in files.split("\n") if f]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--clones", type=pathlib.Path)
    a = ap.parse_args()
    tmp = tempfile.TemporaryDirectory()
    base = a.clones or pathlib.Path(tmp.name)
    if not a.clones:
        clone(owned_repos() + CFG["team_repos"], base)

    seen, hours, months = set(), [0] * 24, collections.Counter()
    files, repos, days = set(), set(), set()
    for d in sorted(base.iterdir()):
        for sha, when, touched in read_log(d):
            if sha in seen:
                continue
            seen.add(sha)
            repos.add(d.name)
            days.add(when.date())
            hours[when.hour] += 1
            months[when.strftime("%Y-%m")] += 1
            for f in touched:
                lang = LANGS.get(pathlib.PurePosixPath(f).suffix.lower())
                if lang and not SKIP.search(f):
                    files.add((d.name, f, lang))
    langs = collections.Counter(l for _, _, l in files)
    y, m = map(int, min(months).split("-"))
    today, series = dt.date.today(), []
    while (y, m) <= (today.year, today.month):
        series.append([f"{y}-{m:02}", months[f"{y}-{m:02}"]])
        y, m = (y, m + 1) if m < 12 else (y + 1, 1)
    (ROOT / "assets/stats.json").write_text(json.dumps({
        "commits": len(seen), "repos": len(repos), "active_days": len(days),
        "months": series, "hours": hours, "languages": langs.most_common(),
    }, indent=1) + "\n")


if __name__ == "__main__":
    main()
