"""Rebuild the "Open textbooks" table in README.md from the live https://yuvijen.com/books/ page.

The page lists only published books, so an unpublished one never reaches the profile.
Books are grouped by the page's own section headings.
"""
import html
import json
import re
import urllib.request

SRC = "https://yuvijen.com/books/"
COLUMNS = {
    "Analytics and data": ["Analytics", "Business Intelligence", "AI"],
    "HR and management": ["HR & Management"],
    "Exam preparation": ["UGC NET", "IPMAT / JIPMAT"],
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-sync"})
    return urllib.request.urlopen(req, timeout=30).read().decode()


def books_by_section(page):
    ld = re.search(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S)
    items = json.loads(ld.group(1))["mainEntity"]["itemListElement"]
    names = {i["item"]["url"].rstrip("/"): i["item"]["name"] for i in items}
    sections, current = {}, None
    for m in re.finditer(r'<h2[^>]*>(.*?)</h2>|<a href="(https://[a-z0-9-]+\.yuvijen\.com/?)"', page, re.S):
        if m.group(1) is not None:
            current = html.unescape(re.sub("<[^>]+>", "", m.group(1))).strip()
        elif current:
            url = m.group(2).rstrip("/")
            if url in names and url not in sections.setdefault(current, {}):
                sections[current][url] = names[url]
    return sections


def table(sections):
    cols = {c: [f"[{n.replace('&', 'and')}]({u}/)" for s in secs for u, n in sections.get(s, {}).items()]
            for c, secs in COLUMNS.items()}
    rows = max(map(len, cols.values()))
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for i in range(rows):
        out.append("| " + " | ".join(c[i] if i < len(c) else "" for c in cols.values()) + " |")
    return "\n".join(out), sum(map(len, cols.values()))


if __name__ == "__main__":
    md, n = table(books_by_section(fetch(SRC)))
    assert n >= 25, f"found only {n} books; has the page layout changed?"
    text = open("README.md", encoding="utf-8").read()
    new, k = re.subn(r"(<!-- books:start -->\n).*?(\n<!-- books:end -->)",
                     lambda m: m.group(1) + md + m.group(2), text, flags=re.S)
    assert k == 1, "books:start / books:end markers not found in README.md"
    open("README.md", "w", encoding="utf-8").write(new)
    print(n, "books")
