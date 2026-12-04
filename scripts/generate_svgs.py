#!/usr/bin/env python3
"""
Ayaan (@ayaaninframes) - GitHub profile asset generator
=======================================================
Zero-dependency (standard library only) generator that queries the public
GitHub REST API for AYAAN7t8 and renders self-contained, SMIL/CSS-animated
SVGs into ./assets/ :

    assets/hero-banner.svg        obsidian bento hero + animated Y-monogram badge
    assets/typing.svg             self-hosted volt-lime typing banner w/ blinking cursor
    assets/cta-instagram.svg      #CCFF00 pill CTA (#050505 text)
    assets/bento-stats.svg        4-card live stats row
    assets/featured-projects.svg  2 featured repo cards with live stars / forks

Run locally:   python scripts/generate_svgs.py
Optional:      export GITHUB_TOKEN=...   (raises the API rate limit)
"""

import datetime
import html
import json
import os
import textwrap
import urllib.error
import urllib.request

# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
USER = "AYAAN7t8"
HANDLE = "@ayaaninframes"
INSTAGRAM_URL = "https://instagram.com/ayaaninframes"

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ASSETS = os.path.join(ROOT, "assets")

# Design tokens ------------------------------------------------------------- #
BG = "#070809"        # outer canvas
CARD = "#101214"      # elevated bento card
BORDER = "#1F2421"    # 1px card border
HOVER = "#2E3A1F"     # hover-glow accent
LIME = "#CCFF00"      # primary acid volt lime
MID = "#A3E635"       # mid-tone lime
MOSS = "#65A30D"      # deep moss
WHITE = "#F8FAFC"     # headings
SLATE = "#94A3B8"     # secondary copy
CYAN = "#22D3EE"      # micro-dots
INK = "#050505"       # jet-black on lime

SANS = "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"
MONO = "'JetBrains Mono', 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"

TYPING_LINES = [
    "AI Creator & Visual Storyteller",
    "Building Sieve Web Scraper & AI Tools",
    "TypeScript & Full-Stack Web Developer",
]

FEATURED = [
    {
        "name": "VisaBits-Consultants",
        "lang": "TypeScript",
        "desc": "Visa consultancy web platform - client-facing services, "
                "enquiry flows and a clean consultant experience built in TypeScript.",
    },
    {
        "name": "AIF-Web-Scrapper",
        "lang": "JavaScript",
        "desc": "Sieve - a browser-based web scraper with a built-in proxy. "
                "Point it at a page, pick your targets, export clean data.",
    },
]

LANG_COLORS = {
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "Python": "#3572A5",
    "HTML": "#E34C26",
    "CSS": "#663399",
    "Kotlin": "#A97BFF",
    "Java": "#B07219",
}

# Y-branch monogram: (path, (start, end)) - the (start, end) pair is the slice of
# the energy-pulse cycle (0..1) during which the lime spark travels that segment.
# Geometry lives in a 100x100 box; x 20..80, y 26..90 -> centred on (50, 58).
EMBLEM_PATHS = [
    ("M50 90 V46", (0.02, 0.40)),                     # central stem
    ("M50 46 C50 32 40 26 20 26", (0.40, 0.80)),      # left horizontal arm
    ("M50 46 C50 32 60 26 80 26", (0.40, 0.80)),      # right horizontal arm
    ("M50 72 C38 72 30 66 28 52", (0.16, 0.56)),      # left upward side branch
    ("M50 72 C62 72 70 66 72 52", (0.16, 0.56)),      # right upward side branch
]
EMBLEM_CX, EMBLEM_CY = 50, 58


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def esc(s):
    return html.escape(str(s), quote=True)


def fmt_num(n):
    try:
        n = int(n)
    except (TypeError, ValueError):
        return "-"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1000:.0f}k"
    if n >= 1_000:
        return f"{n / 1000:.1f}k"
    return str(n)


def gh(path):
    """GET https://api.github.com<path> and return parsed JSON."""
    req = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "ayaan-profile-bento",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def safe(path, default):
    try:
        return gh(path)
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError) as exc:
        print(f"[warn] {path}: {exc}")
        return default


def pretty_date(iso):
    try:
        d = datetime.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ")
        return d.strftime("%b %d, %Y").upper()
    except (TypeError, ValueError):
        return "RECENTLY"


def write(name, content):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    print(f"[ok] wrote assets/{name} ({len(content):,} bytes)")


