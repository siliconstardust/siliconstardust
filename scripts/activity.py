#!/usr/bin/env python3
"""Draw assets/activity.svg and refresh the "Recently pushed" list in README.md.

Every day you contributed is a star, placed on the calendar and joined in order into a
constellation. Bigger star = more contributions. Works for quiet years as well as busy ones.

Usage: GITHUB_TOKEN=... python3 scripts/activity.py      (add --sample for made-up data)
Python standard library only.
"""
import json
import os
import random
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "scripts" / "activity.json").read_text(encoding="utf-8"))
A, B, BG1, BG2, BG3 = CONFIG["colours"]
USER = CONFIG["username"]
FONT = "font-family:system-ui,Segoe UI,Helvetica,Arial,sans-serif"
QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions
    weeks { contributionDays { contributionCount weekday date } } } }
  repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 30,
    orderBy: {field: PUSHED_AT, direction: DESC}) { totalCount
    nodes { name url pushedAt isArchived isEmpty } } } }"""


def fetch():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN, or use --sample")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stardust"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = json.load(response)
    if data.get("errors") or not data["data"]["user"]:
        raise SystemExit(f"GitHub API error: {data.get('errors') or 'user not found'}")
    return data["data"]["user"]


def sample():
    rnd, today = random.Random(7), date.today()
    start = today - timedelta(days=364 + (today.weekday() + 1) % 7)
    weeks, day, total = [], start, 0
    while day <= today:
        week = []
        for weekday in range(7):
            if day <= today:
                n = rnd.randint(1, 9) if rnd.random() < .16 else 0
                total += n
                week.append({"contributionCount": n, "weekday": weekday, "date": day.isoformat()})
            day += timedelta(days=1)
        weeks.append({"contributionDays": week})
    return {"contributionsCollection": {"contributionCalendar": {"totalContributions": total, "weeks": weeks}},
            "repositories": {"totalCount": 0, "nodes": []}}


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def draw(calendar):
    w, h, left, top = 1200, 490, 60, 132
    weeks = calendar["weeks"]
    dx, dy = (w - 2 * left) / max(1, len(weeks) - 1), 33
    days = [(c, d) for c, week in enumerate(weeks) for d in week["contributionDays"]]
    most = max((d["contributionCount"] for _, d in days), default=0)
    stars, dust, months, last = [], [], [], None
    for c, d in days:
        x, y, n = left + c * dx, top + d["weekday"] * dy, d["contributionCount"]
        if n:
            stars.append((x, y, n, d["date"]))
        else:
            dust.append(f'<circle cx="{x:.0f}" cy="{y}" r="1.3"/>')
    for c, week in enumerate(weeks):
        first = date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last and c < len(weeks) - 2:
            if last is not None or first.day <= 7:
                months.append(f'<text x="{left + c * dx:.0f}" y="392">{first:%b}</text>')
            last = first.month

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{plural(calendar["totalContributions"], "contribution")} on {plural(len(stars), "day")} in the last 12 months">',
           '<style>.t{animation:t 5s ease-in-out infinite}@keyframes t{50%{opacity:.45}}'
           '.l{stroke-dasharray:1;animation:l 14s ease-in-out infinite}@keyframes l{0%{stroke-dashoffset:1}50%,94%{stroke-dashoffset:0;opacity:.6}100%{stroke-dashoffset:0;opacity:0}}'
           f'text{{{FONT}}}.ti{{font-size:26px;font-weight:600;fill:#fff}}.co{{font-size:20px;fill:#c9cfe6;text-anchor:end}}.mo{{font-size:16px;fill:#9aa3c4}}.ca{{font-size:19px;fill:#b4bcd8}}'
           # the picture shrinks to about 350px on a phone, so its text has to grow
           '@media(max-width:600px){.ti{font-size:46px}.co{font-size:36px}.mo{font-size:34px}.ca{font-size:39px}}'
           '@media(prefers-reduced-motion:reduce){*{animation:none!important}.m{display:none}}</style>',
           f'<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG1}"/><stop offset=".55" stop-color="{BG2}"/><stop offset="1" stop-color="{BG3}"/></linearGradient>'
           f'<linearGradient id="ac" gradientUnits="userSpaceOnUse" x1="{left}" x2="{w - left}" y1="0" y2="0"><stop offset="0" stop-color="{A}"/><stop offset="1" stop-color="{B}"/></linearGradient>'
           f'<radialGradient id="ha"><stop offset="0" stop-color="{B}" stop-opacity=".6"/><stop offset="1" stop-color="{A}" stop-opacity="0"/></radialGradient></defs>',
           f'<rect width="{w}" height="{h}" rx="18" fill="url(#bg)"/><g fill="#fff" opacity=".17">{"".join(dust)}</g>']
    if len(stars) > 1:
        path = "M" + "L".join(f"{x:.0f} {y}" for x, y, _, _ in stars)
        # a busy year has many joins, so draw them fainter
        out.append(f'<g opacity="{max(.25, min(1, 60 / len(stars))):.2f}"><path d="{path}" fill="none" stroke="#fff" stroke-opacity=".1" stroke-width="1.4"/>'
                   f'<path class="l" pathLength="1" d="{path}" fill="none" stroke="url(#ac)" stroke-width="2"/></g>'
                   f'<circle class="m" r="4" fill="#fff"><animateMotion path="{path}" dur="{max(16, min(60, len(stars) * .6)):.0f}s" repeatCount="indefinite"/></circle>')
    for i, (x, y, n, _) in enumerate(stars):
        r = 3.2 + 6.3 * (n / most) ** .6
        out.append(f'<g class="t" style="animation-delay:-{i * 37 % 50 / 10}s"><circle cx="{x:.0f}" cy="{y}" r="{r * 2.7:.1f}" fill="url(#ha)"/>'
                   f'<circle cx="{x:.0f}" cy="{y}" r="{r:.1f}" fill="url(#ac)"/><circle cx="{x:.0f}" cy="{y}" r="{r * .42:.1f}" fill="#fff"/></g>')
    out.append(f'<text class="ti" x="34" y="64">My year in stars</text>'
               f'<text class="co" x="{w - 34}" y="64">{plural(calendar["totalContributions"], "contribution")} · {plural(len(stars), "active day")}</text>'
               f'<g class="mo">{"".join(months)}</g>'
               f'<text class="ca" x="34" y="{h - 34}">Each star is a day I contributed. Bigger means more.</text>'
               f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="18" fill="none" stroke="#fff" stroke-opacity=".14" stroke-width="1.5"/></svg>')
    return "".join(out)


def recent(repos):
    skip = {USER.lower()} | {s.lower() for s in CONFIG.get("skip", [])}
    keep = [r for r in repos if r["name"].lower() not in skip and not r["isArchived"] and not r["isEmpty"] and r["pushedAt"]]
    lines = []
    for r in keep[:4]:
        day = datetime.fromisoformat(r["pushedAt"].replace("Z", "+00:00"))
        lines.append(f"- [{r['name']}]({r['url']}), {day.day} {day:%b %Y}")
    return "\n".join(lines)


def main():
    data = sample() if "--sample" in sys.argv else fetch()
    (ROOT / "assets").mkdir(exist_ok=True)
    (ROOT / "assets" / "activity.svg").write_text(draw(data["contributionsCollection"]["contributionCalendar"]), encoding="utf-8")
    block, readme = recent(data["repositories"]["nodes"]), ROOT / "README.md"
    if block:
        body = readme.read_text(encoding="utf-8")
        body = re.sub(r"(<!-- recent:start -->\n).*?(<!-- recent:end -->)", lambda m: f"{m[1]}{block}\n{m[2]}", body, flags=re.S)
        readme.write_text(body, encoding="utf-8")
    print("Updated activity.svg" + (" and README.md" if block else ""))


if __name__ == "__main__":
    main()
