#!/usr/bin/env python3
"""
today.py
Generates dark_mode.svg / light_mode.svg for the profile README —

Static fields (education, languages, tools, etc.) are hardcoded below.
Dynamic fields (uptime/age, GitHub stats) are computed each run.

Run locally:            python3 today.py
Run in GitHub Actions:  ACCESS_TOKEN env var supplies a PAT with 'repo' + 'read:user' scope
"""

import os
import datetime
import requests

# ---------------------------------------------------------------------------
# STATIC CONFIG — contains my info
# ---------------------------------------------------------------------------

USERNAME = "Madhav-Kochhar7"
PROMPT = "madhav@kochhar"

BIRTH_DATE = datetime.date(2006, 12, 7)

FIELDS = [
    ("OS", "Linux, Windows 11"),
    ("Uptime", None),  # filled in dynamically
    ("Host", "Chitkara University"),               # metaphor: where I'm "hosted"
    ("Kernel", "BE CSE 3.0 (3rd Semester)"),        # metaphor: core version
    ("Benchmark", "9.27 / 10.0 "),                  # metaphor : CGPA / GRADES
    ("IDE", "VS Code, nvim, vim, nano"),              
    None,  # blank line
    ("Languages.Programming", "Python, Java, C, JavaScript"),
    ("Languages.Computer", "HTML, CSS, JSON"),
    ("Frameworks.Web", "React.js, Express.js, Node.js, FastAPI"),
    ("Frameworks.Web3", "Wagmi, Viem, ConnectKit"),
    ("DevOps & Tools", "Git, Docker, Docker Compose, Redis, Bash, Linux, SQL(PostgreSQL), MongoDB"),
    None,
    ("Currently.Learning", "LLM Internals, Full-Stack Development"),
    None,
    ("Achievements", [
        "Best First Year Hack Winner - Eclipse 6.0",
        "Top 5 - Google Cloud x GfG HackSprint 2026",
    ]),
]

CONTACT = [
    ("Email", "kochhar.madhavv@gmail.com"),
    ("LinkedIn", "madhav--kochhar"),
]

# ---------------------------------------------------------------------------
# DYNAMIC: uptime / age
# ---------------------------------------------------------------------------

def calculate_uptime(birth_date: datetime.date) -> str:
    today = datetime.date.today()
    years = today.year - birth_date.year
    months = today.month - birth_date.month
    days = today.day - birth_date.day

    if days < 0:
        months -= 1
        prev_month = today.month - 1 or 12
        prev_year = today.year if today.month != 1 else today.year - 1
        days_in_prev_month = (datetime.date(prev_year, prev_month % 12 + 1, 1) - datetime.timedelta(days=1)).day
        days += days_in_prev_month
    if months < 0:
        years -= 1
        months += 12

    return f"{years} years, {months} months, {days} days"


# ---------------------------------------------------------------------------
# DYNAMIC: GitHub stats (repos, stars, followers, commits)
# ---------------------------------------------------------------------------

API = "https://api.github.com"


def gh_headers():
    token = os.environ.get("ACCESS_TOKEN") or os.environ.get("GITHUB_TOKEN")
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def safe_get(url, params=None):
    try:
        r = requests.get(url, headers=gh_headers(), params=params, timeout=15)
        if r.status_code == 200:
            return r.json()
    except requests.RequestException:
        pass
    return None


def fetch_basic_stats(username: str) -> dict:
    """Repos, followers, stars — cheap REST calls, no cloning required."""
    stats = {"repos": 0, "followers": 0, "stars": 0}

    user = safe_get(f"{API}/users/{username}")
    if user:
        stats["repos"] = user.get("public_repos", 0)
        stats["followers"] = user.get("followers", 0)

    page = 1
    stars = 0
    while True:
        repos = safe_get(f"{API}/users/{username}/repos", params={"per_page": 100, "page": page})
        if not repos:
            break
        stars += sum(r.get("stargazers_count", 0) for r in repos)
        if len(repos) < 100:
            break
        page += 1
    stats["stars"] = stars
    return stats