def fetch_data():
    user = safe(f"/users/{USER}", {})
    repos, page = [], 1
    while page <= 10:
        chunk = safe(f"/users/{USER}/repos?per_page=100&type=owner&page={page}", [])
        if not chunk:
            break
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1

    by_name = {r.get("name"): r for r in repos if isinstance(r, dict)}
    featured = []
    for spec in FEATURED:
        repo = by_name.get(spec["name"]) or safe(f"/repos/{USER}/{spec['name']}", {})
        featured.append({
            **spec,
            "lang": repo.get("language") or spec["lang"],
            "stars": repo.get("stargazers_count", 0),
            "forks": repo.get("forks_count", 0),
            "pushed": repo.get("pushed_at"),
        })

    return {
        "live": bool(user),
        "repos": user.get("public_repos", len(repos)),
        "stars": sum(r.get("stargazers_count", 0) for r in repos if isinstance(r, dict)),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "featured": featured,
    }


# --------------------------------------------------------------------------- #
# Shared SVG fragments
# --------------------------------------------------------------------------- #
def emblem(cx, cy, scale, stroke=INK, width=8.0, spark=True, dur=3.2):
    """Y-branch monogram centred on (cx, cy) with a travelling lime energy spark."""
    tx = cx - EMBLEM_CX * scale
    ty = cy - EMBLEM_CY * scale
    base, sparks = [], []
    for d, (a, b) in EMBLEM_PATHS:
        base.append(
            f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"/>'
        )
        sparks.append(
            f'<path d="{d}" pathLength="100" fill="none" stroke="{LIME}" stroke-width="3.2" '
            f'stroke-linecap="butt" stroke-dasharray="22 200" stroke-dashoffset="26">'
            f'<animate attributeName="stroke-dashoffset" values="26;26;-110;-110" '
            f'keyTimes="0;{a};{b};1" dur="{dur}s" repeatCount="indefinite"/></path>'
        )
    body = "".join(base) + ("".join(sparks) if spark else "")
    return f'<g transform="translate({tx:.2f} {ty:.2f}) scale({scale})">{body}</g>'


STAR_PTS = "12 2.5 14.9 8.8 21.8 9.6 16.7 14.3 18.1 21.1 12 17.7 5.9 21.1 7.3 14.3 2.2 9.6 9.1 8.8"

ICON_REPO = '<path d="M5 20V5a2 2 0 0 1 2-2h12v14H7a2 2 0 0 0-2 2zm0 0a2 2 0 0 0 2 2h12v-3"/>'
ICON_STAR = f'<polygon points="{STAR_PTS}"/>'
ICON_FOLLOWERS = (
    '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20c0-3.6 2.9-6 6.5-6s6.5 2.4 6.5 6"/>'
    '<circle cx="17" cy="9" r="2.5"/><path d="M17.5 14c2.6.2 4.5 2 4.5 5"/>'
)
ICON_FOLLOWING = (
    '<circle cx="10" cy="8" r="4"/><path d="M3 21c0-4 3-7 7-7s7 3 7 7"/>'
    '<path d="M19 5v6M16 8h6"/>'
)
ICON_FOLDER = '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>'
ICON_FORK = (
    '<circle cx="6" cy="5" r="2.5"/><circle cx="18" cy="5" r="2.5"/><circle cx="12" cy="19" r="2.5"/>'
    '<path d="M6 7.5v2a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3v-2M12 12.5v4"/>'
)


