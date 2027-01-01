#!/usr/bin/env python3
"""Copia el sitio a dist/ y cambia las direcciones de GitHub Pages por las del dominio propio.

Está aquí y no en los ficheros porque el repo se genera desde otro: un cambio a mano se perdería al publicar.
"""
import pathlib
import re
import shutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKIP = shutil.ignore_patterns(".git", ".github", ".cloudflare", ".nojekyll", "dist", "README.md", "test.html")
TEXT = {".html", ".js", ".css", ".xml", ".txt", ".json", ".md", ".webmanifest", ".svg"}
URLS = {"platform-engineer": "https://franciscoroa.com", "platform-engineer-public": "https://franciscoroa.com",
        "ultraplatform-documentation": "https://docs.franciscoroa.com"}


def rewrite(text):
    for old, url in URLS.items():
        # También sin "https://": es el texto visible de algún enlace.
        text = re.sub(rf"(https://)?franroa\.github\.io/{re.escape(old)}(?![\w-])",
                      lambda m, url=url: url if m[1] else url.removeprefix("https://"), text)
    return text


def build(out=ROOT / "dist"):
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(ROOT, out, ignore=SKIP)
    for path in out.rglob("*"):
        if path.is_file() and path.suffix in TEXT:
            path.write_text(rewrite(path.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"BUILD-OK: {sum(p.is_file() for p in out.rglob('*'))} ficheros")


if __name__ == "__main__":
    build()
