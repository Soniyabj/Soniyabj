
import json
import html
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

# ---------------- CONFIGURATION ----------------

USERNAME = "Soniyabj"
TOKEN = (
    os.environ.get("GH_PROFILE_TOKEN")
    or os.environ.get("GITHUB_TOKEN")
)

if not TOKEN:
    raise RuntimeError("GitHub token is missing.")

# ---------------- FETCH GITHUB DATA ----------------

end_date = datetime.now(timezone.utc)
start_date = end_date - timedelta(days=365)

query = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      repositoriesContributedTo(
        first: 100
        includeUserRepositories: true
        contributionTypes: [COMMIT, PULL_REQUEST, ISSUE, REPOSITORY]
      ) {
        totalCount
        nodes {
          nameWithOwner
          url
        }
      }
    }
  }
}
"""

payload = {
    "query": query,
    "variables": {
        "login": USERNAME,
        "from": start_date.isoformat(),
        "to": end_date.isoformat()
    }
}

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps(payload).encode("utf-8"),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json",
        "User-Agent": "GitHub-Activity-Radar"
    }
)

with urllib.request.urlopen(request, timeout=30) as response:
    result = json.loads(response.read())

if result.get("errors"):
    raise RuntimeError(json.dumps(result["errors"], indent=2))

user = result["data"]["user"]

if user is None:
    raise RuntimeError(f"GitHub user {USERNAME} was not found.")

stats = user["contributionsCollection"]

# ---------------- CONTRIBUTION STATISTICS ----------------

commits = stats["totalCommitContributions"]
pull_requests = stats["totalPullRequestContributions"]
issues = stats["totalIssueContributions"]
reviews = stats["totalPullRequestReviewContributions"]

values = [reviews, issues, pull_requests, commits]

total = sum(values)

percentages = [
    round(value * 100 / total) if total else 0
    for value in values
]

# ---------------- CONTRIBUTED REPOSITORIES ----------------

repository_data = stats["repositoriesContributedTo"]
repositories = repository_data["nodes"]
repository_count = repository_data["totalCount"]

visible_repositories = repositories[:8]
other_count = max(0, repository_count - len(visible_repositories))

# ---------------- SVG DESIGN ----------------

WIDTH = 745
HEIGHT = 342

# GitHub dark theme
BACKGROUND = "#0d1117"
BORDER = "#30363d"
TEXT = "#c9d1d9"
MUTED = "#8b949e"
BLUE = "#58a6ff"
GREEN = "#39d353"

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'xmlns:xlink="http://www.w3.org/1999/xlink" '
    f'width="{WIDTH}" height="{HEIGHT}" '
    f'viewBox="0 0 {WIDTH} {HEIGHT}">',

    # Main panel
    f'<rect x="1" y="1" width="{WIDTH-2}" height="{HEIGHT-2}" '
    f'rx="7" fill="{BACKGROUND}" stroke="{BORDER}"/>',

    # Hireprise-style header badge
    f'<rect x="16" y="17" width="102" height="32" '
    f'rx="6" fill="{BACKGROUND}" stroke="{BORDER}"/>',

    f'<circle cx="32" cy="33" r="10" fill="#161b22" '
    f'stroke="{BORDER}"/>',

    f'<text x="32" y="37" font-size="12" text-anchor="middle" '
    f'fill="{TEXT}" font-weight="bold">S</text>',

    f'<text x="48" y="37" font-size="12" '
    f'font-weight="bold" fill="{TEXT}">@{USERNAME}</text>',

    # Vertical divider
    f'<line x1="372" y1="64" x2="372" y2="326" '
    f'stroke="{BORDER}" stroke-width="1"/>',

    # Left heading
    f'<text x="16" y="94" fill="{TEXT}" '
    f'font-size="14">Activity overview</text>',

    # Contribution description
    f'<text x="16" y="122" fill="{MUTED}" '
    f'font-size="11">Contributed to</text>'
]

# ---------------- REPOSITORY LINKS ----------------

def add_repository_link(name, url, x, y):
    safe_name = html.escape(name, quote=True)
    safe_url = html.escape(url, quote=True)

    svg.append(
        f'<a xlink:href="{safe_url}" target="_blank">'
        f'<text x="{x}" y="{y}" font-size="11" '
        f'fill="{BLUE}">{safe_name}</text>'
        f'</a>'
    )

if visible_repositories:
    y = 151

    for repo in visible_repositories:
        name = repo["nameWithOwner"]
        url = repo["url"]

        # Keep repository names readable in the panel.
        display_name = name
        if len(display_name) > 43:
            display_name = display_name[:40] + "..."

        add_repository_link(display_name, url, 35, y)

        # Small repository bullet
        svg.append(
            f'<circle cx="22" cy="{y-4}" r="2.5" '
            f'fill="{MUTED}"/>'
        )

        y += 21

    if other_count > 0:
        svg.append(
            f'<text x="35" y="{y+2}" fill="{TEXT}" '
            f'font-size="11">and {other_count} other repositories</text>'
        )

else:
    svg.append(
        f'<text x="35" y="151" fill="{MUTED}" '
        f'font-size="11">No contributed repositories found.</text>'
    )

# ---------------- RADAR CHART ----------------

cx = 555
cy = 205
radius = 86

# Order: top, right, bottom, left
angles = [
    -math.pi / 2,
    0,
    math.pi / 2,
    math.pi
]

labels = [
    "Code review",
    "Issues",
    "Pull requests",
    "Commits"
]

def point(angle, distance):
    return (
        cx + distance * math.cos(angle),
        cy + distance * math.sin(angle)
    )

# Grid polygons
for level in [0.25, 0.50, 0.75, 1.0]:
    points = [
        point(angle, radius * level)
        for angle in angles
    ]

    coordinates = " ".join(
        f"{x:.2f},{y:.2f}" for x, y in points
    )

    svg.append(
        f'<polygon points="{coordinates}" '
        f'fill="none" stroke="{BORDER}" stroke-width="1"/>'
    )

# Green axes
for angle in angles:
    x, y = point(angle, radius)

    svg.append(
        f'<line x1="{cx}" y1="{cy}" '
        f'x2="{x:.2f}" y2="{y:.2f}" '
        f'stroke="{GREEN}" stroke-width="1.5"/>'
    )

# Contribution polygon
data_points = [
    point(angle, radius * value / 100)
    for angle, value in zip(angles, percentages)
]

coordinates = " ".join(
    f"{x:.2f},{y:.2f}" for x, y in data_points
)

svg.append(
    f'<polygon points="{coordinates}" '
    f'fill="{GREEN}" fill-opacity="0.22" '
    f'stroke="{GREEN}" stroke-width="2"/>'
)

# Glowing contribution points
for x, y in data_points:
    svg.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" '
        f'r="5" fill="{GREEN}" fill-opacity="0.25"/>'
    )
    svg.append(
        f'<circle cx="{x:.2f}" cy="{y:.2f}" '
        f'r="2.8" fill="#c9ffd4"/>'
    )

# Axis labels and actual percentages
label_positions = [
    (cx, 88, "middle", "top"),
    (cx + radius + 13, cy + 4, "start", "right"),
    (cx, 315, "middle", "bottom"),
    (cx - radius - 13, cy + 4, "end", "left")
]

for i, (label, percentage) in enumerate(
    zip(labels, percentages)
):
    x, y, anchor, position = label_positions[i]

    if position == "top":
        percentage_y = y - 13
        label_y = y

    elif position == "bottom":
        label_y = y + 14
        percentage_y = label_y + 13

    else:
        percentage_y = y - 7
        label_y = y + 8

    svg.append(
        f'<text x="{x}" y="{percentage_y}" '
        f'font-size="11" fill="{MUTED}" '
        f'text-anchor="{anchor}">{percentage}%</text>'
    )

    svg.append(
        f'<text x="{x}" y="{label_y}" '
        f'font-size="11" fill="{MUTED}" '
        f'text-anchor="{anchor}">{label}</text>'
    )

# Center point
svg.append(
    f'<circle cx="{cx}" cy="{cy}" r="2.5" fill="#c9ffd4"/>'
)

# Close SVG
svg.append("</svg>")

# ---------------- SAVE FILE ----------------

output = Path("assets/github-activity-radar.svg")
output.parent.mkdir(parents=True, exist_ok=True)

output.write_text("\n".join(svg), encoding="utf-8")

print("GitHub Activity Overview generated successfully!")
print("Repositories:", repository_count)
print("Commits:", commits)
print("Pull requests:", pull_requests)
print("Issues:", issues)
print("Code reviews:", reviews)
print("Radar chart:", output)
