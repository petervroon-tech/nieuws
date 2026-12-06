#!/usr/bin/env python3
"""Nederlands Openbaar Nieuws — Aggregator & Web Server."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import html
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import threading
import time
from urllib.parse import parse_qs, urljoin, urlparse
import urllib.request
import xml.etree.ElementTree as ET

PORT = int(os.environ.get("PORT", "8080"))
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
CACHE_TTL_SECONDS = 300
MAX_ITEMS_PER_FEED = 30

FEEDS = [
    # Lezen — Onafhankelijke & kritische bronnen (geen DPG / mainstream / linkse activisme)
    {"name": "Follow the Money", "source": "Follow the Money", "category": "Onafhankelijk", "type": "read", "url": "https://www.ftm.nl/feed"},
    {"name": "Wynia's Week", "source": "Wynia's Week", "category": "Onafhankelijk", "type": "read", "url": "https://www.wyniasweek.nl/feed/"},
    {"name": "ThePostOnline", "source": "ThePostOnline", "category": "Kritisch", "type": "read", "url": "https://tpo.nl/feed/"},
    {"name": "Indepen", "source": "Indepen", "category": "Onafhankelijk", "type": "read", "url": "https://indepen.nl/feed/"},
    {"name": "De Andere Krant", "source": "De Andere Krant", "category": "Onafhankelijk", "type": "read", "url": "https://deanderekrant.nl/feed/"},
    {"name": "Café Weltschmerz", "source": "Café Weltschmerz", "category": "Onafhankelijk", "type": "read", "url": "https://cafeweltschmerz.nl/feed/"},
    {"name": "Blckbx", "source": "Blckbx", "category": "Onafhankelijk", "type": "read", "url": "https://www.blckbx.tv/feed"},
    {"name": "NineForNews", "source": "NineForNews", "category": "Kritisch", "type": "read", "url": "https://www.ninefornews.nl/feed/"},
    {"name": "OpinieZ", "source": "OpinieZ", "category": "Kritisch", "type": "read", "url": "https://opiniez.com/feed/"},
    {"name": "Doorbraak", "source": "Doorbraak", "category": "Kritisch", "type": "read", "url": "https://www.doorbraak.eu/feed/"},
    {"name": "NieuwRechts", "source": "NieuwRechts", "category": "Kritisch", "type": "read", "url": "https://nieuwrechts.nl/rss"},
    {"name": "Tweakers", "source": "Tweakers", "category": "Tech", "type": "read", "url": "https://feeds.feedburner.com/tweakers/mixed"},
    # Kijken — Onafhankelijke video's
    {"name": "Blckbx Video", "source": "Blckbx", "category": "Onafhankelijk", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCf4SA-3i1MCLPmNjtNHcm1Q"},
    {"name": "De Nieuwe Wereld Video", "source": "De Nieuwe Wereld", "category": "Onafhankelijk", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC2LdCiAsuXTM5KxqScV_V8g"},
    {"name": "Café Weltschmerz Video", "source": "Café Weltschmerz", "category": "Onafhankelijk", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UClK9f1anqhuSaqDN5YE-wfw"},
    {"name": "Follow the Money Video", "source": "Follow the Money", "category": "Onafhankelijk", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCKG_iuuTgvIFfjkVaKVtnBA"},
    {"name": "NieuwRechts Video", "source": "NieuwRechts", "category": "Kritisch", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCTnnLhVZjFavrqjDFV8wlxQ"},
    {"name": "Peter Vroon Video", "source": "Peter Vroon", "category": "Peter Vroon", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCvQyJWhwgdnKs30pndTcu3Q"},
    # Gospel — Het werk van Jezus, blijheid, aanbidding & events (geen zware dogmatiek)
    {"name": "Revive.nl", "source": "Revive.nl", "category": "Gospel", "type": "read", "url": "https://revive.nl/feed/"},
    {"name": "Opwekking.nl", "source": "Opwekking", "category": "Gospel", "type": "read", "url": "https://www.opwekking.nl/feed/"},
    {"name": "GodReports", "source": "GodReports", "category": "Gospel", "type": "read", "url": "https://www.godreports.com/feed/"},
    {"name": "Stichting Opwekking Video", "source": "Opwekking", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCJ2tGbAwtpiGscJnR76Vzew"},
    {"name": "Sela Video", "source": "Sela", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCQWpLVKMoxA0b044ChyzWjA"},
    {"name": "Hillsong Worship Video", "source": "Hillsong Worship", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UC4q12NoPNySbVqwpw4iO5Vg"},
    {"name": "Elevation Worship Video", "source": "Elevation Worship", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCSf-NCzjwcnXErUBW_qeFvA"},
    {"name": "Bethel Music Video", "source": "Bethel Music", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCbertc-gMbkkHuSmg0qwnxw"},
    {"name": "UPPERROOM Video", "source": "UPPERROOM", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCCrxpO3RnaL-RbPbmB3TQCw"},
    {"name": "Gateway Worship Video", "source": "Gateway Worship", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCeu-nBG7189QmZmiVVE1oUg"},
    {"name": "Planetshakers Video", "source": "Planetshakers", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCRcWIx4SUqOjlufR6U0-SEA"},
    {"name": "Doorbrekers Video", "source": "Doorbrekers", "category": "Gospel", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCKgVLBL-Uy7XPco90QNw9JA"},
    {"name": "Revive Podcast", "source": "Revive.nl", "category": "Gospel", "type": "listen", "url": "https://anchor.fm/s/4992194c/podcast/rss"},
    {"name": "Brandstof Podcast", "source": "Groot Nieuws Radio", "category": "Gospel", "type": "listen", "url": "https://www.omnycontent.com/d/playlist/23720574-0158-4c60-a7b3-ae6e012652c4/37b50c95-eed9-4197-bd06-b1f600f28b13/3b923064-068b-4486-9180-b1f600f34368/podcast.rss"},
    {"name": "Mozaiek0318 Podcast", "source": "Mozaiek", "category": "Gospel", "type": "listen", "url": "https://0318.mozaiek.nl/podcast.xml"},
    {"name": "Bethel Church Podcast", "source": "Bethel Church", "category": "Gospel", "type": "listen", "url": "https://podcasts.subsplash.com/bz85zjc/podcast.rss"},
    {"name": "Doorbrekers Podcast", "source": "Doorbrekers", "category": "Gospel", "type": "listen", "url": "https://feeds.feedburner.com/doorbrekers-podcast"},
    {"name": "Planetshakers Podcast", "source": "Planetshakers", "category": "Gospel", "type": "listen", "url": "https://feed.podbean.com/podcast.planetshakers.com/feed.xml"},
    # Horen — Onafhankelijke podcasts
    {"name": "De Nieuwe Wereld Podcast", "source": "De Nieuwe Wereld", "category": "Onafhankelijk", "type": "listen", "url": "https://anchor.fm/s/8746c30/podcast/rss"},
    {"name": "Wynia's Week Podcast", "source": "Wynia's Week", "category": "Onafhankelijk", "type": "listen", "url": "https://feeds.soundcloud.com/users/soundcloud:users:1086140401/sounds.rss"},
    {"name": "Follow the Money Podcast", "source": "Follow the Money", "category": "Onafhankelijk", "type": "listen", "url": "https://feeds.simplecast.com/52mmXcF3"},
    {"name": "Het Geldspoor (FTM)", "source": "Follow the Money", "category": "Onafhankelijk", "type": "listen", "url": "https://feeds.simplecast.com/xOuMqBIt"},
    {"name": "Blckbx Podcast", "source": "Blckbx", "category": "Onafhankelijk", "type": "listen", "url": "https://rss.buzzsprout.com/2057208.rss"},
    {"name": "De Andere Krant Podcast", "source": "De Andere Krant", "category": "Onafhankelijk", "type": "listen", "url": "https://media.rss.com/deanderekrant/feed.xml"},
    # Engels — Kritisch & onafhankelijk (Lezen)
    {"name": "ProPublica", "source": "ProPublica", "category": "Kritisch Engels", "type": "read", "url": "https://www.propublica.org/feeds/propublica/main"},
    {"name": "UnHerd", "source": "UnHerd", "category": "Kritisch Engels", "type": "read", "url": "https://unherd.com/feed/"},
    {"name": "The Free Press", "source": "The Free Press", "category": "Kritisch Engels", "type": "read", "url": "https://www.thefp.com/feed"},
    {"name": "Reclaim The Net", "source": "Reclaim The Net", "category": "Kritisch Engels", "type": "read", "url": "https://reclaimthenet.org/feed/"},
    {"name": "404 Media", "source": "404 Media", "category": "Kritisch Engels", "type": "read", "url": "https://www.404media.co/rss/"},
    {"name": "Antiwar.com", "source": "Antiwar.com", "category": "Kritisch Engels", "type": "read", "url": "https://original.antiwar.com/feed/"},
    {"name": "ZeroHedge", "source": "ZeroHedge", "category": "Kritisch Engels", "type": "read", "url": "https://feeds.feedburner.com/zerohedge/feed"},
    # Engels — Kritisch & onafhankelijk (Kijken)
    {"name": "UnHerd Video", "source": "UnHerd", "category": "Kritisch Engels", "type": "watch", "url": "https://www.youtube.com/feeds/videos.xml?channel_id=UCMxiv15iK_MFayY_3fU9loQ"},
    # Engels — Kritisch & onafhankelijk (Horen)
    {"name": "UnHerd Podcast", "source": "UnHerd", "category": "Kritisch Engels", "type": "listen", "url": "https://feeds.acast.com/public/shows/5fad6d24bc034454b53fe011"},
    {"name": "Honestly with Bari Weiss", "source": "The Free Press", "category": "Kritisch Engels", "type": "listen", "url": "https://feeds.megaphone.fm/RSV2347142881"},
]

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "media": "http://search.yahoo.com/mrss/",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "itunes": "http://www.itunes.com/dtds/podcast-1.0.dtd",
    "content": "http://purl.org/rss/1.0/modules/content/",
}

TAG_RE = re.compile(r"<[^>]+>")
BLOCK_TAG_RE = re.compile(r"</(?:p|div|li|h[1-6]|blockquote)>|<br\s*/?>", re.IGNORECASE)
IMG_RE = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.IGNORECASE)
WHITESPACE_RE = re.compile(r"\s+")

_cache_lock = threading.Lock()
_cache = {
    "items": [],
    "last_updated": 0.0,
    "sources_status": [],
}


def clean_html(raw: str, max_len: int = 280) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = TAG_RE.sub(" ", text)
    text = WHITESPACE_RE.sub(" ", text).strip()
    if len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def clean_article_text(raw: str, max_len: int = 40000) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = BLOCK_TAG_RE.sub("\n\n", text)
    text = TAG_RE.sub(" ", text)
    paragraphs = [WHITESPACE_RE.sub(" ", p).strip() for p in text.split("\n\n")]
    joined = "\n\n".join(p for p in paragraphs if p)
    if len(joined) > max_len:
        joined = joined[: max_len - 1].rstrip() + "…"
    return joined


ALLOWED_TAGS = {
    "p", "br", "h2", "h3", "h4", "blockquote", "ul", "ol", "li",
    "strong", "b", "em", "i", "figure", "figcaption", "a",
    "img", "video", "source", "iframe", "picture",
}
VOID_TAGS = {"br", "img", "source"}
SKIP_SUBTREE_TAGS = {"script", "style", "noscript", "svg", "form", "button", "nav", "header", "footer", "aside"}
ALLOWED_IFRAME_HOSTS = (
    "youtube.com", "www.youtube.com", "www.youtube-nocookie.com", "youtu.be",
    "player.vimeo.com", "vimeo.com", "rumble.com", "open.spotify.com",
)


class ArticleHTMLSanitizer(HTMLParser):
    def __init__(self, base_url: str = ""):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.parts = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs):
        tag = tag.lower()
        if tag in SKIP_SUBTREE_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth > 0 or tag not in ALLOWED_TAGS:
            return

        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if tag == "img":
            src = attr_map.get("data-src") or attr_map.get("data-lazy-src") or attr_map.get("src") or ""
            if not src or src.startswith("data:image/gif") or "1x1" in src:
                return
            src = urljoin(self.base_url, src)
            alt = html.escape(attr_map.get("alt", ""), quote=True)
            self.parts.append(f'<img src="{html.escape(src, quote=True)}" alt="{alt}" loading="lazy">')
            return
        if tag == "iframe":
            src = attr_map.get("src") or attr_map.get("data-src") or ""
            host = urlparse(src).netloc.lower()
            if not src or not any(host == h or host.endswith("." + h) for h in ALLOWED_IFRAME_HOSTS):
                return
            src = urljoin(self.base_url, src)
            self.parts.append(
                f'<iframe src="{html.escape(src, quote=True)}" loading="lazy" allowfullscreen frameborder="0">'
            )
            return
        if tag == "video":
            src = attr_map.get("src") or ""
            poster = attr_map.get("poster") or ""
            attrs_out = ['controls', 'playsinline', 'preload="metadata"']
            if src:
                attrs_out.append(f'src="{html.escape(urljoin(self.base_url, src), quote=True)}"')
            if poster:
                attrs_out.append(f'poster="{html.escape(urljoin(self.base_url, poster), quote=True)}"')
            self.parts.append(f"<video {' '.join(attrs_out)}>")
            return
        if tag == "source":
            src = attr_map.get("src") or ""
            if not src:
                return
            typ = html.escape(attr_map.get("type", ""), quote=True)
            type_attr = f' type="{typ}"' if typ else ""
            self.parts.append(f'<source src="{html.escape(urljoin(self.base_url, src), quote=True)}"{type_attr}>')
            return
        if tag == "a":
            href = attr_map.get("href") or ""
            if href.startswith(("http://", "https://", "/")):
                href = urljoin(self.base_url, href)
                self.parts.append(f'<a href="{html.escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">')
                return
            self.parts.append("<span>")
            return
        self.parts.append(f"<{tag}>")

    def handle_endtag(self, tag: str):
        tag = tag.lower()
        if tag in SKIP_SUBTREE_TAGS:
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return
        if self.skip_depth > 0 or tag not in ALLOWED_TAGS or tag in VOID_TAGS:
            return
        self.parts.append(f"</{tag}>")

    def handle_data(self, data: str):
        if self.skip_depth == 0:
            self.parts.append(html.escape(data))


def sanitize_article_html(raw_html: str, base_url: str = "", max_len: int = 50000) -> str:
    if not raw_html:
        return ""
    parser = ArticleHTMLSanitizer(base_url=base_url)
    try:
        parser.feed(raw_html)
        parser.close()
    except Exception:
        return ""
    out = "".join(parser.parts).strip()
    if len(out) > max_len:
        out = out[:max_len]
    return out


ARTICLE_BLOCK_RE = re.compile(r"<article\b[^>]*>(.*?)</article>", re.IGNORECASE | re.DOTALL)
MAIN_BLOCK_RE = re.compile(r"<main\b[^>]*>(.*?)</main>", re.IGNORECASE | re.DOTALL)


def enrich_article_from_page(item: dict) -> None:
    """Haalt volledige artikel-HTML (inclusief foto's en video's) op als de RSS-feed alleen een samenvatting bevat."""
    url = item.get("link", "")
    if not url or not url.startswith(("http://", "https://")):
        return
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            page_html = resp.read().decode("utf-8", errors="ignore")
        m = ARTICLE_BLOCK_RE.search(page_html) or MAIN_BLOCK_RE.search(page_html)
        if not m:
            return
        extracted_html = sanitize_article_html(m.group(1), base_url=url)
        extracted_text = clean_article_text(extracted_html)
        if len(extracted_text) > len(item.get("fullText", "")):
            item["fullHtml"] = extracted_html
            item["fullText"] = extracted_text
    except Exception:
        return


def parse_timestamp(date_str: str) -> float:
    if not date_str:
        return 0.0
    date_str = date_str.strip()
    try:
        dt = parsedate_to_datetime(date_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        pass
    try:
        iso = date_str.replace("Z", "+00:00")
        dt = datetime.fromisoformat(iso)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.timestamp()
    except Exception:
        return 0.0


def fetch_single_feed(feed_cfg: dict) -> tuple[list[dict], dict]:
    headers = {"User-Agent": "NederlandsOpenbaarNieuws/1.0"}
    items = []
    status = {"name": feed_cfg["name"], "source": feed_cfg["source"], "type": feed_cfg["type"], "ok": False, "count": 0}
    try:
        req = urllib.request.Request(feed_cfg["url"], headers=headers)
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = resp.read().lstrip()
        root = ET.fromstring(data)

        channel_image = ""
        ch_img_el = root.find("./channel/image/url") or root.find("./channel/itunes:image", NS)
        if ch_img_el is not None:
            channel_image = ch_img_el.attrib.get("href") or (ch_img_el.text or "").strip()

        atom_entries = root.findall(".//atom:entry", NS)
        rss_items = root.findall(".//item")

        if atom_entries:
            for entry in atom_entries[:MAX_ITEMS_PER_FEED]:
                title = clean_html(entry.findtext("atom:title", "", NS), 200)
                link_el = entry.find("atom:link[@rel='alternate']", NS) or entry.find("atom:link", NS)
                link = link_el.attrib.get("href", "") if link_el is not None else ""
                pub_str = entry.findtext("atom:published", "", NS) or entry.findtext("atom:updated", "", NS)
                ts = parse_timestamp(pub_str)
                video_id = entry.findtext("yt:videoId", "", NS)
                media_group = entry.find("media:group", NS)
                desc_raw = ""
                thumb = ""
                if media_group is not None:
                    desc_raw = media_group.findtext("media:description", "", NS)
                    thumb_el = media_group.find("media:thumbnail", NS)
                    if thumb_el is not None:
                        thumb = thumb_el.attrib.get("url", "")
                if not thumb and video_id:
                    thumb = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
                items.append({
                    "id": video_id or link or title,
                    "title": title,
                    "description": clean_html(desc_raw, 240),
                    "link": link,
                    "source": feed_cfg["source"],
                    "feedName": feed_cfg["name"],
                    "category": feed_cfg["category"],
                    "type": feed_cfg["type"],
                    "timestamp": ts,
                    "publishedAt": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else "",
                    "image": thumb,
                    "audioUrl": "",
                    "videoId": video_id,
                    "embedUrl": f"https://www.youtube.com/embed/{video_id}?autoplay=1" if video_id else "",
                })
        else:
            for item in rss_items[:MAX_ITEMS_PER_FEED]:
                title = clean_html(item.findtext("title", ""), 200)
                link = (item.findtext("link", "") or "").strip()
                desc_raw = item.findtext("description", "") or ""
                content_raw = item.findtext("content:encoded", "", NS) or desc_raw
                pub_str = item.findtext("pubDate", "") or item.findtext("{http://purl.org/dc/elements/1.1/}date", "")
                ts = parse_timestamp(pub_str)

                image = ""
                audio_url = ""
                enclosure = item.find("enclosure")
                if enclosure is not None:
                    enc_url = enclosure.attrib.get("url", "")
                    enc_type = enclosure.attrib.get("type", "").lower()
                    if enc_type.startswith("audio/"):
                        audio_url = enc_url
                    elif enc_type.startswith("image/"):
                        image = enc_url

                if not image:
                    m_thumb = item.find("media:thumbnail", NS) or item.find("media:content", NS)
                    if m_thumb is not None:
                        image = m_thumb.attrib.get("url", "")
                if not image:
                    it_img = item.find("itunes:image", NS)
                    if it_img is not None:
                        image = it_img.attrib.get("href", "")
                if not image and desc_raw:
                    img_match = IMG_RE.search(desc_raw)
                    if img_match:
                        image = img_match.group(1)
                if not image:
                    image = channel_image

                item_type = feed_cfg["type"]
                if audio_url and item_type != "listen":
                    item_type = "listen"

                items.append({
                    "id": link or audio_url or title,
                    "title": title,
                    "description": clean_html(desc_raw, 260),
                    "fullText": clean_article_text(content_raw),
                    "fullHtml": sanitize_article_html(content_raw, base_url=link),
                    "link": link or audio_url,
                    "source": feed_cfg["source"],
                    "feedName": feed_cfg["name"],
                    "category": feed_cfg["category"],
                    "type": item_type,
                    "timestamp": ts,
                    "publishedAt": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else "",
                    "image": image,
                    "audioUrl": audio_url,
                    "videoId": "",
                    "embedUrl": "",
                })

        status["ok"] = True
        status["count"] = len(items)
    except Exception as exc:
        status["error"] = str(exc)

    return items, status


def fetch_all_youtube_channel_videos(handle: str, source: str, category: str, rss_items: list[dict]) -> list[dict]:
    """Haal alle video's van een YouTube-kanaal op via de /videos tab + paginatie."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8",
        "Cookie": "CONSENT=YES+cb.20210328-17-p0.nl+FX+999",
    }
    rss_by_id = {x["videoId"]: x for x in rss_items if x.get("videoId")}
    oldest_rss_ts = min((x["timestamp"] for x in rss_items if x.get("timestamp")), default=time.time())

    def extract(obj, vids, conts):
        if isinstance(obj, dict):
            if "lockupViewModel" in obj:
                lvm = obj["lockupViewModel"]
                vid = lvm.get("contentId", "")
                meta = lvm.get("metadata", {}).get("lockupMetadataViewModel", {})
                title = meta.get("title", {}).get("content", "")
                rows = meta.get("metadata", {}).get("contentMetadataViewModel", {}).get("metadataRows", [])
                extra_parts = []
                for row in rows:
                    for part in row.get("metadataParts", []):
                        txt = part.get("text", {}).get("content", "")
                        if txt:
                            extra_parts.append(txt)
                if vid and title:
                    vids.append((vid, title, " · ".join(extra_parts)))
            elif "continuationItemRenderer" in obj:
                tok = obj["continuationItemRenderer"].get("continuationEndpoint", {}).get("continuationCommand", {}).get("token")
                if tok:
                    conts.append(tok)
            for v in obj.values():
                extract(v, vids, conts)
        elif isinstance(obj, list):
            for i in obj:
                extract(i, vids, conts)

    try:
        url = f"https://www.youtube.com/{handle}/videos"
        html_text = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=10).read().decode("utf-8", "ignore")
        m_data = re.search(r"var ytInitialData = (\{.*?\});</script>", html_text)
        m_key = re.search(r'"INNERTUBE_API_KEY":"([^"]+)"', html_text)
        m_ver = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', html_text)
        if not (m_data and m_key and m_ver):
            return []
        data = json.loads(m_data.group(1))
        api_key = m_key.group(1)
        client_ver = m_ver.group(1)

        raw_vids, conts = [], []
        extract(data, raw_vids, conts)
        page = 1
        while conts and page < 60:
            page += 1
            tok = conts[0]
            conts = []
            payload = json.dumps({
                "context": {"client": {"clientName": "WEB", "clientVersion": client_ver}},
                "continuation": tok,
            }).encode("utf-8")
            req = urllib.request.Request(
                f"https://www.youtube.com/youtubei/v1/browse?key={api_key}",
                data=payload,
                headers={**headers, "Content-Type": "application/json"},
            )
            resp = json.loads(urllib.request.urlopen(req, timeout=10).read())
            prev = len(raw_vids)
            extract(resp, raw_vids, conts)
            if len(raw_vids) == prev:
                break

        seen_ids = set()
        results = []
        for idx, (vid, title, extra) in enumerate(raw_vids):
            if vid in seen_ids:
                continue
            seen_ids.add(vid)
            if vid in rss_by_id:
                results.append(rss_by_id[vid])
                continue
            ts = oldest_rss_ts - ((idx + 1) * 86400)
            results.append({
                "id": vid,
                "title": clean_html(title, 200),
                "description": clean_html(extra, 240) if extra else f"Video van {source}",
                "link": f"https://www.youtube.com/watch?v={vid}",
                "source": source,
                "feedName": f"{source} Video",
                "category": category,
                "type": "watch",
                "timestamp": ts,
                "publishedAt": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
                "image": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                "audioUrl": "",
                "videoId": vid,
                "embedUrl": f"https://www.youtube.com/embed/{vid}?autoplay=1",
            })
        return results
    except Exception:
        return []


