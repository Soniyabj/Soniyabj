
import json
import math
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

USERNAME = "Soniyabj"
TOKEN = os.environ["GITHUB_TOKEN"]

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
    data=json.dumps(payload).encode(),
    headers={
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read())

if "errors" in result:
    raise RuntimeError(result["errors"])

stats = result["data"]["user"]["contributionsCollection"]

values = [
    stats["totalCommitContributions"],
    stats["totalPullRequestContributions"],
    stats["totalIssueContributions"],
    stats["totalPullRequestReviewContributions"]
]

labels = ["Commits", "Pull Requests", "Issues", "Code Reviews"]

total = sum(values)
percentages = [
    round(value * 100 / total) if total else 0
    for value in values
]

# Create SVG radar chart
width = 600
height = 350
cx, cy = 300, 175
radius = 105

angles = [
    -math.pi / 2,
    0,
    math.pi / 2,
    math.pi
]

def point(angle, distance):
    return (
        cx + distance * math.cos(angle),
        cy + distance * math.sin(angle)
    )

svg = [
    f'<svg xmlns="http://www.w3.org/2000/svg" '
    f'width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    '<rect width="100%" height="100%" fill="#0d1117"/>',
    '<line x1="20" y1="12" x2="580" y2="12" stroke="#30363d"/>',
]

# Grid and axes
for level in [0.25, 0.5, 0.75, 1]:
    pts = [
        point(angle, radius * level)
        for angle in angles
    ]
    coords = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    svg.append(
        f'<polygon points="{coords}" fill="none" '
        f'stroke="#30363d" stroke-width="1"/>'
    )

for angle in angles:
    x, y = point(angle, radius)
    svg.append(
        f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" '
        f'y2="{y:.1f}" stroke="#30363d"/>'
    )

# Radar values
data_points = [
    point(angle, radius * value / 100)
    for angle, value in zip(angles, percentages)
]

coords = " ".join(
    f"{x:.1f},{y:.1f}" for x, y in data_points
)

svg.append(
    f'<polygon points="{coords}" fill="#39d353" '
    'fill-opacity="0.20" stroke="#39d353" stroke-width="2"/>'
)

# Labels and percentages
positions = [
    (cx, 28),
    (cx + radius + 40, cy + 4),
    (cx, 325),
    (cx - radius - 40, cy + 4)
]

for i, (label, percentage) in enumerate(zip(labels, percentages)):
    x, y = positions[i]
    anchor = "middle" if i in [0, 2] else (
        "start" if i == 1 else "end"
    )

    svg.append(
        f'<text x="{x}" y="{y}" fill="#8b949e" '
        f'font-size="12" text-anchor="{anchor}">'
        f'{percentage}%</text>'
    )

    label_y = y + 15 if i in [0, 2] else y
    svg.append(
        f'<text x="{x}" y="{label_y}" fill="#c9d1d9" '
        f'font-size="12" text-anchor="{anchor}">'
        f'{label}</text>'
    )

for x, y in data_points:
    svg.append(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" '
        'fill="#39d353" stroke="#c9ffd4" stroke-width="1"/>'
    )

svg.append('</svg>')

output = Path("assets/github-activity-radar.svg")
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text("\n".join(svg), encoding="utf-8")

print("GitHub radar chart generated successfully!")
