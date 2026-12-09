#!/usr/bin/env python3
"""Сборка сайта: общий шаблон + страницы на трёх языках → готовые HTML, sitemap.xml, robots.txt.

    python3 tools/build.py          # собрать
    python3 tools/build.py --check  # проверить, что собранные файлы актуальны (для CI)

Содержимое страниц правится в src/pages/<lang>/<page>.html. Шапка, подвал, переключатель
языков и все SEO-теги (canonical, hreflang, Open Graph, JSON-LD) собираются здесь, один раз.
Только стандартная библиотека.
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC = ROOT / "src" / "pages"

SITE = "https://work-landing-two.vercel.app"
GITHUB = "https://github.com/wishka"
EMAIL = "roucke013@gmail.com"
PAGES = ["index", "projects", "demo", "pricing", "contacts"]
DEFAULT_LANG = "ru"

LANGS = {
    "ru": {
        "dir": "",
        "label": "RU",
        "title": "Русский",
        "locale": "ru_RU",
        "name": "Андрей Канцев",
        "job": "Senior Data Engineer",
        "nav": {"index": "О себе", "projects": "Проекты", "demo": "Демо", "pricing": "Цены", "contacts": "Контакты"},
        "menu": "Меню",
        "switch": "Язык",
        "skip": "Перейти к содержанию",
    },
    "en": {
        "dir": "en/",
        "label": "EN",
        "title": "English",
        "locale": "en_US",
        "name": "Andrew Kancev",
        "job": "Senior Data Engineer",
        "nav": {"index": "About", "projects": "Projects", "demo": "Demo", "pricing": "Pricing", "contacts": "Contact"},
        "menu": "Menu",
        "switch": "Language",
        "skip": "Skip to content",
    },
    "ja": {
        "dir": "ja/",
        "label": "JA",
        "title": "日本語",
        "locale": "ja_JP",
        "name": "アンドレイ・カンツェフ",
        "job": "シニアデータエンジニア",
        "nav": {"index": "プロフィール", "projects": "プロジェクト", "demo": "デモ", "pricing": "料金", "contacts": "お問い合わせ"},
        "menu": "メニュー",
        "switch": "言語",
        "skip": "本文へスキップ",
    },
}

FRONT = re.compile(r"\A<!--\s*\n(.*?)\n-->\s*\n", re.S)


def url(lang: str, page: str) -> str:
    """Абсолютный канонический адрес страницы."""
    path = LANGS[lang]["dir"] + ("" if page == "index" else f"{page}.html")
    return f"{SITE}/{path}"


def rel(from_lang: str, to_lang: str, page: str) -> str:
    """Относительная ссылка между языковыми версиями, чтобы сайт работал и локально."""
    if from_lang == to_lang:
        return f"{page}.html" if page != "index" else "./"
    up = "../" if LANGS[from_lang]["dir"] else ""
    target = LANGS[to_lang]["dir"] + ("" if page == "index" else f"{page}.html")
    return (up + target) or "./"


def parse(path: pathlib.Path) -> tuple[dict, str]:
    text = path.read_text(encoding="utf-8")
    m = FRONT.match(text)
    if not m:
        raise SystemExit(f"{path}: нет блока <!-- title/description -->")
    meta = {}
    for line in m.group(1).splitlines():
        if line.strip():
            k, _, v = line.partition(":")
            meta[k.strip()] = v.strip()
    for key in ("title", "description"):
        if not meta.get(key):
            raise SystemExit(f"{path}: не заполнено поле {key}")
    return meta, text[m.end():].strip()


def person_ld(lang: str) -> str:
    L = LANGS[lang]
    data = {
        "@context": "https://schema.org",
        "@type": "ProfilePage",
        "url": url(lang, "index"),
        "inLanguage": lang,
        "mainEntity": {
            "@type": "Person",
            "name": L["name"],
            "alternateName": [LANGS[x]["name"] for x in LANGS if x != lang],
            "jobTitle": L["job"],
            "url": url(lang, "index"),
            "email": f"mailto:{EMAIL}",
            "sameAs": [GITHUB],
            "address": {"@type": "PostalAddress", "addressLocality": "Yerevan", "addressCountry": "AM"},
            "knowsLanguage": ["ru", "en", "ja"],
            "knowsAbout": [
                "Data Engineering", "Data Warehousing", "dbt", "Apache Kafka", "Apache Airflow",
                "Greenplum", "ClickHouse", "PostgreSQL", "Snowflake", "Python", "SQL", "RAG", "LLM",
            ],
        },
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def render(lang: str, page: str, meta: dict, body: str) -> str:
    L = LANGS[lang]
    up = "../" if L["dir"] else ""
    e = html.escape
    title, desc = meta["title"], meta["description"]
    canonical = url(lang, page)

    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{code}" href="{url(code, page)}">' for code in LANGS
    ) + f'\n  <link rel="alternate" hreflang="x-default" href="{url(DEFAULT_LANG, page)}">'
    og_alt = "\n".join(
        f'  <meta property="og:locale:alternate" content="{LANGS[c]["locale"]}">' for c in LANGS if c != lang
    )
    current_page = ' aria-current="page" class="active"'
    current_lang = ' aria-current="true" class="active"'
    nav = "\n".join(
        f'        <li><a href="{rel(lang, lang, p)}"{current_page if p == page else ""}>{L["nav"][p]}</a></li>'
        for p in PAGES
    )
    switch = "\n".join(
        f'        <a href="{rel(lang, code, page)}" hreflang="{code}" lang="{code}" title="{LANGS[code]["title"]}"'
        f'{current_lang if code == lang else ""} data-lang="{code}">{LANGS[code]["label"]}</a>'
        for code in LANGS
    )
    scripts = "".join(f'\n  <script src="{up}{s}"></script>' for s in meta.get("scripts", "").split() if s)
    ld = f'\n  <script type="application/ld+json">\n{person_ld(lang)}\n  </script>' if page == "index" else ""

    return f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="author" content="{e(L["name"])}">
  <meta name="theme-color" content="#0e1116">
  <link rel="canonical" href="{canonical}">
{alternates}
  <meta property="og:type" content="{"profile" if page == "index" else "website"}">
  <meta property="og:site_name" content="kancev.data">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{SITE}/og.png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:locale" content="{L["locale"]}">
{og_alt}
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Manrope:wght@400;500;600;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{up}css/style.css">{ld}
</head>
<body>
  <a class="skip" href="#main">{L["skip"]}</a>
  <header class="site-header">
    <div class="wrap">
      <a class="logo" href="{rel(lang, lang, "index")}">kancev<span>.</span>data</a>
      <button class="burger" aria-label="{L["menu"]}" aria-expanded="false">☰</button>
      <ul class="nav">
{nav}
      </ul>
      <nav class="lang-switch" aria-label="{L["switch"]}">
{switch}
      </nav>
    </div>
  </header>

{body.replace("<main>", '<main id="main">', 1)}

  <footer class="site-footer">
    <div class="wrap">
      <span>© <span id="year">{dt.date.today().year}</span> {e(L["name"])}</span>
      <span class="mono"><a href="{GITHUB}" target="_blank" rel="noopener">github.com/wishka</a></span>
    </div>
  </footer>
  <script src="{up}js/main.js"></script>{scripts}
</body>
</html>
"""


