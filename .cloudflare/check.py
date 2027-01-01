#!/usr/bin/env python3
"""Comprueba dist/: enlaces internos rotos, accesibilidad básica y palabras que no deben publicarse.

LEAK_WORDS (opcional, separadas por comas) viene de un secreto. Los registros son públicos: nunca se imprime la palabra.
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
            self.problems.append(f"imagen sin alt: {a.get('src')}")
        # Con "onerror" la imagen es opcional a propósito (la foto del CV).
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
        if name in ("index.html", "cv.html"):   # la empresa en la trayectoria del CV sí se publica
            for w in words:
                text = text.replace(f"{w} ·", "").replace(f"in {w}", "")
        if any(w in text or w in name.lower() for w in words):
            problems.append(f"{name}: contiene una palabra prohibida")
        if path.suffix == ".html":
            page = Page()
            page.feed(path.read_text(encoding="utf-8"))
            problems += [f"{name}: {p}" for p in page.problems]
            problems += [f"{name}: sin atributo lang"] * (page.html and not page.lang) + [f"{name}: sin título"] * (not page.title)
            problems += [f"{name}: enlace roto: {link}" for link in page.links if not exists(site, path, link)]
    return problems


if __name__ == "__main__":
    words = [w.strip().lower() for w in os.environ.get("LEAK_WORDS", "").split(",") if w.strip()]
    found = check(pathlib.Path(__file__).resolve().parents[1] / "dist", words)
    print("\n".join(found) or "CHECK-OK")
    sys.exit(bool(found))
