#!/usr/bin/env python3
"""Build the Apple Music card with a daily pick from the playlist.

Reads the public playlist page. If no songs can be read, the existing card is kept.
"""
import datetime as dt
import json
import os
import random
import re
import sys
import urllib.request
from html import escape, unescape

URL = os.environ.get("PLAYLIST_URL", "https://music.apple.com/in/playlist/favourite-songs/pl.u-qpUdX0qrll")
OUT = os.environ.get("OUT_FILE", "assets/apple-music.svg")


def get(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
        "Accept-Language": "en-IN,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def from_ld(html):
    songs = []
    for m in re.finditer(r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S):
        try:
            data = json.loads(unescape(m.group(1)))
        except ValueError:
            continue
        for d in walk(data):
            if d.get("@type") == "MusicRecording" and d.get("name"):
                artist = d.get("byArtist")
                if isinstance(artist, list):
                    artist = ", ".join(a.get("name", "") for a in artist if isinstance(a, dict))
                elif isinstance(artist, dict):
                    artist = artist.get("name", "")
                songs.append((d["name"], artist or ""))
    return songs


def from_server_data(html):
    songs = []
    m = re.search(r'<script[^>]+id="serialized-server-data"[^>]*>(.*?)</script>', html, re.S)
    if not m:
        return songs
    try:
        data = json.loads(m.group(1))
    except ValueError:
        return songs
    for d in walk(data):
        title = d.get("title")
        if not isinstance(title, str):
            continue
        artist = d.get("artistName")
        if not artist and isinstance(d.get("subtitleLinks"), list) and d["subtitleLinks"]:
            artist = ", ".join(s.get("title", "") for s in d["subtitleLinks"] if isinstance(s, dict))
        kind = json.dumps(d.get("contentDescriptor", {}))
        if artist and ("song" in kind.lower() or "trackNumber" in d or "duration" in d):
            songs.append((title, artist))
    return songs


def clip(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + "…"


def card(song, artist, total):
    rnd = random.Random(7)
    bars = []
    for i in range(16):
        x = 600 + i * 12
        d = 0.6 + rnd.random() * 0.8
        delay = rnd.random() * 0.6
        bars.append(f'<rect x="{x}" y="40" width="7" height="70" rx="3" fill="url(#eq)" class="bar" '
                    f'style="animation-duration:{d:.2f}s;animation-delay:-{delay:.2f}s"/>')
    count = f" · {total} SONGS" if total else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="150" viewBox="0 0 820 150" role="img" aria-label="On repeat: {escape(song)} by {escape(artist)}">
<style>
  .t {{ font: 800 24px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: #f2f2f2; }}
  .a {{ font: 500 14px 'Segoe UI', Ubuntu, 'Helvetica Neue', sans-serif; fill: #a8a8a8; }}
  .s {{ font: 600 11px 'JetBrains Mono', Consolas, monospace; fill: #8a8a8a; letter-spacing: 3px; }}
  .c {{ font: 600 12px 'Segoe UI', Ubuntu, sans-serif; fill: #fff; }}
  .bar {{ transform-box: fill-box; transform-origin: bottom; animation-name: eq; animation-iteration-count: infinite; animation-direction: alternate; animation-timing-function: ease-in-out; }}
  @keyframes eq {{ 0% {{ transform: scaleY(.15); }} 100% {{ transform: scaleY(1); }} }}
  .spin {{ transform-box: fill-box; transform-origin: center; animation: spin 6s linear infinite; }}
  @keyframes spin {{ to {{ transform: rotate(360deg); }} }}
</style>
<defs>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#151515"/><stop offset="1" stop-color="#0b0b0b"/></linearGradient>
  <linearGradient id="eq" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#444"/><stop offset="1" stop-color="#e6e6e6"/></linearGradient>
  <linearGradient id="am" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fa5a73"/><stop offset="1" stop-color="#fb2d4c"/></linearGradient>
</defs>
<rect x=".5" y=".5" width="819" height="149" rx="14" fill="url(#bg)" stroke="#2a2a2a"/>
<g class="spin">
  <circle cx="85" cy="75" r="48" fill="#0f0f0f" stroke="#333" stroke-width="2"/>
  <circle cx="85" cy="75" r="38" fill="none" stroke="#222"/><circle cx="85" cy="75" r="28" fill="none" stroke="#222"/>
  <circle cx="85" cy="75" r="14" fill="url(#am)"/><circle cx="85" cy="75" r="3" fill="#0b0b0b"/>
  <path d="M85 27 a48 48 0 0 1 34 14" stroke="#666" stroke-width="2" fill="none"/>
</g>
<text x="160" y="40" class="s">ON REPEAT · APPLE MUSIC{count}</text>
<text x="160" y="72" class="t">{escape(clip(song, 34))}</text>
<text x="160" y="94" class="a">{escape(clip(artist, 50))}</text>
<rect x="160" y="108" width="118" height="26" rx="13" fill="url(#am)"/>
<text x="219" y="125" text-anchor="middle" class="c">▶  Listen now</text>
{"".join(bars)}
</svg>
'''


def main():
    try:
        html = get(URL)
    except Exception as e:  # keep the old card when the page can't be read
        print("could not read playlist:", e)
        return
    songs = from_ld(html) or from_server_data(html)
    seen, uniq = set(), []
    for s in songs:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    print(f"found {len(uniq)} songs")
    if not uniq:
        return
    m = re.search(r'(\d+)\s+(?:songs|Songs)', html)
    total = int(m.group(1)) if m else len(uniq)
    pick = uniq[dt.date.today().toordinal() % len(uniq)]
    print("pick:", pick)
    os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(card(pick[0], pick[1], total))


if __name__ == "__main__":
    if "--demo" in sys.argv:
        print(card("Haan Main Galat", "Pritam, Arijit Singh & Shashwat Singh", 300))
    else:
        main()
