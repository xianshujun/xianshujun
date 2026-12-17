#!/usr/bin/env python3
"""Refresh the profile animation and both lists from the same five merged PRs."""

import argparse
import json
import os
import re
import stat
import string
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from xml.sax.saxutils import escape

AUTHOR = "xianshujun"
QUERY = f"author:{AUTHOR} is:pr is:merged is:public -user:{AUTHOR}"
LIMIT = 5
README = Path(__file__).resolve().parents[1] / "README.md"
TEMPLATE = Path(__file__).with_name("contributions.svg.in")


@dataclass(frozen=True)
class PullRequest:
    repo: str
    number: int
    title: str
    merged: datetime

    @property
    def project(self):
        return self.repo.split("/")[1]


def safe_title(value):
    if not isinstance(value, str):
        raise ValueError("missing PR title")
    # Keep each title on one line and strip invisible direction/control characters.
    text = "".join(" " if unicodedata.category(c) in {"Cc", "Cf"} else c for c in value)
    text = " ".join(text.split())
    if not text:
        raise ValueError("empty PR title")
    # Entities render as literal text inside the trusted link label, including
    # brackets, HTML, backticks, and any entity supplied by the title itself.
    return "".join(f"&#{ord(c)};" if c in string.punctuation else c for c in text)


def search(query):
    results = {}
    total = None
    page = 1
    while True:
        params = urlencode({
            "q": query, "sort": "created", "order": "desc", "per_page": 100, "page": page,
        })
        result = subprocess.run(
            ["gh", "api", "--hostname", "github.com", f"search/issues?{params}"],
            check=True, stdout=subprocess.PIPE, timeout=60,
        )
        data = json.loads(result.stdout)
        count = data["total_count"]
        # Search exposes at most 1000 matches. A partial set cannot prove latest.
        if (data["incomplete_results"] is not False or type(count) is not int
                or not 0 <= count <= 1000 or (total is not None and count != total)):
            raise ValueError("incomplete or changing search results")
        total = count
        items = data["items"]
        if not isinstance(items, list) or len(items) != min(100, total - len(results)):
            raise ValueError(f"incomplete search page {page}")
        for item in items:
            repo = item["repository_url"].removeprefix("https://api.github.com/repos/")
            number = item["number"]
            if (not re.fullmatch(r"[\w.-]+/[\w.-]+", repo, re.ASCII)
                    or item["repository_url"] != f"https://api.github.com/repos/{repo}"
                    or repo.split("/")[0].casefold() == AUTHOR
                    or type(number) is not int or number <= 0 or (repo, number) in results
                    or item["user"]["login"].casefold() != AUTHOR or item["state"] != "closed"):
                raise ValueError("unexpected search hit")
            merged = item["pull_request"]["merged_at"]
            if not isinstance(merged, str) or not merged.endswith("Z"):
                raise ValueError(f"{repo}: missing UTC merge time")
            instant = datetime.fromisoformat(merged[:-1] + "+00:00")
            results[repo, number] = PullRequest(repo, number, item["title"], instant)
        if len(results) == total:
            return list(results.values())
        page += 1


def latest_prs():
    # GitHub cannot sort search results by merge time. Expand the merge window
    # during quiet periods, rather than limiting the search by creation date.
    today = datetime.now(timezone.utc).date()
    days = 30
    while True:
        since = today - timedelta(days=days)
        prs = search(f"{QUERY} merged:>={since}")
        if len(prs) >= LIMIT:
            return sorted(prs, key=lambda pr: (pr.merged, pr.repo, pr.number), reverse=True)[:LIMIT]
        if since.year <= 2008:
            raise ValueError("fewer than five merged PRs; retaining previous profile")
        days *= 2


def marker_regions(text):
    regions = []
    for language in ("zh", "en"):
        markers = []
        for edge in ("start", "end"):
            marker = f"<!-- contributions:{language}:{edge} -->"
            match = re.search(r"^" + re.escape(marker) + r"(\r?\n|\Z)", text, re.MULTILINE)
            if text.count(marker) != 1 or not match:
                raise ValueError(f"expected one standalone {marker}")
            markers.append(match)
        start, end = markers
        if start.end() > end.start():
            raise ValueError(f"reversed {language} markers")
        regions.append((start.end(), end.start(), language, start.group(1)))
    regions.sort()
    if regions[0][1] > regions[1][0]:
        raise ValueError("overlapping contribution regions")
    return regions


def render_readme(text, prs):
    for start, end, language, newline in reversed(marker_regions(text)):
        rows = []
        for pr in prs:
            date = pr.merged.date()
            display_date = (f"{date.year}年{date.month}月{date.day}日" if language == "zh"
                            else f"{date:%b} {date.day}, {date.year}")
            url = f"https://github.com/{pr.repo}/pull/{pr.number}"
            link = f"[#{pr.number} · {safe_title(pr.title)}]({url})"
            rows.append(f"- **{safe_title(pr.project)}** · {link} · {display_date}")
        text = text[:start] + newline.join(["", *rows, "", ""]) + text[end:]
    return text


def render_svg(prs):
    labels = []
    description = []
    for index, pr in enumerate(prs):
        description.append(f"{pr.repo} #{pr.number}")
        # Leave room for the right-aligned PR number, even for long repo names.
        name = pr.project if len(pr.project) <= 15 else pr.project[:14] + "…"
        y = 36 + 34 * index
        labels.append(f'<text class="project" x="18" y="{y}">{escape(name)}</text>')
        labels.append(f'<text class="number" x="246" y="{y}">#{pr.number}</text>')
    return string.Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        description=escape(", ".join(description)), labels="\n    ".join(labels),
    )


def replace_if_changed(path, original, updated):
    if updated == original:
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_bytes(updated)
        temp_path.chmod(stat.S_IMODE(path.stat().st_mode))
        if path.read_bytes() != original:
            raise ValueError(f"{path.name} changed during the update")
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def update(path):
    svg = path.parent / "assets" / "contributions.svg"
    original = path.read_bytes()
    original_svg = svg.read_bytes()
    prs = latest_prs()
    readme = render_readme(original.decode("utf-8"), prs)
    animation = render_svg(prs)
    replace_if_changed(path, original, readme.encode("utf-8"))
    replace_if_changed(svg, original_svg, animation.encode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--readme", type=Path, default=README, help="override the repository README")
    args = parser.parse_args()
    try:
        update(args.readme)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, AttributeError) as exc:
        sys.exit(f"Contribution update failed: {exc}")


if __name__ == "__main__":
    main()