def fetch_commit_total(username: str) -> int:
    """
    Approximate total commit count via the Search API (author:USERNAME).
    Requires an authenticated token for reasonable rate limits.
    """
    result = safe_get(f"{API}/search/commits", params={"q": f"author:{username}"})
    if result and "total_count" in result:
        return result["total_count"]
    return 0




# ---------------------------------------------------------------------------
# SVG RENDERING — CLI / terminal style, CSS-classed colors, no art
# ---------------------------------------------------------------------------

FONT_SIZE = 16
LINE_HEIGHT = 20
PAD_X = 24
PAD_TOP = 34
PAD_BOTTOM = 24
CHAR_W = FONT_SIZE * 0.6   # monospace advance-width estimate at this font size


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def build_rows(uptime: str, stats: dict, commits: int):
    """Returns a list of row descriptors."""
    rows = [("prompt", PROMPT)]
    for item in FIELDS:
        if item is None:
            rows.append(("blank",))
            continue
        label, value = item
        if label == "Uptime":
            value = uptime
        if isinstance(value, (list, tuple)):
            if not value:
                continue
            rows.append(("field", label, value[0]))
            for extra in value[1:]:
                rows.append(("continuation", label, extra))
        else:
            rows.append(("field", label, value))

    rows.append(("blank",))
    rows.append(("section", "Contact"))
    for label, value in CONTACT:
        rows.append(("field", label, value))

    rows.append(("blank",))
    rows.append(("section", "GitHub Stats"))
    rows.append(("statline", [("Repos", f"{stats['repos']:,}"), ("Stars", f"{stats['stars']:,}")]))
    rows.append(("statline", [("Commits", f"{commits:,}"), ("Followers", f"{stats['followers']:,}")]))
    return rows


def field_parts(label: str, value, target_chars: int = None) -> tuple:
    """Returns (label_txt, dots, value_str).
    If target_chars is given, dots are stretched so the rendered line
    (". " + label + " " + dots + " " + value) exactly reaches target_chars —
    i.e. the label sits flush left and the value lands flush right.
    Falls back to a minimum of 3 dots when no target is given yet (sizing pass).
    """
    label_txt = f"{label}:"
    value_str = str(value)
    if target_chars is None:
        dots_len = 3
    else:
        fixed_len = 2 + len(label_txt) + 1 + 1 + len(value_str)  # ". " + label + " " + " " + value
        dots_len = max(target_chars - fixed_len, 3)
    dots = "." * dots_len
    return label_txt, dots, value_str


def continuation_parts(label: str, value, target_chars: int = None) -> tuple:
    """Returns (pad, value_str) for subsequent lines of a multi-line field."""
    value_str = str(value)
    min_indent = 2 + len(f"{label}:") + 1 + 3 + 1  # ". " + label: + " ... "
    indent_len = min_indent if target_chars is None else max(target_chars - len(value_str), min_indent)
    return " " * indent_len, value_str


def row_char_len(row) -> int:
    if row[0] == "field":
        _, label, value = row
        label_txt, dots, value_str = field_parts(label, value)  # minimum-dots pass
        return 2 + len(label_txt) + 1 + len(dots) + 1 + len(value_str)
    if row[0] == "continuation":
        _, label, value = row
        pad, value_str = continuation_parts(label, value)
        return len(pad) + len(value_str)
    if row[0] == "prompt":
        return len(row[1]) + 3
    if row[0] == "section":
        return len(row[1]) + 3
    if row[0] == "statline":
        text = "   |   ".join(f"{k}: {v}" for k, v in row[1])
        return len(text)
    return 0


