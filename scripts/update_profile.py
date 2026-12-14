#!/usr/bin/env python3
"""Generate minimal, theme-adaptive profile SVGs and sync pinned projects into README.md."""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

USERNAME = os.environ.get("GITHUB_USERNAME", "Akshat18104")
DISPLAY_NAME = "Akshat Singh"
TAGLINE = "AI · Machine Learning · Cybersecurity"
GRAPHQL_URL = "https://api.github.com/graphql"

GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    name
    login
    followers {
      totalCount
    }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            date
          }
        }
      }
    }
    pinnedItems(first: 6, types: REPOSITORY) {
      nodes {
        ... on Repository {
          name
          description
          url
          stargazerCount
          forkCount
          primaryLanguage {
            name
            color
          }
        }
      }
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      privacy: PUBLIC
      orderBy: {field: PUSHED_AT, direction: DESC}
    ) {
      totalCount
      nodes {
        name
        description
        url
        stargazerCount
        forkCount
        pushedAt
        primaryLanguage {
          name
          color
        }
        languages(first: 8, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
  }
}
"""

THEMES = {
    "dark": {
        "bg": "#0d1117",
        "card_bg": "#161b22",
        "border": "#30363d",
        "subtle_border": "#21262d",
        "text": "#f0f6fc",
        "muted": "#8b949e",
        "faint": "#484f58",
        "accent": "#58a6ff",
        "accent_soft": "#1f6feb",
        "green": "#3fb950",
        "bar_bg": "#21262d",
        "dot": "#30363d",
        "pill_bg": "#161b22",
    },
    "light": {
        "bg": "#ffffff",
        "card_bg": "#f6f8fa",
        "border": "#d0d7de",
        "subtle_border": "#eaeef2",
        "text": "#1f2328",
        "muted": "#656d76",
        "faint": "#8c959f",
        "accent": "#0969da",
        "accent_soft": "#0969da",
        "green": "#1a7f37",
        "bar_bg": "#eaeef2",
        "dot": "#d0d7de",
        "pill_bg": "#f6f8fa",
    },
}

FALLBACK_LANG_COLORS = {
    "Python": "#3572A5",
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "HTML": "#e34c26",
    "CSS": "#563d7c",
    "Jupyter Notebook": "#DA5B0B",
    "Shell": "#89e051",
    "C++": "#f34b7d",
    "C": "#555555",
}


def fetch_github_data(username: str, token: str) -> dict[str, Any]:
    """Fetch profile statistics, languages, and pinned repos from GitHub GraphQL API."""
    now = dt.datetime.now(dt.timezone.utc)
    one_year_ago = now - dt.timedelta(days=364)

    payload = json.dumps(
        {
            "query": GRAPHQL_QUERY,
            "variables": {
                "login": username,
                "from": one_year_ago.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "to": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        GRAPHQL_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{username}-profile-updater",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    user = data.get("data", {}).get("user")
    if not user:
        raise RuntimeError(f"User '{username}' not found in GitHub API response.")
    return user


def seed_offline_data() -> dict[str, Any]:
    """Provide deterministic initial seed data for local preview before first Action run."""
    today = dt.date.today()
    # Build 26 gentle placeholder weeks for visual preview
    weeks = []
    pattern = [2, 5, 3, 7, 4, 6, 8, 3, 5, 9, 4, 6, 7, 5, 8, 4, 6, 10, 7, 5, 8, 6, 9, 7, 5, 8]
    for w_idx, total in enumerate(pattern):
        days = []
        for d_idx in range(7):
            count = (total + d_idx) % 4 if (w_idx + d_idx) % 2 == 0 else 0
            day_date = today - dt.timedelta(days=(25 - w_idx) * 7 + (6 - d_idx))
            days.append({"contributionCount": count, "date": day_date.isoformat()})
        weeks.append({"contributionDays": days})

    return {
        "name": DISPLAY_NAME,
        "login": USERNAME,
        "followers": {"totalCount": 0},
        "contributionsCollection": {
            "totalCommitContributions": 140,
            "restrictedContributionsCount": 0,
            "contributionCalendar": {
                "totalContributions": 184,
                "weeks": weeks,
            },
        },
        "pinnedItems": {
            "nodes": [
                {
                    "name": "Phishing-and-Smishing-Cybersecurity-Threat-Detection",
                    "description": "AI-powered threat detection with NLP phishing classification and OSINT scraping",
                    "url": f"https://github.com/{USERNAME}/Phishing-and-Smishing-Cybersecurity-Threat-Detection",
                    "stargazerCount": 0,
                    "forkCount": 0,
                    "primaryLanguage": {"name": "Python", "color": "#3572A5"},
                },
                {
                    "name": "web-traffic-anomaly-detector",
                    "description": "ML-based REST API detecting malicious web traffic using Isolation Forest",
                    "url": f"https://github.com/{USERNAME}/web-traffic-anomaly-detector",
                    "stargazerCount": 0,
                    "forkCount": 0,
                    "primaryLanguage": {"name": "Python", "color": "#3572A5"},
                },
                {
                    "name": "fuzzy-ats-optimizer",
                    "description": "Explainable resume optimizer powered by NLP and fuzzy inference",
                    "url": f"https://github.com/{USERNAME}/fuzzy-ats-optimizer",
                    "stargazerCount": 0,
                    "forkCount": 0,
                    "primaryLanguage": {"name": "Python", "color": "#3572A5"},
                },
                {
                    "name": "tower-of-hanoi-ai-planner",
                    "description": "Real-time Tower of Hanoi solver and visualizer using BFS and goal-stack planning",
                    "url": f"https://github.com/{USERNAME}/tower-of-hanoi-ai-planner",
                    "stargazerCount": 0,
                    "forkCount": 0,
                    "primaryLanguage": {"name": "JavaScript", "color": "#f1e05a"},
                },
                {
                    "name": "Fake_news_detector",
                    "description": "Fake news classification pipeline built with machine learning",
                    "url": f"https://github.com/{USERNAME}/Fake_news_detector",
                    "stargazerCount": 0,
                    "forkCount": 0,
                    "primaryLanguage": {"name": "Python", "color": "#3572A5"},
                },
                {
                    "name": "Blood-Bank-management-system",
                    "description": "Web application to digitize blood bank inventory and donor records",
                    "url": f"https://github.com/{USERNAME}/Blood-Bank-management-system",
                    "stargazerCount": 0,
                    "forkCount": 0,
                    "primaryLanguage": {"name": "HTML", "color": "#e34c26"},
                },
            ]
        },
        "repositories": {
            "totalCount": 7,
            "nodes": [
                {
                    "name": "Phishing-and-Smishing-Cybersecurity-Threat-Detection",
                    "stargazerCount": 0,
                    "languages": {
                        "edges": [
                            {"size": 58000, "node": {"name": "Python", "color": "#3572A5"}},
                            {"size": 14000, "node": {"name": "HTML", "color": "#e34c26"}},
                        ]
                    },
                },
                {
                    "name": "web-traffic-anomaly-detector",
                    "stargazerCount": 0,
                    "languages": {
                        "edges": [
                            {"size": 42000, "node": {"name": "Python", "color": "#3572A5"}},
                        ]
                    },
                },
                {
                    "name": "tower-of-hanoi-ai-planner",
                    "stargazerCount": 0,
                    "languages": {
                        "edges": [
                            {"size": 24000, "node": {"name": "JavaScript", "color": "#f1e05a"}},
                            {"size": 9000, "node": {"name": "CSS", "color": "#563d7c"}},
                            {"size": 7000, "node": {"name": "HTML", "color": "#e34c26"}},
                        ]
                    },
                },
            ],
        },
    }


def compute_metrics(user: dict[str, Any]) -> dict[str, Any]:
    """Derive clean summary numbers, weekly spark bars, language shares, and selected repos."""
    contrib = user["contributionsCollection"]
    calendar = contrib["contributionCalendar"]
    total_contributions = calendar["totalContributions"]

    weeks = calendar.get("weeks", [])
    weekly_totals = [
        sum(day["contributionCount"] for day in week["contributionDays"])
        for week in weeks
    ]
    # Keep the most recent 24 weeks for a clean rhythmic bar strip
    recent_weeks = weekly_totals[-24:] if len(weekly_totals) > 24 else weekly_totals

    # Compute current streak from contribution days
    all_days = [day for week in weeks for day in week["contributionDays"]]
    streak = 0
    if all_days:
        # Allow today to be 0 if user hasn't committed yet today
        idx = len(all_days) - 1
        if all_days[idx]["contributionCount"] == 0 and idx > 0:
            idx -= 1
        while idx >= 0 and all_days[idx]["contributionCount"] > 0:
            streak += 1
            idx -= 1

    repos_info = user["repositories"]
    repo_nodes = repos_info.get("nodes", [])
    total_repos = repos_info.get("totalCount", len(repo_nodes))
    total_stars = sum(r.get("stargazerCount", 0) for r in repo_nodes)

    # Aggregate language bytes across owned, non-fork repos
    lang_sizes: dict[str, int] = {}
    lang_colors: dict[str, str] = {}
    for repo in repo_nodes:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            color = edge["node"].get("color") or FALLBACK_LANG_COLORS.get(name, "#8b949e")
            lang_sizes[name] = lang_sizes.get(name, 0) + edge["size"]
            lang_colors[name] = color

    total_bytes = sum(lang_sizes.values()) or 1
    sorted_langs = sorted(lang_sizes.items(), key=lambda kv: kv[1], reverse=True)
    top_langs = []
    other_bytes = 0
    for idx, (name, size) in enumerate(sorted_langs):
        pct = (size / total_bytes) * 100
        if idx < 4 and pct >= 1.5:
            top_langs.append({"name": name, "pct": pct, "color": lang_colors[name]})
        else:
            other_bytes += size
    if other_bytes > 0:
        top_langs.append(
            {
                "name": "Other",
                "pct": (other_bytes / total_bytes) * 100,
                "color": "#8b949e",
            }
        )

    # Normalize percentages to sum cleanly to 100.0
    if top_langs:
        total_pct = sum(l["pct"] for l in top_langs)
        for l in top_langs:
            l["pct"] = round((l["pct"] / total_pct) * 100, 1)

    pinned = [n for n in user.get("pinnedItems", {}).get("nodes", []) if n]
    if not pinned:
        # Fallback to most recently pushed non-fork repos (excluding profile repo itself)
        pinned = [r for r in repo_nodes if r["name"].lower() != USERNAME.lower()][:6]

    return {
        "name": user.get("name") or DISPLAY_NAME,
        "login": user.get("login") or USERNAME,
        "total_contributions": total_contributions,
        "streak": streak,
        "total_repos": total_repos,
        "total_stars": total_stars,
        "recent_weeks": recent_weeks,
        "top_langs": top_langs,
        "pinned": pinned[:6],
    }


def render_header_svg(theme_name: str, metrics: dict[str, Any]) -> str:
    """Render an ultra-clean architectural header SVG."""
    t = THEMES[theme_name]
    name = html.escape(metrics["name"])
    tagline = html.escape(TAGLINE)
    handle = html.escape(f"@{metrics['login']}")

    return f"""<svg width="840" height="148" viewBox="0 0 840 148" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="{name} — {tagline}">
  <defs>
    <pattern id="grid-{theme_name}" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1" fill="{t['dot']}" opacity="0.55" />
    </pattern>
    <radialGradient id="fade-{theme_name}" cx="75%" cy="40%" r="65%">
      <stop offset="0%" stop-color="white" stop-opacity="1" />
      <stop offset="100%" stop-color="white" stop-opacity="0" />
    </radialGradient>
    <mask id="grid-mask-{theme_name}">
      <rect width="840" height="148" fill="url(#fade-{theme_name})" />
    </mask>
    <linearGradient id="accent-line-{theme_name}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0.9" />
      <stop offset="60%" stop-color="{t['green']}" stop-opacity="0.6" />
      <stop offset="100%" stop-color="{t['border']}" stop-opacity="0" />
    </linearGradient>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="839" height="147" rx="14" fill="{t['bg']}" stroke="{t['border']}" />
  <rect x="1" y="1" width="838" height="146" rx="13.5" fill="url(#grid-{theme_name})" mask="url(#grid-mask-{theme_name})" />

  <!-- Subtle top accent bar -->
  <rect x="32" y="28" width="44" height="3" rx="1.5" fill="url(#accent-line-{theme_name})" />

  <!-- Main identity -->
  <text x="32" y="68" class="sans" font-size="30" font-weight="700" letter-spacing="-0.6" fill="{t['text']}">{name}</text>
  <text x="32" y="96" class="sans" font-size="14.5" font-weight="400" fill="{t['muted']}">{tagline}</text>

  <!-- Handle pill on top-right -->
  <rect x="676" y="34" width="132" height="28" rx="14" fill="{t['pill_bg']}" stroke="{t['border']}" />
  <circle cx="693" cy="48" r="3.5" fill="{t['green']}" />
  <text x="704" y="52" class="mono" font-size="12" font-weight="500" fill="{t['muted']}">{handle}</text>

  <!-- Subtle bottom metadata line -->
  <line x1="32" y1="118" x2="808" y2="118" stroke="{t['subtle_border']}" stroke-width="1" />
  <text x="32" y="135" class="mono" font-size="11" fill="{t['faint']}">auto-synced profile · github.com/{html.escape(metrics['login'])}</text>
</svg>
"""


def render_stats_svg(theme_name: str, metrics: dict[str, Any]) -> str:
    """Render a unified minimal bento card with activity spark-bars and language mix."""
    t = THEMES[theme_name]
    total_contrib = metrics["total_contributions"]
    streak = metrics["streak"]
    repos = metrics["total_repos"]
    stars = metrics["total_stars"]
    weeks = metrics["recent_weeks"] or [0] * 24
    langs = metrics["top_langs"]

    # Build 24-week spark bar chart (x: 32..440, y baseline: 176)
    max_w = max(weeks) or 1
    bar_area_x = 32
    bar_width = 11
    bar_gap = 6
    max_bar_h = 46
    baseline_y = 176

    bars_svg = []
    for i, val in enumerate(weeks):
        h = max(4, round((val / max_w) * max_bar_h)) if val > 0 else 3
        x = bar_area_x + i * (bar_width + bar_gap)
        y = baseline_y - h
        opacity = "0.22" if val == 0 else f"{0.45 + 0.55 * (val / max_w):.2f}"
        fill = t["faint"] if val == 0 else t["accent"]
        bars_svg.append(
            f'<rect x="{x}" y="{y}" width="{bar_width}" height="{h}" rx="3" fill="{fill}" opacity="{opacity}" />'
        )

    # Language stacked bar (x: 492..808 => width 316)
    lang_bar_x = 492
    lang_bar_y = 66
    lang_bar_w = 316
    lang_bar_h = 8

    lang_segments = []
    if langs:
        cursor = lang_bar_x
        for idx, lang in enumerate(langs):
            seg_w = (
                (lang_bar_x + lang_bar_w - cursor)
                if idx == len(langs) - 1
                else max(4, round((lang["pct"] / 100.0) * lang_bar_w))
            )
            if seg_w <= 0:
                continue
            lang_segments.append(
                f'<rect x="{cursor}" y="{lang_bar_y}" width="{seg_w}" height="{lang_bar_h}" fill="{html.escape(lang["color"])}" />'
            )
            cursor += seg_w
    else:
        lang_segments.append(
            f'<rect x="{lang_bar_x}" y="{lang_bar_y}" width="{lang_bar_w}" height="{lang_bar_h}" fill="{t["bar_bg"]}" />'
        )

    # Language legend (2 columns inside right panel)
    legend_svg = []
    for idx, lang in enumerate(langs[:6]):
        col = idx % 2
        row = idx // 2
        lx = 492 + col * 162
        ly = 98 + row * 26
        raw_name = "Jupyter" if lang["name"] == "Jupyter Notebook" else lang["name"]
        if len(raw_name) > 13:
            raw_name = raw_name[:12].rstrip() + "…"
        lname = html.escape(raw_name)
        lpct = f"{lang['pct']:.1f}%"
        lcolor = html.escape(lang["color"])
        legend_svg.append(
            f'<circle cx="{lx + 5}" cy="{ly - 4}" r="4" fill="{lcolor}" />'
            f'<text x="{lx + 15}" y="{ly}" class="sans" font-size="12" font-weight="500" fill="{t["text"]}">{lname}</text>'
            f'<text x="{lx + 148}" y="{ly}" text-anchor="end" class="mono" font-size="11.5" fill="{t["muted"]}">{lpct}</text>'
        )

    synced_date = dt.datetime.now(dt.timezone.utc).strftime("%b %d, %Y")

    return f"""<svg width="840" height="206" viewBox="0 0 840 206" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub Activity and Language Breakdown">
  <defs>
    <clipPath id="lang-clip-{theme_name}">
      <rect x="{lang_bar_x}" y="{lang_bar_y}" width="{lang_bar_w}" height="{lang_bar_h}" rx="4" />
    </clipPath>
    <style>
      .sans {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
      .mono {{ font-family: ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, monospace; }}
    </style>
  </defs>

  <rect x="0.5" y="0.5" width="839" height="205" rx="14" fill="{t['bg']}" stroke="{t['border']}" />

  <!-- Vertical divider -->
  <line x1="464" y1="24" x2="464" y2="182" stroke="{t['subtle_border']}" stroke-width="1" />

  <!-- Left panel: Key metrics -->
  <text x="32" y="38" class="mono" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t['muted']}">ACTIVITY · LAST 12 MONTHS</text>

  <text x="32" y="76" class="sans" font-size="26" font-weight="700" letter-spacing="-0.5" fill="{t['text']}">{total_contrib}</text>
  <text x="32" y="94" class="sans" font-size="11.5" fill="{t['muted']}">Contributions</text>

  <text x="150" y="76" class="sans" font-size="26" font-weight="700" letter-spacing="-0.5" fill="{t['text']}">{streak}d</text>
  <text x="150" y="94" class="sans" font-size="11.5" fill="{t['muted']}">Streak</text>

  <text x="246" y="76" class="sans" font-size="26" font-weight="700" letter-spacing="-0.5" fill="{t['text']}">{repos}</text>
  <text x="246" y="94" class="sans" font-size="11.5" fill="{t['muted']}">Public Repos</text>

  <text x="352" y="76" class="sans" font-size="26" font-weight="700" letter-spacing="-0.5" fill="{t['text']}">{stars}</text>
  <text x="352" y="94" class="sans" font-size="11.5" fill="{t['muted']}">Stars</text>

  <!-- 24-week cadence spark-bar -->
  <text x="32" y="120" class="mono" font-size="10" fill="{t['faint']}">24-WEEK CADENCE</text>
  {''.join(bars_svg)}

  <!-- Right panel: Language footprint -->
  <text x="492" y="38" class="mono" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t['muted']}">LANGUAGE MIX</text>
  <rect x="{lang_bar_x}" y="{lang_bar_y}" width="{lang_bar_w}" height="{lang_bar_h}" rx="4" fill="{t['bar_bg']}" />
  <g clip-path="url(#lang-clip-{theme_name})">
    {''.join(lang_segments)}
  </g>

  {''.join(legend_svg)}

  <text x="808" y="182" text-anchor="end" class="mono" font-size="10" fill="{t['faint']}">updated {synced_date} UTC</text>