# --------------------------------------------------------------------------- #
# 1) Hero banner
# --------------------------------------------------------------------------- #
def hero_svg(stamp):
    tiles = []
    for r in range(3):
        for c in range(4):
            x, y = 790 + c * 44, 96 + r * 44
            seed = (r * 7 + c * 5) % 6
            if seed == 0:
                fill, stroke = LIME, "none"
            elif seed == 3:
                fill, stroke = CYAN, "none"
            else:
                fill, stroke = "#16181D", BORDER
            lo = "0.25" if fill in (LIME, CYAN) else "0.55"
            tiles.append(
                f'<rect x="{x}" y="{y}" width="34" height="34" rx="9" fill="{fill}" stroke="{stroke}">'
                f'<animate attributeName="opacity" values="{lo};1;{lo}" dur="{3 + seed * 0.4:.1f}s" '
                f'begin="{seed * 0.35:.2f}s" repeatCount="indefinite"/></rect>'
            )

    dots = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="2.4" fill="{CYAN}">'
        f'<animate attributeName="cy" values="{cy};{cy - 10};{cy}" dur="{d}s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.3;1;0.3" dur="{d}s" repeatCount="indefinite"/></circle>'
        for cx, cy, d in [(740, 70, 3.1), (980 - 12, 150, 4.2), (760, 236, 3.7), (700, 120, 5.0)]
    )

    css = """
    .fade{animation:fade .9s cubic-bezier(.2,.8,.2,1) both}
    @keyframes fade{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
    .d1{animation-delay:.15s}.d2{animation-delay:.35s}.d3{animation-delay:.55s}.d4{animation-delay:.75s}
    .edge{animation:edge 3.6s ease-in-out infinite}
    @keyframes edge{0%,100%{stroke-opacity:.12}50%{stroke-opacity:.7}}
    """

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="280" viewBox="0 0 1000 280" role="img" aria-label="Ayaan ({esc(HANDLE)}) - AI Creator, Full-Stack Developer and Web Automation Builder">
  <title>Ayaan ({esc(HANDLE)}) - AI Creator, Full-Stack Developer and Web Automation Builder</title>
  <defs>
    <pattern id="grid" width="28" height="28" patternUnits="userSpaceOnUse">
      <path d="M28 0H0V28" fill="none" stroke="{BORDER}" stroke-width="1" opacity=".6"/>
    </pattern>
    <linearGradient id="sweep" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" stop-color="{LIME}" stop-opacity="0"/>
      <stop offset=".5" stop-color="{LIME}" stop-opacity=".12"/>
      <stop offset="1" stop-color="{LIME}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="glow" cx=".5" cy=".5" r=".5">
      <stop offset="0" stop-color="{LIME}" stop-opacity=".32"/>
      <stop offset="1" stop-color="{LIME}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="frame"><rect x="8" y="8" width="984" height="264" rx="14"/></clipPath>
  </defs>
  <style>{css}</style>

  <rect width="1000" height="280" rx="18" fill="{BG}"/>
  <rect x="8" y="8" width="984" height="264" rx="14" fill="{CARD}" stroke="{BORDER}"/>

  <g clip-path="url(#frame)">
    <rect x="8" y="8" width="984" height="264" fill="url(#grid)"/>
    <circle cx="150" cy="140" r="170" fill="url(#glow)">
      <animate attributeName="r" values="150;190;150" dur="3.2s" repeatCount="indefinite"/>
      <animate attributeName="opacity" values=".55;1;.55" dur="3.2s" repeatCount="indefinite"/>
    </circle>
    <rect x="-300" y="8" width="300" height="264" fill="url(#sweep)">
      <animateTransform attributeName="transform" type="translate" from="0 0" to="1300 0" dur="6s" repeatCount="indefinite"/>
    </rect>
  </g>
  <rect class="edge" x="8" y="8" width="984" height="264" rx="14" fill="none" stroke="{LIME}"/>

  <!-- energy rings -->
  <rect x="86" y="76" width="128" height="128" rx="28" fill="none" stroke="{LIME}" stroke-width="2">
    <animate attributeName="x" values="86;60" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="y" values="76;50" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="width" values="128;180" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="height" values="128;180" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="rx" values="28;40" dur="2.6s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values=".7;0" dur="2.6s" repeatCount="indefinite"/>
  </rect>
  <rect x="86" y="76" width="128" height="128" rx="28" fill="none" stroke="{LIME}" stroke-width="1.5">
    <animate attributeName="x" values="86;60" dur="2.6s" begin="1.3s" repeatCount="indefinite"/>
    <animate attributeName="y" values="76;50" dur="2.6s" begin="1.3s" repeatCount="indefinite"/>
    <animate attributeName="width" values="128;180" dur="2.6s" begin="1.3s" repeatCount="indefinite"/>
    <animate attributeName="height" values="128;180" dur="2.6s" begin="1.3s" repeatCount="indefinite"/>
    <animate attributeName="rx" values="28;40" dur="2.6s" begin="1.3s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values=".5;0" dur="2.6s" begin="1.3s" repeatCount="indefinite"/>
  </rect>

  <!-- badge + monogram -->
  <rect x="86" y="76" width="128" height="128" rx="28" fill="{LIME}"/>
  {emblem(150, 140, 1.15, width=8.2)}

  <!-- copy -->
  <g class="fade d1"><circle cx="276" cy="92" r="4" fill="{CYAN}"><animate attributeName="opacity" values="1;.2;1" dur="1.6s" repeatCount="indefinite"/></circle>
    <text x="292" y="97" font-family="{MONO}" font-size="13" font-weight="700" letter-spacing="3" fill="{LIME}">AI CREATOR  ·  FULL-STACK  ·  AUTOMATION</text></g>
  <g class="fade d2"><text x="268" y="168" font-family="{SANS}" font-size="72" font-weight="800" letter-spacing="-2" fill="{WHITE}">Ayaan</text></g>
  <g class="fade d3"><text x="270" y="206" font-family="{MONO}" font-size="28" font-weight="700" fill="{LIME}">{esc(HANDLE)}</text></g>
  <g class="fade d4"><text x="270" y="242" font-family="{SANS}" font-size="16" fill="{SLATE}">Full-Stack Dev  ·  Web Automation  ·  Prompt Engineering</text></g>

  <!-- decorative bento tiles -->
  {"".join(tiles)}
  {dots}
  <text x="972" y="258" text-anchor="end" font-family="{MONO}" font-size="10" letter-spacing="1" fill="{SLATE}" opacity=".6">SYNCED {esc(stamp)} UTC</text>