def fetch_bluescafe_peter_vroon_videos() -> list[dict]:
    """Haal alleen Bluescafé Apeldoorn-video's op die door Peter Vroon zijn gefilmd."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "nl-NL,nl;q=0.9,en;q=0.8",
        "Cookie": "CONSENT=YES+cb.20210328-17-p0.nl+FX+999",
    }
    queries = ["Peter%20Vroon", "vroonphotomotion", "petervroon.nl", "PVroon"]
    include_terms = ("peter vroon", "vroonphotomotion", "petervroon", "pvroon")
    exclude_terms = ("william lindner", "tv gelderland", "radio gelderland", "feat peter vroon", "aankondiging peter vroon", "welkoms woord peter vroon")
    seen_ids = set()
    results = []
    base_ts = time.time()

    def parse_search(obj, found):
        if isinstance(obj, dict):
            if "videoRenderer" in obj:
                vr = obj["videoRenderer"]
                vid = vr.get("videoId", "")
                title = "".join(r.get("text", "") for r in vr.get("title", {}).get("runs", []))
                snip = "".join(r.get("text", "") for r in vr.get("descriptionSnippet", {}).get("runs", []))
                pub = vr.get("publishedTimeText", {}).get("simpleText", "")
                if vid and title:
                    found.append((vid, title, snip, pub))
            for v in obj.values():
                parse_search(v, found)
        elif isinstance(obj, list):
            for i in obj:
                parse_search(i, found)

    for q in queries:
        try:
            url = f"https://www.youtube.com/@bluescafeapeldoorn/search?query={q}"
            html_text = urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=10).read().decode("utf-8", "ignore")
            m_data = re.search(r"var ytInitialData = (\{.*?\});</script>", html_text)
            if not m_data:
                continue
            data = json.loads(m_data.group(1))
            found = []
            parse_search(data, found)
            for vid, title, snip, pub in found:
                if vid in seen_ids:
                    continue
                combined_l = f"{title} {snip}".lower()
                if not any(good in combined_l for good in include_terms):
                    continue
                if any(bad in combined_l for bad in exclude_terms):
                    continue
                seen_ids.add(vid)
                idx = len(results)
                ts = base_ts - ((idx + 1) * 86400)
                desc_parts = [p for p in (pub, snip) if p]
                results.append({
                    "id": vid,
                    "title": clean_html(title, 200),
                    "description": clean_html(" · ".join(desc_parts), 240) if desc_parts else "Gefilmd door Peter Vroon @ Bluescafé Apeldoorn",
                    "link": f"https://www.youtube.com/watch?v={vid}",
                    "source": "Bluescafé Apeldoorn",
                    "feedName": "Bluescafé Apeldoorn (Peter Vroon)",
                    "category": "Peter Vroon",
                    "type": "watch",
                    "timestamp": ts,
                    "publishedAt": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
                    "image": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
                    "audioUrl": "",
                    "videoId": vid,
                    "embedUrl": f"https://www.youtube.com/embed/{vid}?autoplay=1",
                })
        except Exception:
            continue

    return results


def load_manual_facebook_videos(page_name: str = "petervroonphoto") -> list[dict]:
    """Laadt optioneel handmatig toegevoegde Facebook-videolinks uit facebook_videos.json."""
    from urllib.parse import quote
    json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "facebook_videos.json")
    if not os.path.exists(json_path):
        return []
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            entries = json.load(f)
    except Exception:
        return []

    results = []
    base_ts = time.time()
    for idx, entry in enumerate(entries):
        if isinstance(entry, str):
            url = entry.strip()
            title = f"Facebook video ({page_name})"
            desc = f"Facebook-video van {page_name}"
        elif isinstance(entry, dict):
            url = (entry.get("url") or "").strip()
            title = clean_html(entry.get("title") or f"Facebook video ({page_name})", 200)
            desc = clean_html(entry.get("description") or f"Facebook-video van {page_name}", 240)
        else:
            continue
        if not url:
            continue
        ts = base_ts - ((idx + 1) * 3600)
        embed_url = f"https://www.facebook.com/plugins/video.php?href={quote(url, safe='')}&show_text=false&autoplay=1"
        results.append({
            "id": f"fb-manual-{idx}-{hash(url)}",
            "title": title,
            "description": desc,
            "link": url,
            "source": "Peter Vroon",
            "feedName": f"Facebook ({page_name})",
            "category": "Peter Vroon",
            "type": "watch",
            "timestamp": ts,
            "publishedAt": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat(),
            "image": "",
            "audioUrl": "",
            "videoId": "",
            "embedUrl": embed_url,
        })
    return results


def fetch_facebook_page_videos(page_name: str = "petervroonphoto", source: str = "Peter Vroon", category: str = "Peter Vroon") -> list[dict]:
    """Haalt video's op van een Facebook-pagina via de officiële Meta Graph API (vereist META_PAGE_TOKEN)."""
    token = os.environ.get("META_PAGE_TOKEN", "").strip()
    if not token:
        return []

    from urllib.parse import quote
    fields = "id,title,description,permalink_url,created_time,picture,source"
    url = f"https://graph.facebook.com/v19.0/{quote(page_name)}/videos?fields={fields}&limit=50&access_token={quote(token)}"
    results = []
    seen_ids = set()
    pages = 0

    while url and pages < 5:
        pages += 1
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "PeterVroonNieuws/1.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception:
            break

        for v in data.get("data", []):
            vid = str(v.get("id", ""))
            if not vid or vid in seen_ids:
                continue
            seen_ids.add(vid)
            permalink = v.get("permalink_url") or f"https://www.facebook.com/{page_name}/videos/{vid}/"
            if permalink.startswith("/"):
                permalink = "https://www.facebook.com" + permalink
            title = clean_html(v.get("title") or v.get("description") or f"Facebook video ({vid})", 200)
            desc = clean_html(v.get("description") or f"Facebook-video van {page_name}", 240)
            ts = parse_timestamp(v.get("created_time", ""))
            embed_url = f"https://www.facebook.com/plugins/video.php?href={quote(permalink, safe='')}&show_text=false&autoplay=1"
            results.append({
                "id": f"fb-{vid}",
                "title": title,
                "description": desc,
                "link": permalink,
                "source": source,
                "feedName": f"Facebook ({page_name})",
                "category": category,
                "type": "watch",
                "timestamp": ts,
                "publishedAt": datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else "",
                "image": v.get("picture", ""),
                "audioUrl": "",
                "videoId": "",
                "videoUrl": v.get("source", ""),
                "embedUrl": embed_url,
            })

        url = data.get("paging", {}).get("next", "")

    return results


