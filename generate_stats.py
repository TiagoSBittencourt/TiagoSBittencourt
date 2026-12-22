import os
import sys
import requests

# ---------- Palette (Ravenclaw blue and bronze, same as the portfolio) ----------
BG = "#0e1c3a"
BORDER = "#35568f"
TITLE = "#e0a573"    # bronze
TEXT = "#eaf4fa"
MUTED = "#b9cadb"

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


def render_owls_svg(username: str, s: dict) -> str:
    """The O.W.L. report: plain totals, no invented grades."""
    subjects = [
        ("Commits", "total_commits"),
        ("Pull requests", "total_prs"),
        ("Reviews", "total_reviews"),
        ("Issues", "total_issues"),
        ("Stars", "total_stars"),
        ("Followers", "followers"),
    ]
    width, height, pad = 792, 150, 25
    col = (width - 2 * pad) / len(subjects)
    font = "Georgia, 'Times New Roman', serif"
    cells = "".join(
        f'<text x="{pad + i * col:.0f}" y="98" fill="{TITLE}" font-size="34" font-family="{font}">{s[key]:,}</text>'
        f'<text x="{pad + i * col:.0f}" y="122" fill="{TEXT}" font-size="14" font-family="Segoe UI, Helvetica, Arial, sans-serif">{label}</text>'
        for i, (label, key) in enumerate(subjects)
    )
    summary = ", ".join(f"{s[key]:,} {label.lower()}" for label, key in subjects)
    return f'''<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{username} on GitHub: {summary}">
  <rect x="0.5" y="0.5" rx="12" width="{width - 1}" height="{height - 1}" fill="{BG}" stroke="{BORDER}"/>
  <text x="{pad}" y="36" fill="{TEXT}" font-size="20" font-family="{font}">O.W.L. report</text>
  <text x="{width - pad}" y="36" fill="{MUTED}" font-size="13" font-family="Segoe UI, Helvetica, Arial, sans-serif" text-anchor="end">public activity since the first day on GitHub</text>
  <path stroke="{BORDER}" d="M{pad} 52H{width - pad}"/>
  {cells}
</svg>'''


def main():
    username = os.environ.get("GH_USERNAME")
    token = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")
    if not username or not token:
        print("Set GH_USERNAME and GH_PAT (or GITHUB_TOKEN) as environment variables.", file=sys.stderr)
        sys.exit(1)

    stats = fetch_profile(username, token)

    os.makedirs("dist", exist_ok=True)
    with open("dist/owls.svg", "w", encoding="utf-8") as f:
        f.write(render_owls_svg(username, stats))

    print("Generated: dist/owls.svg")


if __name__ == "__main__":
    main()