</svg>
'''


# --------------------------------------------------------------------------- #
# 2) Typing banner (self-hosted, blinking cursor)
# --------------------------------------------------------------------------- #
def typing_svg(lines):
    W, H, FS, CW, BASE = 760, 60, 22, 13.2, 38
    T_TYPE, T_ERASE, HOLD, GAP = 0.06, 0.03, 1.8, 0.3

    slots, total = [], 0.0
    for s in lines:
        n = len(s)
        dur = n * T_TYPE + HOLD + n * T_ERASE + GAP
        slots.append((total, dur))
        total += dur

    def kt(t):
        return f"{min(max(t / total, 0.0), 1.0):.5f}"

    defs, body = [], []
    for i, (s, (st, dur)) in enumerate(zip(lines, slots)):
        n = len(s)
        x0 = (W - n * CW) / 2
        pts = []
        if st > 0:
            pts.append((0.0, 0))
        for k in range(n + 1):
            pts.append((st + k * T_TYPE, k))
        hold_end = st + n * T_TYPE + HOLD
        for j in range(1, n + 1):
            pts.append((hold_end + j * T_ERASE, n - j))
        pts.append((total, 0))

        keytimes = ";".join(kt(t) for t, _ in pts)
        widths = ";".join(f"{k * CW:.1f}" for _, k in pts)
        xs = ";".join(f"{x0 + k * CW:.1f}" for _, k in pts)
        vis_kt = f"0;{kt(st)};{kt(st + dur - GAP)};1"

        defs.append(
            f'<clipPath id="c{i}"><rect x="{x0:.1f}" y="0" width="0" height="{H}">'
            f'<animate attributeName="width" calcMode="discrete" values="{widths}" keyTimes="{keytimes}" '
            f'dur="{total:.2f}s" repeatCount="indefinite"/></rect></clipPath>'
        )
        body.append(
            f'<text x="{x0:.1f}" y="{BASE}" font-family="{MONO}" font-size="{FS}" font-weight="700" '
            f'fill="{LIME}" textLength="{n * CW:.1f}" lengthAdjust="spacingAndGlyphs" '
            f'clip-path="url(#c{i})">{esc(s)}</text>'
            f'<g opacity="0"><animate attributeName="opacity" calcMode="discrete" values="0;1;0;0" '
            f'keyTimes="{vis_kt}" dur="{total:.2f}s" repeatCount="indefinite"/>'
            f'<rect x="{x0:.1f}" y="16" width="10" height="27" fill="{LIME}">'
            f'<animate attributeName="x" calcMode="discrete" values="{xs}" keyTimes="{keytimes}" '
            f'dur="{total:.2f}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" calcMode="discrete" values="1;0" dur=".9s" repeatCount="indefinite"/>'
            f'</rect></g>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(' | '.join(lines))}">
  <title>{esc(' | '.join(lines))}</title>
  <defs>{"".join(defs)}</defs>
  <rect x="40" y="4" width="{W - 80}" height="52" rx="26" fill="{CARD}" stroke="{BORDER}"/>
  <circle cx="72" cy="30" r="4" fill="{CYAN}"><animate attributeName="opacity" values="1;.25;1" dur="1.6s" repeatCount="indefinite"/></circle>
  <circle cx="{W - 72}" cy="30" r="4" fill="{LIME}"><animate attributeName="opacity" values=".25;1;.25" dur="1.6s" repeatCount="indefinite"/></circle>
  {"".join(body)}
</svg>
'''