GOSPEL_EXCLUDE = (
    "dogma", "dogmatiek", "ketterij", "schandaal", "misbruik", "kerkscheuring",
    "synode", "rechtbank", "aangifte", "veroordeeld", "controverse", "boete",
    "straf", "oorlog", "politiek debat", "verkiezing", "scandal", "abuse",
    "heresy", "lawsuit", "indicted", "arrested",
)
GOSPEL_POSITIVE = (
    "jezus", "jesus", "christus", "christ", "god", "heer", "lord", "heilige geest",
    "holy spirit", "aanbidding", "worship", "praise", "lofprijs", "blij", "blijheid",
    "joy", "vreugde", "opwekking", "revival", "evangelie", "gospel", "getuigenis",
    "testimony", "genezing", "healing", "wonder", "miracle", "gebed", "prayer",
    "conferentie", "event", "concert", "festival", "geloof", "faith", "genade",
    "grace", "liefde", "love", "doop", "baptism", "pinkster", "kerst", "pasen",
)


BLOCKED_PATTERNS = (
    "free palestine", "pro-palestin", "pro palestin", "from the river to the sea",
    "intifada", "gaza genocide", "genocide in gaza", "stop arming israel",
    "boycott israel", "apartheid israel", "palestinian resistance",
    "hamas", "hezbollah", "islam is peace", "ramadan mubarak", "eid mubarak",
    "allahu akbar", "subhanallah", "alhamdulillah", "mashallah",
)