</svg>
"""


def render_projects_markdown(pinned: list[dict[str, Any]]) -> str:
    """Format pinned repositories into a clean, minimal 2-column HTML table for README.md."""
    if not pinned:
        return "_No pinned repositories found._"

    def format_cell(repo: dict[str, Any]) -> str:
        name = html.escape(repo["name"])
        url = html.escape(repo["url"])
        desc = (repo.get("description") or "No description provided.").strip()
        if len(desc) > 96:
            desc = desc[:93].rstrip() + "..."
        desc = html.escape(desc)
        lang = repo.get("primaryLanguage")
        lang_name = html.escape(lang["name"]) if lang else "Other"
        stars = repo.get("stargazerCount", 0)
        star_text = f" · ★ {stars}" if stars > 0 else ""
        return (
            f'<td width="50%" valign="top">\n'
            f'      <a href="{url}"><strong>{name}</strong></a><br />\n'
            f'      <sub>{desc}</sub><br />\n'
            f'      <sub><code>{lang_name}</code>{star_text}</sub>\n'
            f'    </td>'
        )

    rows = []
    for i in range(0, len(pinned), 2):
        left = format_cell(pinned[i])
        right = (
            format_cell(pinned[i + 1])
            if i + 1 < len(pinned)
            else '<td width="50%"></td>'
        )
        rows.append(f"  <tr>\n    {left}\n    {right}\n  </tr>")

    return "<table>\n" + "\n".join(rows) + "\n</table>"


def update_readme_projects(pinned: list[dict[str, Any]]) -> None:
    """Replace content between <!-- PROJECTS:START --> and <!-- PROJECTS:END --> in README.md."""
    if not README_PATH.exists():
        return
    content = README_PATH.read_text(encoding="utf-8")
    block = render_projects_markdown(pinned)
    pattern = re.compile(
        r"(<!-- PROJECTS:START -->).*?(<!-- PROJECTS:END -->)",
        flags=re.DOTALL,
    )
    if not pattern.search(content):
        return
    updated = pattern.sub(rf"\1\n{block}\n\2", content)
    README_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Update GitHub profile SVGs and README.")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Generate initial assets using local seed data without calling GitHub API.",
    )
    args = parser.parse_args()

    token = os.environ.get("PROFILE_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if args.offline or not token:
        if not args.offline:
            print("No GITHUB_TOKEN/PROFILE_TOKEN set; using offline seed data.")
        user = seed_offline_data()
    else:
        user = fetch_github_data(USERNAME, token)

    metrics = compute_metrics(user)
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    for theme in ("dark", "light"):
        (ASSETS_DIR / f"header-{theme}.svg").write_text(
            render_header_svg(theme, metrics), encoding="utf-8"
        )
        (ASSETS_DIR / f"stats-{theme}.svg").write_text(
            render_stats_svg(theme, metrics), encoding="utf-8"
        )

    update_readme_projects(metrics["pinned"])
    print(f"Generated profile assets for @{metrics['login']} ({len(metrics['pinned'])} projects).")


if __name__ == "__main__":
    main()