# --------------------------------------------------------------------------- #
# 3) CTA pill
# --------------------------------------------------------------------------- #
def cta_svg():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="320" height="72" viewBox="0 0 320 72" role="img" aria-label="Follow {esc(HANDLE)} on Instagram">
  <title>Follow {esc(HANDLE)} on Instagram</title>
  <defs>
    <clipPath id="pill"><rect x="10" y="8" width="300" height="56" rx="28"/></clipPath>
    <linearGradient id="shine" x1="0" x2="1" y1="0" y2="0">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/>
      <stop offset=".5" stop-color="#fff" stop-opacity=".55"/>
      <stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect x="10" y="8" width="300" height="56" rx="28" fill="none" stroke="{LIME}" stroke-width="2">
    <animate attributeName="x" values="10;3" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="y" values="8;1" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="width" values="300;314" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="height" values="56;70" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="rx" values="28;35" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="opacity" values=".7;0" dur="2.4s" repeatCount="indefinite"/>
  </rect>
  <rect x="10" y="8" width="300" height="56" rx="28" fill="{LIME}"/>
  <g clip-path="url(#pill)">
    <rect x="-80" y="8" width="70" height="56" fill="url(#shine)" transform="skewX(-20)">
      <animate attributeName="x" values="-80;380" dur="3.4s" repeatCount="indefinite"/>
    </rect>
  </g>
  <g transform="translate(34 24)" fill="none" stroke="{INK}" stroke-width="2.2" stroke-linecap="round">
    <rect x="1" y="1" width="22" height="22" rx="6.5"/><circle cx="12" cy="12" r="5"/>
    <circle cx="18.2" cy="5.8" r="1" fill="{INK}" stroke="none"/>
  </g>
  <text x="70" y="42" font-family="{MONO}" font-size="14" font-weight="800" letter-spacing=".3" fill="{INK}">FOLLOW {esc(HANDLE.upper())}</text>
  <g fill="none" stroke="{INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
    <path d="M276 36h14M284 29l7 7-7 7">
      <animateTransform attributeName="transform" type="translate" values="0 0;4 0;0 0" dur="1.4s" repeatCount="indefinite"/>
    </path>
  </g>
</svg>
'''


# --------------------------------------------------------------------------- #
# 4) Bento stats
# --------------------------------------------------------------------------- #
def stats_svg(d):
    items = [
        ("REPOSITORIES", d["repos"], LIME, ICON_REPO),
        ("TOTAL STARS", d["stars"], CYAN, ICON_STAR),
        ("FOLLOWERS", d["followers"], LIME, ICON_FOLLOWERS),
        ("FOLLOWING", d["following"], CYAN, ICON_FOLLOWING),
    ]
    css = """
    .card{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}
    @keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
    .glow{animation:glow 3.6s ease-in-out infinite}
    @keyframes glow{0%,100%{stroke-opacity:.06}50%{stroke-opacity:.55}}
    """
    cards = []
    for i, (label, value, color, icon) in enumerate(items):
        x = i * 255
        delay = i * 0.18
        cards.append(f'''
  <g transform="translate({x} 5)">
    <g class="card" style="animation-delay:{delay:.2f}s">
      <rect x=".5" y=".5" width="234" height="139" rx="14" fill="{CARD}" stroke="{BORDER}"/>
      <rect class="glow" x=".5" y=".5" width="234" height="139" rx="14" fill="none" stroke="{LIME}" style="animation-delay:{delay:.2f}s"/>
      <rect x="22" y="22" width="44" height="44" rx="12" fill="{color}"/>
      <g transform="translate(32 32)" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{icon}</g>
      <circle cx="210" cy="30" r="3" fill="{CYAN if color == LIME else LIME}"><animate attributeName="opacity" values="1;.2;1" dur="{2 + i * 0.4:.1f}s" repeatCount="indefinite"/></circle>
      <text x="22" y="108" font-family="{SANS}" font-size="38" font-weight="800" fill="{WHITE}">{esc(fmt_num(value))}</text>
      <text x="22" y="128" font-family="{MONO}" font-size="11" font-weight="700" letter-spacing="2" fill="{SLATE}">{label}</text>
    </g>
  </g>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="150" viewBox="0 0 1000 150" role="img" aria-label="GitHub stats for {USER}">
  <title>GitHub stats for {USER}</title>
  <style>{css}</style>{"".join(cards)}
