#!/usr/bin/env python3
"""Builds feed.xml and index.html from podcast.json + episodes.json."""
import html
import json
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent


def load():
    cfg = json.loads((ROOT / "podcast.json").read_text(encoding="utf-8"))
    eps_file = ROOT / "episodes.json"
    eps = json.loads(eps_file.read_text(encoding="utf-8")) if eps_file.exists() else []
    return cfg, eps


def hms(seconds):
    s = int(round(seconds))
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def para_html(text):
    return "".join(f"<p>{html.escape(p).replace(chr(10), '<br>')}</p>" for p in text.split("\n\n"))


def build_feed(cfg, eps):
    base = cfg["base_url"].rstrip("/")
    now = format_datetime(datetime.now(timezone.utc))
    explicit = "true" if cfg["explicit"] else "false"
    items = []
    for ep in sorted(eps, key=lambda e: e["pub_date"], reverse=True):
        url = f"{base}/episodes/{ep['file']}"
        pub = format_datetime(datetime.fromisoformat(ep["pub_date"]))
        num = f"\n      <itunes:episode>{ep['number']}</itunes:episode>" if ep.get("number") else ""
        items.append(f"""    <item>
      <title>{escape(ep['title'])}</title>
      <description>{cdata(para_html(ep['description']))}</description>
      <itunes:summary>{escape(ep['description'])}</itunes:summary>
      <enclosure url="{escape(url)}" length="{ep['bytes']}" type="audio/mpeg"/>
      <guid isPermaLink="false">{escape(ep['guid'])}</guid>
      <pubDate>{pub}</pubDate>
      <itunes:duration>{hms(ep['duration'])}</itunes:duration>
      <itunes:explicit>{explicit}</itunes:explicit>
      <itunes:episodeType>full</itunes:episodeType>{num}
      <itunes:image href="{escape(base + '/' + cfg['cover'])}"/>
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"
  xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd"
  xmlns:atom="http://www.w3.org/2005/Atom"
  xmlns:content="http://purl.org/rss/1.0/modules/content/">
  <channel>
    <title>{escape(cfg['title'])}</title>
    <link>{escape(base)}/</link>
    <atom:link href="{escape(base)}/feed.xml" rel="self" type="application/rss+xml"/>
    <language>{cfg['language']}</language>
    <description>{cdata(cfg['description'])}</description>
    <itunes:summary>{escape(cfg['description'])}</itunes:summary>
    <itunes:author>{escape(cfg['author'])}</itunes:author>
    <itunes:owner>
      <itunes:name>{escape(cfg['owner_name'])}</itunes:name>
      <itunes:email>{escape(cfg['owner_email'])}</itunes:email>
    </itunes:owner>
    <itunes:image href="{escape(base + '/' + cfg['cover'])}"/>
    <image>
      <url>{escape(base + '/' + cfg['cover'])}</url>
      <title>{escape(cfg['title'])}</title>
      <link>{escape(base)}/</link>
    </image>
    <itunes:category text="{escape(cfg['category'])}">
      <itunes:category text="{escape(cfg['subcategory'])}"/>
    </itunes:category>
    <itunes:explicit>{explicit}</itunes:explicit>
    <itunes:type>{cfg['type']}</itunes:type>
    <copyright>{escape(cfg['author'])} – unofficial fan project</copyright>
    <lastBuildDate>{now}</lastBuildDate>
{chr(10).join(items)}
  </channel>
</rss>
"""


def build_index(cfg, eps):
    rows = "".join(
        f"<li><strong>{html.escape(e['title'])}</strong><br>"
        f"<audio controls preload=\"none\" src=\"episodes/{html.escape(e['file'])}\"></audio></li>"
        for e in sorted(eps, key=lambda e: e["pub_date"], reverse=True)
    ) or "<li>No episodes yet.</li>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(cfg['title'])}</title>
<link rel="alternate" type="application/rss+xml" href="feed.xml">
<style>body{{font-family:system-ui,sans-serif;max-width:42rem;margin:2rem auto;padding:0 1rem;line-height:1.5}}img{{max-width:16rem;border-radius:8px}}li{{margin:1rem 0}}audio{{width:100%}}</style>
</head><body>
<img src="{html.escape(cfg['cover'])}" alt="Cover">
<h1>{html.escape(cfg['title'])}</h1>
{para_html(cfg['description'])}
<p><a href="feed.xml">RSS feed</a></p>
<h2>Episodes</h2><ul>{rows}</ul>
</body></html>
"""


def main():
    cfg, eps = load()
    (ROOT / "feed.xml").write_text(build_feed(cfg, eps), encoding="utf-8")
    (ROOT / "index.html").write_text(build_index(cfg, eps), encoding="utf-8")
    print(f"feed.xml written with {len(eps)} episode(s)")


if __name__ == "__main__":
    main()