def render_svg(mode: str, uptime: str, stats: dict, commits: int) -> str:
    if mode == "dark":
        bg = "#161b22"
        base_text = "#c9d1d9"
        key_color = "#ffa657"
        cc_color = "#616e7f"
        value_color = "#a5d6ff"
        add_color = "#3fb950"
        del_color = "#f85149"
    else:
        bg = "#ffffff"
        base_text = "#1f2328"
        key_color = "#b1740f"
        cc_color = "#6e7781"
        value_color = "#0969da"
        add_color = "#1a7f37"
        del_color = "#cf222e"

    rows = build_rows(uptime, stats, commits)
    max_chars = max(row_char_len(r) for r in rows)
    text_x = PAD_X
    width = int(text_x + max_chars * CHAR_W + PAD_X)
    target_chars = int((width - PAD_X - text_x) / CHAR_W)  # right edge, in characters

    dash_count_prompt = max(target_chars - len(PROMPT) - 1, 10)
    dash_count_section = max(target_chars - 20, 10)

    body = []
    y = PAD_TOP
    for row in rows:
        kind = row[0]
        if kind == "blank":
            y += LINE_HEIGHT
            continue
        if kind == "prompt":
            divider = "-" * dash_count_prompt
            body.append(
                f"<tspan x='{text_x}' y='{y}'>{esc(row[1])}</tspan>"
                f"<tspan class='cc'> {divider}</tspan>"
            )
        elif kind == "section":
            divider = "-" * dash_count_section
            body.append(
                f"<tspan x='{text_x}' y='{y}'>- {esc(row[1])} </tspan>"
                f"<tspan class='cc'>{divider}</tspan>"
            )
        elif kind == "field":
            _, label, value = row
            label_txt, dots, value_str = field_parts(label, value, target_chars)
            body.append(
                f"<tspan x='{text_x}' y='{y}' class='cc'>. </tspan>"
                f"<tspan class='key'>{esc(label_txt)}</tspan>"
                f"<tspan class='cc'> {esc(dots)} </tspan>"
                f"<tspan class='value'>{esc(value_str)}</tspan>"
            )
        elif kind == "continuation":
            _, label, value = row
            pad, value_str = continuation_parts(label, value, target_chars)
            body.append(
                f"<tspan x='{text_x}' y='{y}' class='cc'>{pad}</tspan>"
                f"<tspan class='value'>{esc(value_str)}</tspan>"
            )
        elif kind == "statline":
            pairs = row[1]
            segs = [f"<tspan x='{text_x}' y='{y}' class='cc'>. </tspan>"]
            for i, (k, v) in enumerate(pairs):
                if i > 0:
                    segs.append("<tspan> | </tspan>")
                segs.append(f"<tspan class='key'>{esc(k)}</tspan><tspan class='cc'>: </tspan><tspan class='value'>{esc(v)}</tspan>")
            body.append("".join(segs))
        y += LINE_HEIGHT

    height = y + PAD_BOTTOM

    svg = f"""<?xml version='1.0' encoding='UTF-8'?>
<svg xmlns='http://www.w3.org/2000/svg' font-family='Consolas, Menlo, "Courier New", monospace' width='{width}px' height='{height}px' font-size='{FONT_SIZE}px'>
<style>
.key {{ fill: {key_color}; }}
.value {{ fill: {value_color}; }}
.cc {{ fill: {cc_color}; }}
.addColor {{ fill: {add_color}; }}
.delColor {{ fill: {del_color}; }}
text, tspan {{ white-space: pre; }}
</style>
<rect width='{width}px' height='{height}px' fill='{bg}' rx='12'/>
<text fill='{base_text}' xml:space='preserve'>
{''.join(body)}
</text>
</svg>"""
    return svg


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    uptime = calculate_uptime(BIRTH_DATE)
    stats = fetch_basic_stats(USERNAME)
    commits = fetch_commit_total(USERNAME)

    dark_svg = render_svg("dark", uptime, stats, commits)
    light_svg = render_svg("light", uptime, stats, commits)

    with open("dark_mode.svg", "w") as f:
        f.write(dark_svg)
    with open("light_mode.svg", "w") as f:
        f.write(light_svg)

    print("Generated dark_mode.svg and light_mode.svg")
    print(f"Uptime: {uptime}")
    print(f"Stats: {stats}, commits={commits}")


if __name__ == "__main__":
    main()