</svg>
'''


# --------------------------------------------------------------------------- #
# 5) Featured projects
# --------------------------------------------------------------------------- #
def featured_svg(d):
    css = """
    .card{animation:rise .9s cubic-bezier(.2,.8,.2,1) both}
    @keyframes rise{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
    .glow{animation:glow 3.6s ease-in-out infinite}
    @keyframes glow{0%,100%{stroke-opacity:.08}50%{stroke-opacity:.6}}
    """
    cards = []
    for i, repo in enumerate(d["featured"][:2]):
        x = i * 510
        delay = i * 0.25
        lang = repo["lang"]
        lang_color = LANG_COLORS.get(lang, LIME)
        lines = textwrap.wrap(repo["desc"], width=58)[:3]
        desc = "".join(
            f'<text x="24" y="{108 + n * 20}" font-family="{SANS}" font-size="13.5" fill="{SLATE}">{esc(line)}</text>'
            for n, line in enumerate(lines)
        )
        cards.append(f'''
  <g transform="translate({x} 5)">
    <g class="card" style="animation-delay:{delay:.2f}s">
      <rect x=".5" y=".5" width="489" height="209" rx="14" fill="{CARD}" stroke="{BORDER}"/>
      <rect class="glow" x=".5" y=".5" width="489" height="209" rx="14" fill="none" stroke="{LIME}" style="animation-delay:{delay:.2f}s"/>
      <rect x="24" y="24" width="44" height="44" rx="12" fill="{LIME}"/>
      <g transform="translate(34 34)" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICON_FOLDER}</g>
      <text x="82" y="43" font-family="{SANS}" font-size="20" font-weight="800" fill="{WHITE}">{esc(repo["name"])}</text>
      <text x="82" y="61" font-family="{MONO}" font-size="11" letter-spacing="1" fill="{SLATE}">{USER} / PUBLIC</text>
      <circle cx="462" cy="34" r="3.2" fill="{CYAN}"><animate attributeName="opacity" values="1;.2;1" dur="{2.2 + i * 0.6:.1f}s" repeatCount="indefinite"/></circle>
      {desc}
      <rect x="24" y="162" width="442" height="1" fill="{BORDER}"/>
      <rect x="24" y="161" width="60" height="3" rx="1.5" fill="{LIME}">
        <animate attributeName="x" values="24;406;24" dur="{5 + i}s" repeatCount="indefinite"/>
      </rect>
      <circle cx="30" cy="187" r="5" fill="{lang_color}"/>
      <text x="42" y="192" font-family="{SANS}" font-size="13" font-weight="600" fill="{WHITE}">{esc(lang)}</text>
      <g transform="translate(150 175) scale(.95)" fill="none" stroke="{LIME}" stroke-width="2" stroke-linejoin="round">{ICON_STAR}</g>
      <text x="177" y="192" font-family="{MONO}" font-size="13" font-weight="700" fill="{WHITE}">{esc(fmt_num(repo["stars"]))}</text>
      <g transform="translate(222 175) scale(.95)" fill="none" stroke="{CYAN}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICON_FORK}</g>
      <text x="249" y="192" font-family="{MONO}" font-size="13" font-weight="700" fill="{WHITE}">{esc(fmt_num(repo["forks"]))}</text>
      <text x="466" y="192" text-anchor="end" font-family="{MONO}" font-size="10.5" letter-spacing="1" fill="{SLATE}">PUSHED {esc(pretty_date(repo["pushed"]))}</text>
    </g>
  </g>''')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="220" viewBox="0 0 1000 220" role="img" aria-label="Featured projects: VisaBits-Consultants and AIF-Web-Scrapper">
  <title>Featured projects: VisaBits-Consultants and AIF-Web-Scrapper</title>
  <style>{css}</style>{"".join(cards)}
</svg>
'''


# --------------------------------------------------------------------------- #
# Main
# --------------------------------------------------------------------------- #
def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M")
    data = fetch_data()

    # Static-ish assets always regenerate (hero timestamp changes daily).
    write("hero-banner.svg", hero_svg(stamp))
    write("typing.svg", typing_svg(TYPING_LINES))
    write("cta-instagram.svg", cta_svg())

    # Live-data assets: if the API is unreachable, keep the previous committed files.
    stats_path = os.path.join(ASSETS, "bento-stats.svg")
    feat_path = os.path.join(ASSETS, "featured-projects.svg")
    if data["live"] or not (os.path.exists(stats_path) and os.path.exists(feat_path)):
        write("bento-stats.svg", stats_svg(data))
        write("featured-projects.svg", featured_svg(data))
    else:
        print("[warn] GitHub API unreachable - keeping existing live-data SVGs.")


if __name__ == "__main__":
    main()
