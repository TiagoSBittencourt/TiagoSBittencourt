"""Generates dist/arrivals.svg: GitHub totals on an airport board.

Usage: GH_USERNAME=... GITHUB_TOKEN=... python generate_stats.py
"""
import os
import sys
import requests

from paper import INK, IPE, PAPER, mix, n, text, tidy

GRAPHQL_URL = "https://api.github.com/graphql"

def gh_graphql(query: str, variables: dict, token: str) -> dict:
    resp = requests.post(
        GRAPHQL_URL,
        json={"query": query, "variables": variables},
        headers={"Authorization": f"bearer {token}"},
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def fetch_profile(username: str, token: str) -> dict:
    query = """
    query($login: String!) {
      user(login: $login) {
        createdAt
        followers { totalCount }
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes { stargazerCount }
        }
      }
    }
    """
    data = gh_graphql(query, {"login": username}, token)["user"]

    import datetime
    created = datetime.datetime.fromisoformat(data["createdAt"].replace("Z", "+00:00"))
    now = datetime.datetime.now(datetime.timezone.utc)

    total_commits = 0
    total_prs = 0
    total_issues = 0
    total_reviews = 0

    year_query = """
    query($login: String!, $from: DateTime!, $to: DateTime!) {
      user(login: $login) {
        contributionsCollection(from: $from, to: $to) {
          totalCommitContributions
          totalPullRequestContributions
          totalIssueContributions
          totalPullRequestReviewContributions
        }
      }
    }
    """
    year = created.year
    while year <= now.year:
        frm = max(created, datetime.datetime(year, 1, 1, tzinfo=datetime.timezone.utc))
        to = min(now, datetime.datetime(year, 12, 31, 23, 59, 59, tzinfo=datetime.timezone.utc))
        yr = gh_graphql(
            year_query,
            {"login": username, "from": frm.isoformat(), "to": to.isoformat()},
            token,
        )["user"]["contributionsCollection"]
        total_commits += yr["totalCommitContributions"]
        total_prs += yr["totalPullRequestContributions"]
        total_issues += yr["totalIssueContributions"]
        total_reviews += yr["totalPullRequestReviewContributions"]
        year += 1

    repos = data["repositories"]["nodes"]
    total_stars = sum(r["stargazerCount"] for r in repos)

    return {
        "followers": data["followers"]["totalCount"],
        "total_stars": total_stars,
        "total_commits": total_commits,
        "total_prs": total_prs,
        "total_issues": total_issues,
        "total_reviews": total_reviews,
    }


def render_board_svg(username: str, s: dict) -> str:
    """Plain totals, each digit on its own flap."""
    rows = [
        ("Commits", "total_commits"),
        ("Pull requests", "total_prs"),
        ("Reviews", "total_reviews"),
        ("Issues", "total_issues"),
        ("Stars", "total_stars"),
        ("Followers", "followers"),
    ]
    width, height, pad, flap = 792, 154, 25, 21
    col, digits = (width - 2 * pad) / len(rows), 4
    out = []
    for i, (label, key) in enumerate(rows):
        x = pad + i * col
        out.append(text(label, x, 82, 13.5, PAPER))
        value = f"{s[key]}".rjust(digits)
        for j, digit in enumerate(value):
            fx = x + (j - max(0, len(value) - digits)) * (flap + 3)
            out.append(f'<rect x="{n(fx)}" y="94" width="{flap}" height="36" rx="3" fill="{mix(INK, "#000000", .35)}"/>')
            if digit != " ":
                out.append(text(digit, fx + flap / 2, 121, 25, IPE, "mono", "middle"))
            out.append(f'<path stroke="{INK}" d="M{n(fx)} 112h{flap}"/>')
    summary = ", ".join(f"{s[key]:,} {label.lower()}" for label, key in rows)
    return tidy(f'''<svg viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{username} on GitHub: {summary}">
  <rect width="{width}" height="{height}" rx="12" fill="{INK}"/>
  {text("Arrivals", pad, 39, 20, PAPER, "bold")}
  {text("public activity since the first day on GitHub", width - pad, 38, 13, "#b5bac2", anchor="end")}
  <path stroke="{IPE}" stroke-width="2" d="M{pad} 54h{width - 2 * pad}"/>
  {"".join(out)}
</svg>''')


def main():
    username = os.environ.get("GH_USERNAME")
    token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")
    if not username or not token:
        print("Set GH_USERNAME and GH_PAT (or GITHUB_TOKEN) as environment variables.", file=sys.stderr)
        sys.exit(1)

    stats = fetch_profile(username, token)

    os.makedirs("dist", exist_ok=True)
    with open("dist/arrivals.svg", "w", encoding="utf-8") as f:
        f.write(render_board_svg(username, stats))

    print("Generated: dist/arrivals.svg")


if __name__ == "__main__":
    main()
