#!/usr/bin/env python3
"""칼럼 글 목록으로 RSS(blog/rss.xml)를 만듭니다. 네이버 서치어드바이저 'RSS 제출'용.

사용법: python3 scripts/rss.py
blog/posts/*.html 의 제목·설명·대표 주소·발행일을 읽어 최신 글 50편을 넣습니다.
"""
import html
import json
import os
import re
from datetime import datetime, timezone, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = json.load(open(os.path.join(ROOT, "scripts", "indexnow.json"), encoding="utf-8"))
HOST = CFG["host"]
SITE = {
    "drbeautylab.co.kr": ("닥터뷰티랩 칼럼", "서울 강서구 마곡 닥터뷰티랩의 눈썹 반영구·두피문신 칼럼"),
    "drawyourlife.co.kr": ("당신을 그리다 칼럼", "서울 강서구 마곡 퍼스널컬러·이미지 컨설팅 '당신을 그리다'의 칼럼"),
}.get(HOST, (HOST + " 칼럼", HOST + " 칼럼"))
KST = timezone(timedelta(hours=9))
LIMIT = 50


def pick(pattern, text):
    m = re.search(pattern, text, re.S | re.I)
    return html.unescape(m.group(1)).strip() if m else ""


def parse_date(s):
    s = s.strip()
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M%z", "%Y-%m-%d"):
        try:
            d = datetime.strptime(s.replace("Z", "+0000").replace("+09:00", "+0900"), fmt)
            return d if d.tzinfo else d.replace(tzinfo=KST)
        except ValueError:
            continue
    return None


def main():
    folder = os.path.join(ROOT, "blog", "posts")
    items = []
    for name in os.listdir(folder):
        if not name.endswith(".html"):
            continue
        t = open(os.path.join(folder, name), encoding="utf-8", errors="ignore").read()
        if re.search(r'<meta[^>]+name=["\']robots["\'][^>]+noindex', t, re.I):
            continue
        title = re.sub(r"\s*\|\s*[^|]+$", "", pick(r"<title>(.*?)</title>", t))
        desc = pick(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)', t)
        link = pick(r'<link\s+rel=["\']canonical["\']\s+href=["\']([^"\']+)', t)
        date = parse_date(pick(r'"datePublished"\s*:\s*"([^"]+)"', t)) or \
            parse_date(pick(r'article:published_time["\']\s+content=["\']([^"\']+)', t))
        if not (title and link and date):
            continue
        items.append((date, title, desc, link))
    items.sort(key=lambda x: x[0], reverse=True)
    items = items[:LIMIT]
    esc = lambda s: html.escape(s, quote=False)
    now = (items[0][0] if items else datetime.now(KST)).strftime("%a, %d %b %Y %H:%M:%S %z")
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
           "<channel>",
           f"<title>{esc(SITE[0])}</title>",
           f"<link>https://{HOST}/blog/</link>",
           f"<description>{esc(SITE[1])}</description>",
           "<language>ko</language>",
           f"<lastBuildDate>{now}</lastBuildDate>",
           f'<atom:link href="https://{HOST}/blog/rss.xml" rel="self" type="application/rss+xml"/>']
    for date, title, desc, link in items:
        out += ["<item>",
                f"<title>{esc(title)}</title>",
                f"<link>{esc(link)}</link>",
                f'<guid isPermaLink="true">{esc(link)}</guid>',
                f"<description>{esc(desc)}</description>",
                f"<pubDate>{date.strftime('%a, %d %b %Y %H:%M:%S %z')}</pubDate>",
                "</item>"]
    out += ["</channel>", "</rss>"]
    with open(os.path.join(ROOT, "blog", "rss.xml"), "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print(f"RSS: {len(items)}편 (전체 글 중 최신 {LIMIT}편까지)")


if __name__ == "__main__":
    main()