def is_blocked_content(item: dict) -> bool:
    """Filter pro-Palestina, Hamas en islam-verheerlijkende berichten uit."""
    text = f"{item.get('title', '')} {item.get('description', '')}".lower()
    return any(p in text for p in BLOCKED_PATTERNS)


def is_joyful_gospel_item(item: dict) -> bool:
    """Filter Gospel-items op blijheid, het werk van Jezus, aanbidding & events (geen zware dogmatiek)."""
    text = f"{item.get('title', '')} {item.get('description', '')}".lower()
    if any(bad in text for bad in GOSPEL_EXCLUDE):
        return False
    if item.get("type") == "watch":
        return True
    return any(good in text for good in GOSPEL_POSITIVE)


def refresh_cache(force: bool = False) -> tuple[list[dict], list[dict], float]:
    now = time.time()
    with _cache_lock:
        if not force and _cache["items"] and (now - _cache["last_updated"] < CACHE_TTL_SECONDS):
            return _cache["items"], _cache["sources_status"], _cache["last_updated"]

    all_items = []
    statuses = []
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(fetch_single_feed, cfg) for cfg in FEEDS]
        for fut in as_completed(futures):
            items, status = fut.result()
            all_items.extend(items)
            statuses.append(status)

    pv_rss = [x for x in all_items if x["source"] == "Peter Vroon"]
    pv_all = fetch_all_youtube_channel_videos("@petervroon", "Peter Vroon", "Peter Vroon", pv_rss)
    if pv_all:
        all_items.extend(pv_all)
        for s in statuses:
            if s["source"] == "Peter Vroon":
                s["count"] = len(pv_all)

    bc_peter = fetch_bluescafe_peter_vroon_videos()
    if bc_peter:
        all_items.extend(bc_peter)
        statuses.append({"name": "Bluescafé Apeldoorn (Peter Vroon)", "source": "Bluescafé Apeldoorn", "type": "watch", "ok": True, "count": len(bc_peter)})

    fb_peter = fetch_facebook_page_videos("petervroonphoto", "Peter Vroon", "Peter Vroon")
    if fb_peter:
        all_items.extend(fb_peter)
        statuses.append({"name": "Facebook (petervroonphoto)", "source": "Peter Vroon", "type": "watch", "ok": True, "count": len(fb_peter)})

    fb_manual = load_manual_facebook_videos("petervroonphoto")
    if fb_manual:
        all_items.extend(fb_manual)
        statuses.append({"name": "Facebook Handmatig (petervroonphoto)", "source": "Peter Vroon", "type": "watch", "ok": True, "count": len(fb_manual)})

    seen = set()
    deduped = []
    all_items.sort(key=lambda x: x["timestamp"], reverse=True)
    for item in all_items:
        if is_blocked_content(item):
            continue
        if item.get("category") == "Gospel" and not is_joyful_gospel_item(item):
            continue
        key = (item["type"], item["title"].lower())
        if key in seen or not item["title"]:
            continue
        seen.add(key)
        deduped.append(item)

    to_enrich = [
        item for item in deduped
        if item["type"] == "read" and len(item.get("fullText", "")) < 600
    ][:120]
    if to_enrich:
        with ThreadPoolExecutor(max_workers=16) as pool:
            list(pool.map(enrich_article_from_page, to_enrich))

    updated_at = time.time()
    with _cache_lock:
        _cache["items"] = deduped
        _cache["sources_status"] = statuses
        _cache["last_updated"] = updated_at
        return _cache["items"], _cache["sources_status"], _cache["last_updated"]


