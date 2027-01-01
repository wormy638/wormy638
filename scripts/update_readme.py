import html
import json
import os
import re
import urllib.parse
import urllib.request

USERNAME = os.environ.get("GITHUB_REPOSITORY_OWNER", "wormy638")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
README_PATH = "README.md"

LANG_COLORS = {
    "Python": ("3776AB", "python"),
    "HTML": ("E34F26", "html5"),
    "JavaScript": ("F7DF1E", "javascript"),
    "TypeScript": ("3178C6", "typescript"),
    "PowerShell": ("5391FE", "powershell"),
    "Shell": ("4EAA25", "gnubash"),
    "Go": ("00ADD8", "go"),
    "Rust": ("000000", "rust"),
    "C#": ("239120", "csharp"),
}


def fetch_repos():
    url = f"https://api.github.com/users/{USERNAME}/repos?type=owner&per_page=100&sort=pushed"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-readme-updater",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as resp:
        repos = json.loads(resp.read().decode("utf-8"))

    # Exclude the profile repo itself, forks, and archived repos
    filtered = [
        r for r in repos
        if r["name"].lower() != USERNAME.lower()
        and not r.get("fork")
        and not r.get("archived")
    ]
    # Sort by stars descending, then most recently pushed
    filtered.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")), reverse=True)
    return filtered


def shield_escape(text):
    return urllib.parse.quote(text.replace("-", "--").replace("_", "__").replace(" ", "_"))


def render_card(repo, colspan=False):
    name = html.escape(repo["name"])
    url = repo["html_url"]
    desc = html.escape(repo.get("description") or "No description provided.")
    stars = repo.get("stargazers_count", 0)
    lang = repo.get("language")
    topics = repo.get("topics") or []

    badges = []
    if topics:
        tag = shield_escape(topics[0].upper())
        badges.append(f'<img src="https://img.shields.io/badge/{tag}-00897B?style=flat-square" alt="{html.escape(topics[0])}" />')

    if lang:
        color, logo = LANG_COLORS.get(lang, ("161B22", ""))
        logo_param = f"&logo={logo}&logoColor=white" if logo else ""
        badges.append(f'<img src="https://img.shields.io/badge/{shield_escape(lang)}-{color}?style=flat-square{logo_param}" alt="{html.escape(lang)}" />')

    if stars > 0:
        badges.append(f'<img src="https://img.shields.io/badge/%E2%98%85-{stars}-00F5D4?style=flat-square" alt="{stars} Stars" />')

    badge_html = "\n      ".join(badges)
    td_attr = 'colspan="2" valign="top"' if colspan else 'width="50%" valign="top"'

    return (
        f'    <td {td_attr}>\n'
        f'      <b><a href="{url}">{name}</a></b><br/><br/>\n'
        f'      {badge_html}<br/><br/>\n'
        f'      <sub>{desc}</sub>\n'
        f'    </td>'
    )


def build_table(repos):
    rows = []
    for i in range(0, len(repos), 2):
        pair = repos[i : i + 2]
        if len(pair) == 2:
            rows.append("  <tr>\n" + render_card(pair[0]) + "\n" + render_card(pair[1]) + "\n  </tr>")
        else:
            rows.append("  <tr>\n" + render_card(pair[0], colspan=True) + "\n  </tr>")
    return "<table>\n" + "\n".join(rows) + "\n</table>"


def build_stats(repos):
    total_repos = len(repos)
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    return (
        f'<img src="https://img.shields.io/badge/Public_Repos-{total_repos}-00897B?style=for-the-badge" alt="{total_repos} Public Repos" />'
        f'&nbsp;&nbsp;'
        f'<img src="https://img.shields.io/badge/Total_Stars-{total_stars}-00F5D4?style=for-the-badge&labelColor=161b22" alt="{total_stars} Total Stars" />'
    )


def replace_section(content, marker, replacement):
    pattern = rf"(<!-- {marker}:START -->)(.*?)(<!-- {marker}:END -->)"
    return re.sub(pattern, rf"\1\n{replacement}\n\3", content, flags=re.DOTALL)


def main():
    repos = fetch_repos()
    with open(README_PATH, "r", encoding="utf-8") as f:
        readme = f.read()

    readme = replace_section(readme, "REPOS", build_table(repos))
    readme = replace_section(readme, "STATS", build_stats(repos))

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(readme)


if __name__ == "__main__":
    main()
