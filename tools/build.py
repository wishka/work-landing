#!/usr/bin/env python3
"""Сборка сайта PrismX: общий шаблон + страницы на пяти языках → готовые HTML, sitemap.xml, robots.txt.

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

SITE = "https://prismx.ru"
BRAND = "PrismX"
GITHUB = "https://github.com/wishka"
EMAIL = "roucke013@gmail.com"
# Реквизиты для подвала: впишите свои после регистрации ИП в Армении (ՀՎՀՀ — армянский ИНН)
LEGAL = "ИП [ФИО], Армения · ИНН (ՀՎՀՀ) [номер]"
LEGAL_EN = "Sole proprietor [FULL NAME], Armenia · TIN [number]"
LEGAL_HY = "Անհատ ձեռնարկատեր [ԱՆՈՒՆ ԱԶԳԱՆՈՒՆ], Հայաստան · ՀՎՀՀ [համար]"
NAV = ["index", "projects", "demo", "pricing", "contacts"]
PAGES = NAV + ["privacy", "contract"]
PAGE_LANGS = {
    "privacy": ["ru", "en", "hy"],  # политика конфиденциальности: русская, английская, армянская
    "contract": ["ru", "en", "ja", "ko", "zh", "hy"],  # шаблон договора — на всех языках
}
DEFAULT_LANG = "ru"

LANGS = {
    "ru": {
        "dir": "", "label": "RU", "title": "Русский", "html": "ru", "hreflang": "ru", "locale": "ru_RU",
        "founder": "Андрей Канцев", "role": "Основатель, ведущий архитектор данных",
        "nav": {"index": "Главная", "projects": "Кейсы", "demo": "Демо", "pricing": "Цены", "contacts": "Контакты"},
        "menu": "Меню", "switch": "Язык", "skip": "Перейти к содержанию",
        "privacy": "Политика конфиденциальности", "contract": "Договор (шаблон)", "legal": LEGAL,
    },
    "en": {
        "dir": "en/", "label": "EN", "title": "English", "html": "en", "hreflang": "en", "locale": "en_US",
        "founder": "Andrew Kancev", "role": "Founder, lead data architect",
        "nav": {"index": "Home", "projects": "Case studies", "demo": "Demo", "pricing": "Pricing", "contacts": "Contact"},
        "menu": "Menu", "switch": "Language", "skip": "Skip to content",
        "privacy": "Privacy policy", "contract": "Service agreement", "legal": LEGAL_EN,
    },
    "ja": {
        "dir": "ja/", "label": "JA", "title": "日本語", "html": "ja", "hreflang": "ja", "locale": "ja_JP",
        "founder": "アンドレイ・カンツェフ", "role": "創業者・リードデータアーキテクト",
        "nav": {"index": "ホーム", "projects": "事例", "demo": "デモ", "pricing": "料金", "contacts": "お問い合わせ"},
        "menu": "メニュー", "switch": "言語", "skip": "本文へスキップ",
        "privacy": "プライバシーポリシー（英語）", "contract": "業務委託契約書", "legal": LEGAL_EN,
    },
    "ko": {
        "dir": "ko/", "label": "KO", "title": "한국어", "html": "ko", "hreflang": "ko", "locale": "ko_KR",
        "founder": "안드레이 칸체프", "role": "창업자 · 리드 데이터 아키텍트",
        "nav": {"index": "홈", "projects": "사례", "demo": "데모", "pricing": "요금", "contacts": "문의"},
        "menu": "메뉴", "switch": "언어", "skip": "본문으로 건너뛰기",
        "privacy": "개인정보 처리방침(영문)", "contract": "용역 계약서", "legal": LEGAL_EN,
    },
    "zh": {
        "dir": "zh/", "label": "ZH", "title": "简体中文", "html": "zh-Hans", "hreflang": "zh-Hans", "locale": "zh_CN",
        "founder": "安德烈·坎采夫", "role": "创始人 · 首席数据架构师",
        "nav": {"index": "首页", "projects": "案例", "demo": "演示", "pricing": "价格", "contacts": "联系"},
        "menu": "菜单", "switch": "语言", "skip": "跳到正文",
        "privacy": "隐私政策（英文）", "contract": "服务合同", "legal": LEGAL_EN,
    },
    # Армянский — только для политики конфиденциальности: в общем переключателе языков его нет
    "hy": {
        "dir": "hy/", "label": "HY", "title": "Հայերեն", "html": "hy", "hreflang": "hy", "locale": "hy_AM",
        "founder": "Անդրեյ Կանցև", "role": "Հիմնադիր, տվյալների առաջատար ճարտարապետ",
        "nav": {"index": "Գլխավոր", "projects": "Նախագծեր", "demo": "Դեմո", "pricing": "Գներ", "contacts": "Կապ"},
        "menu": "Ընտրացանկ", "switch": "Լեզու", "skip": "Անցնել բովանդակությանը",
        "privacy": "Գաղտնիության քաղաքականություն", "contract": "Պայմանագրի ձևանմուշ", "legal": LEGAL_HY, "hidden": True,
    },
}
VISIBLE = [code for code, L in LANGS.items() if not L.get("hidden")]

LOGO = (
    '<svg width="32" height="22" viewBox="0 0 34 24" aria-hidden="true">'
    '<path d="M10 2 L19 22 H1 Z" fill="none" stroke="#E9ECF5" stroke-width="1.8"/>'
    '<path d="M15 11 L33 5" stroke="#8B7CFF" stroke-width="1.8"/>'
    '<path d="M15.5 12.5 L33 12" stroke="#38D6E8" stroke-width="1.8"/>'
    '<path d="M16 14 L33 19" stroke="#B7F34A" stroke-width="1.8"/></svg>'
)

FRONT = re.compile(r"\A<!--\s*\n(.*?)\n-->\s*\n", re.S)


def langs_of(page: str) -> list[str]:
    return PAGE_LANGS.get(page, VISIBLE)


def url(lang: str, page: str) -> str:
    """Абсолютный канонический адрес страницы."""
    path = LANGS[lang]["dir"] + ("" if page == "index" else f"{page}.html")
    return f"{SITE}/{path}"


def rel(from_lang: str, to_lang: str, page: str) -> str:
    """Относительная ссылка между страницами, чтобы сайт работал и локально.
    Если страницы нет на нужном языке — ведём на её английскую версию, иначе на главную."""
    if to_lang not in langs_of(page):
        page_lang = "en" if "en" in langs_of(page) else None
        if page_lang:
            to_lang = page_lang
        else:
            page = "index"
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


def org_ld(lang: str) -> str:
    L = LANGS[lang]
    data = {
        "@context": "https://schema.org",
        "@type": "ProfessionalService",
        "name": BRAND,
        "url": url(lang, "index"),
        "logo": f"{SITE}/favicon.svg",
        "image": f"{SITE}/og.png",
        "email": f"mailto:{EMAIL}",
        "inLanguage": L["hreflang"],
        "areaServed": ["RU", "Worldwide"],
        "knowsAbout": [
            "Data Engineering", "Data Warehouse", "Data Platform", "dbt", "Apache Kafka", "Apache Airflow",
            "Greenplum", "ClickHouse", "PostgreSQL", "Snowflake", "RAG", "LLM", "Fraud detection data",
        ],
        "sameAs": [GITHUB],
        "founder": {
            "@type": "Person",
            "name": L["founder"],
            "alternateName": sorted({LANGS[x]["founder"] for x in VISIBLE if x != lang} | {"Andrey Kantsev", "Andrei Kantsev"}),
            "jobTitle": L["role"],
            "image": f"{SITE}/img/founder.jpg",
            "sameAs": [GITHUB],
        },
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def render(lang: str, page: str, meta: dict, body: str) -> str:
    L = LANGS[lang]
    up = "../" if L["dir"] else ""
    e = html.escape
    title, desc = meta["title"], meta["description"]
    canonical = url(lang, page)
    avail = langs_of(page)

    alternates = "\n".join(
        f'  <link rel="alternate" hreflang="{LANGS[c]["hreflang"]}" href="{url(c, page)}">' for c in avail
    ) + f'\n  <link rel="alternate" hreflang="x-default" href="{url(DEFAULT_LANG, page)}">'
    og_alt = "\n".join(
        f'  <meta property="og:locale:alternate" content="{LANGS[c]["locale"]}">' for c in avail if c != lang
    )
    current_page = ' aria-current="page" class="active"'
    current_lang = ' aria-current="true" class="active"'
    nav = "\n".join(
        f'        <li><a href="{rel(lang, lang, p)}"{current_page if p == page else ""}>{L["nav"][p]}</a></li>'
        for p in NAV
    )
    switch = "\n".join(
        f'        <a href="{rel(lang, code, page)}" hreflang="{LANGS[code]["hreflang"]}" lang="{LANGS[code]["html"]}" '
        f'title="{LANGS[code]["title"]}"{current_lang if code == lang else ""} data-lang="{code}">{LANGS[code]["label"]}</a>'
        for code in LANGS
        if not LANGS[code].get("hidden") or code in avail
    )
    scripts = "".join(f'\n  <script src="{up}{s}"></script>' for s in meta.get("scripts", "").split() if s)
    ld = f'\n  <script type="application/ld+json">\n{org_ld(lang)}\n  </script>' if page == "index" else ""
    robots = '\n  <meta name="robots" content="noindex, follow">' if meta.get("noindex") else ""
    legal = f" · {e(L['legal'])}" if L["legal"] else ""

    return f"""<!DOCTYPE html>