def sitemap() -> str:
    today = dt.date.today().isoformat()
    items = []
    for page in PAGES:
        for lang in LANGS:
            links = "\n".join(
                f'    <xhtml:link rel="alternate" hreflang="{c}" href="{url(c, page)}"/>' for c in LANGS
            )
            prio = "1.0" if page == "index" else "0.8"
            items.append(
                f"  <url>\n    <loc>{url(lang, page)}</loc>\n    <lastmod>{today}</lastmod>\n"
                f"    <priority>{prio}</priority>\n{links}\n"
                f'    <xhtml:link rel="alternate" hreflang="x-default" href="{url(DEFAULT_LANG, page)}"/>\n  </url>'
            )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(items) + "\n</urlset>\n"
    )


def robots() -> str:
    return f"User-agent: *\nAllow: /\nDisallow: /api/\n\nSitemap: {SITE}/sitemap.xml\n"


def build() -> dict[pathlib.Path, str]:
    out: dict[pathlib.Path, str] = {}
    for lang, L in LANGS.items():
        for page in PAGES:
            meta, body = parse(SRC / lang / f"{page}.html")
            out[ROOT / L["dir"] / f"{page}.html"] = render(lang, page, meta, body)
    out[ROOT / "sitemap.xml"] = sitemap()
    out[ROOT / "robots.txt"] = robots()
    return out


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", help="не писать файлы, только сверить")
    args = p.parse_args()

    files = build()
    # дата в sitemap и год в подвале меняются сами — при сверке их не сравниваем
    norm = lambda s: re.sub(r"<lastmod>.*?</lastmod>|<span id=\"year\">\d+</span>", "", s)  # noqa: E731
    stale = []
    for path, content in files.items():
        if args.check:
            if not path.exists() or norm(path.read_text(encoding="utf-8")) != norm(content):
                stale.append(path.relative_to(ROOT))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    if args.check and stale:
        print("Устарели, запустите python3 tools/build.py:", *stale, sep="\n  ")
        return 1
    print(f"{'ok' if args.check else 'built'}: {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
