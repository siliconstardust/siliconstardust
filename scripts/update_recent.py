"""Rewrite the "Lately" list in README.md with the most recently pushed repos."""
import json
import os
import re
import urllib.request
from datetime import datetime
from pathlib import Path

USER = "siliconstardust"
SKIP = {USER, "na"}  # repos that should never be listed
COUNT = 4


def fetch_repos():
    request = urllib.request.Request(
        f"https://api.github.com/users/{USER}/repos?sort=pushed&per_page=100",
        headers={"Accept": "application/vnd.github+json"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def render(repos):
    own = [r for r in repos if not r["fork"] and not r["archived"] and r["size"] and r["name"] not in SKIP]
    own.sort(key=lambda r: r["pushed_at"], reverse=True)
    lines = []
    for repo in own[:COUNT]:
        day = datetime.strptime(repo["pushed_at"], "%Y-%m-%dT%H:%M:%SZ")
        lines.append(f"- [{repo['name']}]({repo['html_url']}), {day.day} {day:%b %Y}")
    return "\n".join(lines)


def update(text, block):
    return re.sub(
        r"(<!-- recent:start -->\n).*?(\n<!-- recent:end -->)",
        lambda m: m[1] + block + m[2],
        text,
        flags=re.S,
    )


if __name__ == "__main__":
    readme = Path(__file__).resolve().parent.parent / "README.md"
    block = render(fetch_repos())
    if block:
        readme.write_text(update(readme.read_text(encoding="utf-8"), block), encoding="utf-8")