<html lang="{L["html"]}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="author" content="{BRAND}">
  <meta name="theme-color" content="#07090F">{robots}
  <link rel="canonical" href="{canonical}">
{alternates}
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="{BRAND}">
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
  <link rel="preload" href="{up}fonts/inter.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="{up}css/style.css">{ld}
</head>
<body>
  <a class="skip" href="#main">{L["skip"]}</a>
  <header class="site-header">
    <div class="wrap">
      <a class="logo" href="{rel(lang, lang, "index")}">{LOGO}{BRAND}</a>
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
      <span>© <span id="year">{dt.date.today().year}</span> {BRAND}{legal}</span>
      <a href="mailto:{EMAIL}">{EMAIL}</a>
      <a href="{rel(lang, lang, "privacy")}">{L["privacy"]}</a>
      <a href="{rel(lang, lang, "contract")}">{L["contract"]}</a>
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
        avail = langs_of(page)
        for lang in avail:
            links = "\n".join(
                f'    <xhtml:link rel="alternate" hreflang="{LANGS[c]["hreflang"]}" href="{url(c, page)}"/>' for c in avail
            )
            prio = "1.0" if page == "index" else ("0.3" if page in ("privacy", "contract") else "0.8")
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
    return f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n"


def build() -> dict[pathlib.Path, str]:
    out: dict[pathlib.Path, str] = {}
    for page in PAGES:
        for lang in langs_of(page):
            meta, body = parse(SRC / lang / f"{page}.html")
            out[ROOT / LANGS[lang]["dir"] / f"{page}.html"] = render(lang, page, meta, body)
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
