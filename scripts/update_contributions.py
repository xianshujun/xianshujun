#!/usr/bin/env python3
"""Refresh the bilingual contribution lists using the authenticated GitHub CLI."""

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
from datetime import datetime
from pathlib import Path
from urllib.parse import urlencode

AUTHOR = "xianshujun"
PROJECTS = {
    "kagent-dev/kagent": "kagent",
    "stacklok/toolhive": "ToolHive",
    "modelcontextprotocol/go-sdk": "MCP Go SDK",
    "trpc-group/trpc-agent-go": "tRPC-Agent-Go",
    "a2aproject/a2a-samples": "A2A Samples",
}
README = Path(__file__).resolve().parents[1] / "README.md"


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


def latest_pr(repo):
    seen = set()
    total = None
    latest = None
    page = 1
    while True:
        params = urlencode({
            "q": f"repo:{repo} author:{AUTHOR} is:pr is:merged",
            "sort": "created", "order": "asc", "per_page": 100, "page": page,
        })
        result = subprocess.run(
            ["gh", "api", "--hostname", "github.com", f"search/issues?{params}"],
            check=True, stdout=subprocess.PIPE, timeout=60,
        )
        data = json.loads(result.stdout)
        count = data["total_count"]
        # Search exposes at most 1000 matches. A partial set cannot prove latest.
        if (data["incomplete_results"] is not False or type(count) is not int
                or not 1 <= count <= 1000 or (total is not None and count != total)):
            raise ValueError(f"{repo}: incomplete, empty, or changing search results")
        total = count
        items = data["items"]
        if not isinstance(items, list) or len(items) != min(100, total - len(seen)):
            raise ValueError(f"{repo}: incomplete search page {page}")
        for item in items:
            number = item["number"]
            if (type(number) is not int or number <= 0 or number in seen
                    or item["repository_url"] != f"https://api.github.com/repos/{repo}"
                    or item["user"]["login"].casefold() != AUTHOR
                    or item["state"] != "closed"):
                raise ValueError(f"{repo}: unexpected search hit")
            seen.add(number)
            merged = item["pull_request"]["merged_at"]
            if not isinstance(merged, str) or not merged.endswith("Z"):
                raise ValueError(f"{repo}: missing UTC merge time")
            instant = datetime.fromisoformat(merged[:-1] + "+00:00")
            candidate = (instant, number, safe_title(item["title"]))
            if latest is None or candidate > latest:
                latest = candidate
        if len(seen) == total:
            instant, number, title = latest
            link = f"[#{number} · {title}](https://github.com/{repo}/pull/{number})"
            return link, instant.date()
        page += 1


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


def update(path):
    original = path.read_bytes()
    text = original.decode("utf-8")
    regions = marker_regions(text)
    contributions = [(label, latest_pr(repo)) for repo, label in PROJECTS.items()]
    for start, end, language, newline in reversed(regions):
        rows = []
        for label, (link, date) in contributions:
            display_date = (f"{date.year}年{date.month}月{date.day}日" if language == "zh"
                            else f"{date:%b} {date.day}, {date.year}")
            rows.append(f"- **{label}** · {link} · {display_date}")
        text = text[:start] + newline.join(["", *rows, "", ""]) + text[end:]
    updated = text.encode("utf-8")
    if updated == original:
        return

    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        temp_path = Path(tmp.name)
    try:
        temp_path.write_bytes(updated)
        temp_path.chmod(stat.S_IMODE(path.stat().st_mode))
        if path.read_bytes() != original:
            raise ValueError("README changed during the update")
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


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
