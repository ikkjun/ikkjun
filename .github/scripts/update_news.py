"""Replace the news table in the profile README with the latest security-news entries.

Reads {year}/README.md from ikkjun/security-news, newest year first, and writes the
newest entries between the NEWS:START and NEWS:END markers in README.md.
"""

import json
import os
import re
import sys
import urllib.request

REPO = "ikkjun/security-news"
BRANCH = "main"
COUNT = 5
README = "README.md"
START = "<!-- NEWS:START -->"
END = "<!-- NEWS:END -->"

ROW = re.compile(
    r"^\| (\d{4}\.\d{2}\.\d{2}) \| (`[^`]*`) \| (\[.*\]\(\./[^)]+\)) \|"
)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-news-updater"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as res:
        return res.read().decode("utf-8")


def year_dirs():
    items = json.loads(fetch(f"https://api.github.com/repos/{REPO}/contents?ref={BRANCH}"))
    years = [i["name"] for i in items if i["type"] == "dir" and re.fullmatch(r"\d{4}", i["name"])]
    return sorted(years, reverse=True)


def entries(year):
    text = fetch(f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{year}/README.md")
    base = f"https://github.com/{REPO}/blob/{BRANCH}/{year}/"
    found = []
    for line in text.splitlines():
        m = ROW.match(line.strip())
        if m:
            date, category, headline = m.groups()
            found.append((date, category, headline.replace("](./", f"]({base}")))
    return found


def main():
    rows = []
    for year in year_dirs():
        rows.extend(entries(year))
        if len(rows) >= COUNT:
            break
    if not rows:
        sys.exit("No news entries found; README left unchanged.")

    rows.sort(key=lambda r: r[0], reverse=True)  # stable: same-day order is kept
    table = ["| 날짜 | 분류 | 헤드라인 |", "|:---:|:---:|:---|"]
    table += [f"| {d} | {c} | {h} |" for d, c, h in rows[:COUNT]]

    with open(README, encoding="utf-8", newline="") as f:
        readme = f.read()
    nl = "\r\n" if "\r\n" in readme else "\n"
    if readme.count(START) != 1 or readme.count(END) != 1:
        sys.exit("NEWS markers missing or duplicated in README.md")

    head, rest = readme.split(START)
    _, tail = rest.split(END)
    updated = head + START + nl + nl.join(table) + nl + END + tail

    if updated == readme:
        print("News table already up to date.")
        return
    with open(README, "w", encoding="utf-8", newline="") as f:
        f.write(updated)
    print(f"Updated news table with {min(len(rows), COUNT)} entries.")


if __name__ == "__main__":
    main()
