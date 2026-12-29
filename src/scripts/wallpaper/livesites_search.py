#!/usr/bin/env python3
# Local (Nikaos): extra animated wallpaper sites. Same arguments and output as
# moewalls_search.py ("poster|video|fallback|source:id"), plus the site name:
#   livesites_search.py QUERY LIMIT EXCLUDE OFFSET_FILE SITE
import sys, os, re, html
import urllib.request, urllib.parse
import concurrent.futures
import page_info
from retry import give_up

HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64; rv:140.0) Gecko/20100101 Firefox/140.0",
}
PAGES_PER_CALL = 3


def fetch(url):
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?&=%+#"), headers=HEADERS)
    return urllib.request.urlopen(req, timeout=8).read().decode("utf-8", errors="ignore")


def og_image(page):
    m = re.search(r'property="og:image"\s+content="([^"]+)"', page)
    return html.unescape(m.group(1)) if m else ""


def desktophut_page(query, p):
    if query:
        return f"https://www.desktophut.com/search/{urllib.parse.quote(query, safe='')}?page={p}"
    return f"https://www.desktophut.com/?page={p}"


def desktophut_links(page):
    links = re.findall(r'<a href="(/[^"?]+)" class="wallpaper-card"', page)
    return ["https://www.desktophut.com" + l for l in links]


def desktophut_video(page):
    m = re.search(r'https://www\.desktophut\.com/files/[\w-]+\.mp4', page)
    return m.group(0) if m else ""


def waifu_page(query, p):
    base = "https://wallpaperwaifu.com/" + (f"page/{p}/" if p > 1 else "")
    return base + ("?" + urllib.parse.urlencode({"s": query}) if query else "")


def waifu_links(page):
    return re.findall(r'href="(https://wallpaperwaifu\.com/[a-z0-9-]+/[a-z0-9-]+-live-wallpaper-\d+/)"', page)


def waifu_video(page):
    m = re.search(r'id="wf-download"\s+data-id\s*=\s*"\d+"\s+data-url\s*=\s*"([^"]+)"', page)
    return "https://go.wallpaperwaifu.com/download.php?video=" + m.group(1) if m else ""


def free_page(query, p):
    base = "https://livewallpapers4free.com/" + (f"page/{p}/" if p > 1 else "")
    return base + ("?" + urllib.parse.urlencode({"s": query}) if query else "")


def free_links(page):
    return re.findall(r'<a class="ev-card-link" href="(https://livewallpapers4free\.com/[^"]+)"', page)


def free_video(page):
    # Full-quality files, best first (4K is plenty; 8K is only a fallback).
    sizes = {}
    for url, width in re.findall(r'href="(https://livewallpapers4free\.com/download/\d+/)".*?enjoyvideo-download-meta">(\d+)', page, re.S):
        sizes[int(width)] = url
    for width in (3840, 2560, 1920, 7680):
        if width in sizes:
            return sizes[width]
    m = re.search(r'class="kgvid-download-link"[^>]*?href="([^"]+\.mp4)"', page)
    return html.unescape(m.group(1)) if m else ""


def preview_clip(page):
    """The small clip a site plays on its own page (never the full file)."""
    page = page.replace("\\/", "/")
    for pattern, base in (
        (r'https://(?:www|media)\.desktophut\.com/previews/[\w-]+\.mp4', ""),
        (r'/wp-content/uploads/preview/[^"\'<> |]+?\.webm', "https://wallpaperwaifu.com"),
        (r'https://livewallpapers4free\.com/wp-content/uploads/[^"\'<> |]+?\.mp4(?="\s+itemprop="contentU)', ""),
    ):
        m = re.search(pattern, page)
        if m:
            return base + m.group(0)
    return ""


SITES = {
    "desktophut": (desktophut_page, desktophut_links, desktophut_video),
    "wallpaperwaifu": (waifu_page, waifu_links, waifu_video),
    "livewallpapers4free": (free_page, free_links, free_video),
}


def main():
    query, limit = sys.argv[1].strip(), int(sys.argv[2])
    exclude = set(filter(None, sys.argv[3].split(",")))
    offset_file, site = sys.argv[4], sys.argv[5]
    page_url, page_links, page_video = SITES[site]
    try:
        with open(offset_file) as f:
            offset = int(f.read().strip())
    except (OSError, ValueError):
        offset = 0

    def detail(link):
        try:
            page = fetch(link)
        except Exception:
            return link  # failed, to be retried
        video, poster = page_video(page), og_image(page)
        media_id = link.rstrip("/").rsplit("/", 1)[-1]
        return (poster, video, media_id, preview_clip(page), page_info.info_fields(page, site)) if video and poster else None

    found, seen, used_up = 0, set(), True
    # desktophut fills pages past the last real one with unrelated videos.
    words = query.lower().split()
    paged = True
    if site == "desktophut" and words and offset + PAGES_PER_CALL > 1:
        try:
            paged = "?page=2" in fetch(page_url(query, 1))
        except Exception:
            paged = False
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for p in range(offset + 1, offset + 1 + PAGES_PER_CALL):
            try:
                links = [l for l in dict.fromkeys(page_links(fetch(page_url(query, p)))) if l not in seen]
            except Exception as e:
                print(f"[{site}] page {p}: {type(e).__name__}: {e}", file=sys.stderr)
                if "404" in str(e):
                    break
                if give_up(offset_file, f"page{p}"):
                    continue
                used_up = False
                break
            if site == "desktophut" and words and p > 1:
                if not paged or not any(w in l.lower() for l in links for w in words):
                    break
            if not links:
                break
            seen.update(links)
            links = [l for l in links if l.rstrip("/").rsplit("/", 1)[-1] not in exclude]
            # map() keeps the site's own order (most relevant first).
            for i in range(0, len(links), limit):
                for item in pool.map(detail, links[i:i + limit]):
                    if isinstance(item, str):
                        if not give_up(offset_file, item):
                            used_up = False
                        continue
                    if not item or found >= limit:
                        continue
                    poster, video, media_id, clip, info = item
                    print(f"{poster}|{video}|{video}|{site}:{media_id}|{clip}|{info}", flush=True)
                    found += 1
                if found >= limit:
                    break
            if found >= limit:
                used_up = False
                break

    # Advance only once these pages have nothing new left.
    if used_up:
        with open(offset_file, "w") as f:
            f.write(str(offset + PAGES_PER_CALL))


if __name__ == "__main__":
    try:
        main()
    except (BrokenPipeError, KeyboardInterrupt):
        os._exit(0)
