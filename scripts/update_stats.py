"""Refresh assets/animated-stats.svg from GitHub GraphQL contribution data."""
import datetime
import json
import os
import re
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "AyoubAlmhedwe")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
SVG_PATH = os.path.join(os.path.dirname(__file__), "..", "assets", "animated-stats.svg")


def graphql(query: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "AyoubAlmhedwe-Profile-Stats",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    longest = 0
    running = 0
    for d in days:
        if d["contributionCount"] > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0

    current = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            current += 1
        else:
            if d["date"] == datetime.date.today().isoformat() and current == 0:
                continue
            break
    return current, longest


def main() -> None:
    if not TOKEN:
        raise SystemExit("GITHUB_TOKEN is required.")

    query = f"""
    query {{
      user(login: "{USERNAME}") {{
        contributionsCollection {{
          totalCommitContributions
          contributionCalendar {{
            totalContributions
            weeks {{
              contributionDays {{
                date
                contributionCount
              }}
            }}
          }}
        }}
      }}
    }}
    """
    data = graphql(query)["data"]["user"]["contributionsCollection"]
    total = data["contributionCalendar"]["totalContributions"]
    commits = data["totalCommitContributions"]
    days = [
        day
        for week in data["contributionCalendar"]["weeks"]
        for day in week["contributionDays"]
    ]
    current_streak, longest_streak = compute_streaks(days)

    with open(SVG_PATH, "r", encoding="utf-8") as f:
        svg = f.read()

    svg = re.sub(
        r'(<text class="stat-val" y="7">)\d+(</text>\s*<text class="stat-lbl" y="56">Total Contributions)',
        rf"\g<1>{total}\2",
        svg,
    )
    svg = re.sub(
        r'(<text class="stat-val" y="7">)\d+ / \d+(</text>\s*<text class="stat-lbl" y="56">Current / Best Streak)',
        rf"\g<1>{current_streak} / {longest_streak}\2",
        svg,
    )
    svg = re.sub(
        r'(<text class="stat-val" y="7">)\d+(</text>\s*<text class="stat-lbl" y="56">Commits \(Last Year\))',
        rf"\g<1>{commits}\2",
        svg,
    )
    svg = re.sub(r"🔥 \d+d", f"🔥 {current_streak}d", svg)

    with open(SVG_PATH, "w", encoding="utf-8") as f:
        f.write(svg)


if __name__ == "__main__":
    main()
