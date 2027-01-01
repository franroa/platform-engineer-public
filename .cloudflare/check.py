#!/usr/bin/env python3
"""Checks dist/: broken internal links, basic accessibility and words that must not be published.

LEAK_WORDS (optional, comma-separated) comes from a secret. The logs are public: the word is never printed.
"""
import html.parser
import os
import pathlib
import sys
import urllib.parse

HOSTS = {"franciscoroa.com", "www.franciscoroa.com"}


class Page(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.problems, self.html, self.lang, self.title = [], [], False, False, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.html |= tag == "html"
        self.lang |= tag == "html" and bool(a.get("lang"))
        self.title |= tag == "title"
        if tag == "img" and "alt" not in a:
            self.problems.append(f"image without alt: {a.get('src')}")
        # With "onerror" the image is optional on purpose (the CV photo).
        self.links += [a[k] for k in ("href", "src") if a.get(k) and not (k == "src" and "onerror" in a)]


def exists(site, page, link):
    url = urllib.parse.urlsplit(link)
    if url.scheme not in ("", "http", "https") or (url.netloc and url.netloc not in HOSTS) or not (url.path or url.netloc):
        return True
    path = urllib.parse.unquote(url.path) or "/"
    target = site / path.lstrip("/") if path.startswith("/") else page.parent / path
    return any(p.is_file() for p in (target, target / "index.html", target.with_name(target.name + ".html")))


def check(site, words=()):
    problems = []
    for path in sorted(site.rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(site).as_posix()
        text = path.read_bytes().decode("utf-8", "ignore").lower()
        if name in ("index.html", "cv.html"):   # the company in the CV work history is meant to be published
            for w in words:
                text = text.replace(f"{w} ·", "").replace(f"in {w}", "")
        if any(w in text or w in name.lower() for w in words):
            problems.append(f"{name}: contains a forbidden word")
        if path.suffix == ".html":
            page = Page()
            page.feed(path.read_text(encoding="utf-8"))
            problems += [f"{name}: {p}" for p in page.problems]
            problems += [f"{name}: missing lang attribute"] * (page.html and not page.lang) + [f"{name}: missing title"] * (not page.title)
            problems += [f"{name}: broken link: {link}" for link in page.links if not exists(site, path, link)]
    return problems


if __name__ == "__main__":
    words = [w.strip().lower() for w in os.environ.get("LEAK_WORDS", "").split(",") if w.strip()]
    found = check(pathlib.Path(__file__).resolve().parents[1] / "dist", words)
    print("\n".join(found) or "CHECK-OK")
    sys.exit(bool(found))
