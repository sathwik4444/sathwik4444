#!/usr/bin/env python3
"""Generate a clean, design-system-matched GitHub metrics SVG from real API data."""

import json
import os
import urllib.request
from collections import Counter
from datetime import datetime, timezone

USER = os.environ.get("GITHUB_USER", "sathwik4444")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_PATH = os.environ.get("OUT_PATH", "assets/metrics.svg")

LANG_COLORS = {
    "Rust": "#dea584",
    "Python": "#3572A5",
    "Shell": "#89e051",
    "Kotlin": "#A97BFF",
    "HTML": "#e34c26",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "C": "#555555",
    "C++": "#f34b7d",
}


def graphql(query: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode("utf-8"),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "sathwik4444-profile-metrics",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    if not TOKEN:
        raise SystemExit("GITHUB_TOKEN is required")

    query = f"""
    {{
      user(login: "{USER}") {{
        followers {{ totalCount }}
        repositories(first: 100, ownerAffiliations: OWNER) {{
          totalCount
          nodes {{
            isPrivate
            stargazerCount
            primaryLanguage {{ name }}
          }}
        }}
        contributionsCollection {{
          totalCommitContributions
          restrictedContributionsCount
          contributionCalendar {{ totalContributions }}
        }}
      }}
    }}
    """
    data = graphql(query)["data"]["user"]
    contrib = data["contributionsCollection"]
    repos = data["repositories"]["nodes"]

    total_contrib = contrib["contributionCalendar"]["totalContributions"]
    public_commits = contrib["totalCommitContributions"]
    private_contrib = contrib["restrictedContributionsCount"]
    total_repos = data["repositories"]["totalCount"]
    public_repos = sum(1 for r in repos if not r["isPrivate"])
    stars = sum(r["stargazerCount"] for r in repos if not r["isPrivate"])
    followers = data["followers"]["totalCount"]

    lang_counts = Counter(
        r["primaryLanguage"]["name"]
        for r in repos
        if r.get("primaryLanguage") and r["primaryLanguage"].get("name")
    )
    top_langs = lang_counts.most_common(4)
    total_lang_repos = sum(c for _, c in top_langs) or 1

    bar_x = 492
    bar_w = 388
    cursor_x = bar_x
    bar_segments = []
    legend_items = []

    for i, (lang, count) in enumerate(top_langs):
        seg_w = round((count / total_lang_repos) * bar_w)
        if i == len(top_langs) - 1:
            seg_w = max(0, (bar_x + bar_w) - cursor_x)
        color = LANG_COLORS.get(lang, "#58a6ff")
        bar_segments.append(
            f'<rect x="{cursor_x}" y="82" width="{seg_w}" height="10" fill="{color}"/>'
        )
        cursor_x += seg_w

        lx = 492 + (i % 2) * 204
        ly = 114 + (i // 2) * 22
        pct = round((count / total_lang_repos) * 100)
        legend_items.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4" fill="{color}"/>'
            f'<text x="{lx + 16}" y="{ly}" fill="#c9d1d9" font-size="11.5" class="mono">{lang}</text>'
            f'<text x="{lx + 118}" y="{ly}" fill="#8b949e" font-size="11.5" class="mono">{pct}% ({count})</text>'
        )

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d UTC")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 172" width="920" height="172" role="img" aria-label="Live GitHub Metrics for {USER}">
  <defs>
    <clipPath id="langBarClip">
      <rect x="{bar_x}" y="82" width="{bar_w}" height="10" rx="5"/>
    </clipPath>
    <style>
      .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif; }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="919" height="171" rx="12" fill="#0d1117" stroke="#30363d" stroke-width="1"/>

  <!-- Left: Verified Activity Stats -->
  <text x="28" y="30" fill="#8b949e" font-size="10.5" class="mono" letter-spacing="1.2">GITHUB METRICS  /  LIVE SNAPSHOT</text>

  <text x="28" y="72" fill="#f0f6fc" font-size="26" font-weight="700" class="sans">{total_contrib:,}</text>
  <text x="28" y="90" fill="#8b949e" font-size="11" class="mono">contributions (12m)</text>

  <text x="192" y="72" fill="#f0f6fc" font-size="26" font-weight="700" class="sans">{total_repos}</text>
  <text x="192" y="90" fill="#8b949e" font-size="11" class="mono">repos ({public_repos} public)</text>

  <text x="334" y="72" fill="#f0f6fc" font-size="26" font-weight="700" class="sans">{stars}</text>
  <text x="334" y="90" fill="#8b949e" font-size="11" class="mono">public stars</text>

  <line x1="28" y1="108" x2="438" y2="108" stroke="#21262d" stroke-width="1"/>
  <text x="28" y="130" fill="#8b949e" font-size="11" class="mono">Commits: <tspan fill="#c9d1d9">{public_commits:,} public</tspan>  ·  <tspan fill="#c9d1d9">{private_contrib:,} private</tspan>  ·  Followers: <tspan fill="#c9d1d9">{followers}</tspan></text>

  <!-- Divider -->
  <line x1="464" y1="24" x2="464" y2="148" stroke="#21262d" stroke-width="1"/>

  <!-- Right: Repository Language Distribution -->
  <text x="492" y="30" fill="#8b949e" font-size="10.5" class="mono" letter-spacing="1.2">TOP LANGUAGES BY REPOSITORY</text>
  <text x="492" y="64" fill="#c9d1d9" font-size="12" class="sans">Primary language distribution across owned repositories</text>

  <rect x="{bar_x}" y="82" width="{bar_w}" height="10" rx="5" fill="#21262d"/>
  <g clip-path="url(#langBarClip)">
    {"".join(bar_segments)}
  </g>

  {"".join(legend_items)}
  <text x="892" y="158" text-anchor="end" fill="#6e7681" font-size="9.5" class="mono">auto-synced {updated}</text>
</svg>
"""

    os.makedirs(os.path.dirname(OUT_PATH) or ".", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {OUT_PATH} ({total_contrib} contributions, {total_repos} repos)")


if __name__ == "__main__":
    main()