def filter_and_rank(items: list[dict], query: str, media_type: str, source: str) -> tuple[list[dict], dict]:
    q = query.strip().lower()
    terms = [t for t in q.split() if t]

    matched_for_counts = []
    for item in items:
        if source and source != "all" and item["source"].lower() != source.lower():
            continue
        if terms:
            title_l = item["title"].lower()
            desc_l = item["description"].lower()
            src_l = item["source"].lower()
            cat_l = item["category"].lower()
            haystack = f"{title_l} {desc_l} {src_l} {cat_l}"
            if not all(term in haystack for term in terms):
                continue
            score = 0
            if q in title_l:
                score += 10
            for term in terms:
                if term in title_l:
                    score += 4
                elif term in desc_l:
                    score += 1
            scored_item = dict(item)
            scored_item["_score"] = score
            matched_for_counts.append(scored_item)
        else:
            matched_for_counts.append(item)

    counts = {
        "all": len(matched_for_counts),
        "read": sum(1 for x in matched_for_counts if x["type"] == "read"),
        "watch": sum(1 for x in matched_for_counts if x["type"] == "watch"),
        "listen": sum(1 for x in matched_for_counts if x["type"] == "listen"),
    }

    if media_type and media_type != "all":
        filtered = [x for x in matched_for_counts if x["type"] == media_type]
    else:
        filtered = matched_for_counts

    if terms:
        filtered.sort(key=lambda x: (x.get("_score", 0), x["timestamp"]), reverse=True)
    else:
        filtered.sort(key=lambda x: x["timestamp"], reverse=True)

    return filtered, counts


class NewsHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/news":
            self.handle_news(parse_qs(parsed.query))
            return
        if parsed.path == "/api/sources":
            self.handle_sources()
            return
        if parsed.path == "/api/health":
            self.send_json({"status": "ok"})
            return
        if parsed.path == "/":
            self.path = "/index.html"
        return super().do_GET()

    def handle_news(self, params: dict):
        query = params.get("q", [""])[0]
        media_type = params.get("type", ["all"])[0]
        source = params.get("source", ["all"])[0]
        force = params.get("refresh", ["0"])[0] == "1"
        limit = min(int(params.get("limit", ["120"])[0] or 120), 300)

        items, _, last_updated = refresh_cache(force=force)
        filtered, counts = filter_and_rank(items, query, media_type, source)
        sources = sorted({item["source"] for item in items})

        self.send_json({
            "query": query,
            "type": media_type,
            "source": source,
            "counts": counts,
            "sources": sources,
            "lastUpdated": datetime.fromtimestamp(last_updated, tz=timezone.utc).isoformat(),
            "items": filtered[:limit],
        })

    def handle_sources(self):
        _, statuses, last_updated = refresh_cache(force=False)
        self.send_json({
            "lastUpdated": datetime.fromtimestamp(last_updated, tz=timezone.utc).isoformat(),
            "sources": statuses,
        })

    def send_json(self, payload: dict, status: int = 200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Keep logs concise
        pass


if __name__ == "__main__":
    os.makedirs(STATIC_DIR, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), NewsHandler)
    print(f"Nederlands Openbaar Nieuws draait op http://127.0.0.1:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.shutdown()
