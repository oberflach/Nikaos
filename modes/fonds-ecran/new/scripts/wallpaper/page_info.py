"""Local: the title and tags a wallpaper's own page gives, for the picker's bubble."""

import html
import re

# Words every page repeats: useless as a search.
GENERIC = {"wallpaper", "wallpapers", "live wallpaper", "live wallpapers", "animated wallpaper",
           "video wallpaper", "video background", "wallpaper engine", "animated", "live", "4k"}


def clean(text):
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return " ".join(text.replace("|", " ").replace(";", " ").split()).strip(" #")


def title_of(page):
    m = (re.search(r'property="og:title"\s+content="([^"]*)"', page)
         or re.search(r'content="([^"]*)"\s+property="?og:title', page)
         or re.search(r'content=([^\s>]+)\s+property=og:title', page)
         or re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S))
    if not m:
        return ""
    title = re.sub(r"\s*[-–]\s*[\w]+\.com\s*$", "", clean(m.group(1)), flags=re.I)
    return re.split(r"\s*(?:free\s+)?(?:-\s*)?(?:live|animated) wallpaper", title, flags=re.I)[0].strip(" -–")


def raw_tags(page, site):
    if site in ("moewalls", "livewallpapers4free"):
        return re.findall(r'<a[^>]+rel="tag"[^>]*>(.*?)</a>', page, re.S)
    if site == "wallpaperwaifu":
        return re.findall(r'article:tag"\s+content="([^"]+)"', page)
    if site == "motionbgs":
        block = re.search(r'class="?subtags.*?</ul>', page, re.S)
        return re.findall(r'<span>([^<]+)</span>', block.group(0)) if block else []
    # This one mixes the page's tags with site menus: look between title and footer.
    start = page.find("<h1")
    body = page[start:] if start >= 0 else ""
    if site == "desktophut":
        body = body.split("popular-live-wallpapers")[0]
        return re.findall(r'href="(?:https://www\.desktophut\.com)?/tag/[^"]+"[^>]*>\s*([^<]+?)\s*</a>', body)
    return []


def size_of(page, site):
    """'WxH' of the video that would be downloaded, only where the page is reliable."""
    if site == "desktophut":
        m = re.search(r"wallpaper in (\d{3,4})[x×](\d{3,4})", page)
    elif site == "moewalls":
        m = re.search(r'rel="tag"[^>]*>\s*(\d{3,4})x(\d{3,4})\s*<', page)
    elif site == "livewallpapers4free":
        sizes = {int(w): (w, h) for w, h in
                 re.findall(r'enjoyvideo-download-meta">(\d+)\s*[×x]\s*(\d+)', page)}
        # Same preference as the download link chosen in livesites_search.py.
        best = next((sizes[w] for w in (3840, 2560, 1920, 7680) if w in sizes), None)
        return "x".join(best) if best else ""
    elif site == "wallpaperwaifu":
        # The post's own "Resolution:" line (the size list in the menu is the site's).
        m = re.search(r'Resolution:\s*</span>(?:\s|&ensp;|&nbsp;)*<a[^>]*>\s*(\d{3,4})x(\d{3,4})\s*<', page)
    elif site == "motionbgs":
        # The page has a 4K button only when that file exists, else HD alone.
        if re.search(r'href="?/dl/4k/\d', page):
            return "3840x2160"
        return "1920x1080" if re.search(r'href="?/dl/hd/\d', page) else ""
    else:
        return ""
    return f"{m.group(1)}x{m.group(2)}" if m else ""


def info_fields(page, site):
    """'title|tag;tag|WxH' to append to a search result line."""
    tags, seen = [], set()
    for tag in raw_tags(page, site):
        tag = clean(tag)
        tag = re.sub(r"\s+live wallpapers?$", "", tag, flags=re.I)
        key = tag.lower()
        if tag and len(tag) <= 40 and key not in GENERIC and key not in seen and not key.endswith(" wallpaper"):
            seen.add(key)
            tags.append(tag)
    return f"{title_of(page)}|{';'.join(tags[:20])}|{size_of(page, site)}"
