#!/usr/bin/env python3
"""
ShodhRadar daily collector.

Visits every official recruitment / admission page listed in sources.json,
picks out links that look like research vacancies (JRF, SRF, Project Associate,
RA, Postdoc, PhD admission, ...), and merges them into data/jobs.json.

Runs automatically every day through GitHub Actions (.github/workflows/update.yml).
You can also run it on your own computer:  python scraper/scrape.py
"""
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import warnings
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse
from xml.sax.saxutils import escape

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SOURCES_FILE = ROOT / "scraper" / "sources.json"
JOBS_FILE = ROOT / "data" / "jobs.json"
STATUS_FILE = ROOT / "data" / "status.json"
FEED_FILE = ROOT / "feed.xml"
SITEMAP_FILE = ROOT / "sitemap.xml"

# ---- Settings you may change ------------------------------------------------
SITE_URL = os.environ.get("SITE_URL", "https://YOUR-GITHUB-USERNAME.github.io/shodhradar")
KEEP_DAYS = 45            # drop listings first seen more than this many days ago...
KEEP_IF_DEADLINE = True   # ...unless their last date is still in the future
MAX_PER_SOURCE = 60       # safety cap per page
TELEGRAM_MAX_POSTS = 25   # max new posts sent to Telegram per run
# Many Indian government sites have broken SSL certificate chains. These are
# public notice pages and nothing is sent to them, so we retry without
# certificate checking only for reading. Set to False to be strict.
ALLOW_INSECURE_READ_FALLBACK = True
# -----------------------------------------------------------------------------

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ShodhRadarBot/1.0; research vacancy aggregator; +"
    + SITE_URL + ")",
    "Accept-Language": "en-IN,en;q=0.9",
}

CATEGORY_RULES = [
    ("PhD Admission", r"ph\.?\s?d\.?\s*(admission|programme|program|entrance|interview|selection|position|student|studentship|candidate|scholarship|fellowship|opportunit)|studentship|(?<!post)(?<!post-)(?<!post )doctoral\s+(candidate|researcher|student|position)|\bdtp\b|\bcdt\b|admission\s+(to|for|into)\s+(the\s+)?ph\.?\s?d|doctoral\s+(programme|program|admission)|research\s+scholar\s+admission|integrated\s+ph\.?d"),
    ("Postdoc", r"post[\s-]?doc|post[\s-]?doctoral|research\s+associateship|\bdbt-?ra\b|\bcsir-?ra\b|\bn-?pdf\b|research\s+associate\s*\(?\s*post"),
    ("Research Associate", r"research\s+associate|\bra[\s-]?(i{1,3}|[123])\b|project\s+research\s+scientist|project\s+scientist|research\s+scientist"),
    ("JRF / SRF", r"\bjrf\b|\bsrf\b|junior\s+research\s+fellow|senior\s+research\s+fellow|research\s+fellow"),
    ("Project Staff", r"project\s+(associate|assistant|fellow|engineer|technical|staff|position|positions|manager|coordinator|executive)|\bpa[\s-]?(i{1,2}|[12])\b|young\s+professional|\byp[\s-]?(i{1,2}|[12])\b|field\s+assistant|research\s+assistant|lab(oratory)?\s+assistant|project\s+vacanc|temporary\s+position|contractual\s+position"),
]
RELEVANT = re.compile("|".join(r for _, r in CATEGORY_RULES), re.I)
EXCLUDE = re.compile(
    r"\btender|quotation|\bbid\b|auction|e-?procurement|rate\s+contract|purchase|"
    r"supply\s+of|annual\s+maintenance|\bamc\b|hostel\s+allot|fee\s+structure|"
    r"time[\s-]?table|holiday|convocation|anti[\s-]?ragging|\bnirf\b|\bnaac\b",
    re.I,
)
STATUS_WORDS = re.compile(r"result|shortlist|selected\s+candidates|list\s+of\s+(eligible|selected|candidates)|interview\s+schedule|corrigendum|addendum|extension|extended", re.I)

SUBJECT_RULES = [
    ("Life Sciences & Biotech", r"bio|life\s+science|microbio|botany|plant|zoology|genom|molecular|\bcells?\b|cellular|immun|virolog|ecolog|forest|marine|neuro|bioinformatic|biochem|genetic|crispr|pharma|drug|protein|biophys"),
    ("Medical & Health", r"medical|health|clinical|disease|nursing|epidemiolog|public\s+health|hospital|tuberculosis|cancer|icmr|aiims|nutrition"),
    ("Agriculture & Veterinary", r"agri|crop|soil|horticult|veterin|fisher|aquacult|dairy|animal\s+science|agronom|seed|icar|krishi"),
    ("Chemistry", r"chemi|catalys|polymer|organic|inorganic|spectroscop|synthes"),
    ("Physics & Astronomy", r"physic|astro|optic|photon|quantum|laser|plasma|condensed\s+matter|aerosol"),
    ("Computer Science & AI", r"computer|software|\bai\b|artificial\s+intelligence|machine\s+learning|deep\s+learning|data\s+science|\bcse\b|information\s+technology|cyber|blockchain|web\s+develop|programm"),
    ("Engineering", r"engineer|mechanical|civil|electrical|electronic|\bece\b|\beee\b|chemical\s+eng|material|metallurg|aerospace|robot|thermal|energy|battery|sensor|vlsi|ocean\s+eng|structural|manufactur"),
    ("Earth & Environment", r"earth|geolog|environment|climate|atmospher|hydrolog|remote\s+sensing|\bgis\b|ocean|water|glacier|snow"),
    ("Mathematics & Statistics", r"mathemat|statistic|\bmaths?\b|actuar"),
    ("Social Sciences & Humanities", r"social|economic|sociolog|history|political|psycholog|anthropolog|english|linguist|humanit|\beducation\s+(research|studies)|\blaw\b|legal\s+stud|management\s+stud|\bmba\b|commerce|geography|philosoph|literature|language|hindi|sanskrit"),
]

GENERIC_LINK_TEXT = re.compile(r"^(click\s*here|here|download|view|details?|more\s*details?|apply(\s*(here|now|online))?|advertisement|advt\.?|notification|pdf|link|read\s*more|open|new|\d+(\.\d+)?\s*(kb|mb))$", re.I)

MONTHS = {m: i for i, m in enumerate(
    ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
DATE_PATTERNS = [
    re.compile(r"\b(\d{1,2})[./-](\d{1,2})[./-](20\d{2})\b"),
    re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?[\s-]+([A-Za-z]{3,9})[,\s-]+(20\d{2})\b"),
    re.compile(r"\b([A-Za-z]{3,9})\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(20\d{2})\b"),
]


def today():
    return dt.date.today()


def parse_dates(text):
    found = []
    for i, pat in enumerate(DATE_PATTERNS):
        for m in pat.finditer(text):
            try:
                if i == 0:
                    d, mo, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
                elif i == 1:
                    d, mo, y = int(m.group(1)), MONTHS.get(m.group(2)[:3].lower()), int(m.group(3))
                else:
                    mo, d, y = MONTHS.get(m.group(1)[:3].lower()), int(m.group(2)), int(m.group(3))
                if not mo:
                    continue
                found.append(dt.date(y, mo, d))
            except ValueError:
                continue
    return found


def guess_deadline(text):
    """Latest date in the text that is today or later (most listings show posting date + last date)."""
    t = today()
    future = [d for d in parse_dates(text) if t <= d <= t + dt.timedelta(days=400)]
    return max(future).isoformat() if future else None


def classify_subject(title, blob, default):
    """Prefer the job title; fall back to the longer text."""
    for label, rx in SUBJECT_RULES:
        if re.search(rx, title, re.I):
            return label
    return classify(blob, SUBJECT_RULES, default)


def classify(text, rules, default):
    for label, rx in rules:
        if re.search(rx, text, re.I):
            return label
    return default


def clean(s):
    return re.sub(r"\s+", " ", s or "").strip()


def context_text(a):
    """Link text, or the surrounding table row / list item when the link just says 'Click here'."""
    own = clean(a.get_text(" "))
    if len(own) >= 25 and not GENERIC_LINK_TEXT.match(own):
        row = a.find_parent(["tr", "li"])
        extra = clean(row.get_text(" ")) if row else ""
        return own, (extra if len(extra) < 600 else own)
    node = a
    for _ in range(5):
        node = node.parent
        if node is None:
            break
        if node.name in ("tr", "li", "p", "div", "td", "article"):
            txt = clean(node.get_text(" "))
            if 20 <= len(txt) <= 600:
                return txt, txt
    return own, own


def fetch(url, raw=False):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            r = requests.get(url, headers=HEADERS, timeout=30)
        except requests.exceptions.SSLError:
            if not ALLOW_INSECURE_READ_FALLBACK:
                raise
            r = requests.get(url, headers=HEADERS, timeout=30, verify=False)
    r.raise_for_status()
    if raw:
        return r.content  # bytes: lets the XML parser honour the feed's own encoding
    if not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding
    return r.text


def extract(source, html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "header", "footer", "nav"]):
        tag.decompose()
    items, seen = [], set()
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "javascript:", "tel:")):
            continue
        link = urljoin(source["url"], href)
        if urlparse(link).scheme not in ("http", "https"):
            continue
        title, ctx = context_text(a)
        blob = f"{title} {ctx} {href}"
        if not RELEVANT.search(blob) or EXCLUDE.search(blob):
            continue
        title = clean(re.sub(r"\b(click\s*here|download|view|apply\s*(here|now|online)?|more\s*details|read\s*more)\b", " ", title, flags=re.I)).strip(" -|:,")[:300]
        title = re.sub(r"(\s*[|,-]?\s*\d{1,2}[./-]\d{1,2}[./-]20\d{2})+\s*$", "", title).strip() or title
        text_only = f"{title} {ctx}"
        key = link.split("#")[0]
        if key in seen:
            continue
        seen.add(key)
        category = classify(text_only, CATEGORY_RULES, "Project Staff")
        items.append({
            "id": hashlib.sha1((key + "|" + source["name"]).encode()).hexdigest()[:16],
            "title": title,
            "institute": source["name"],
            "org_type": source.get("type", "Other"),
            "state": source.get("state", ""),
            "city": source.get("city", ""),
            "region": source.get("region", "India"),
            "country": source.get("country", "India"),
            "category": category,
            "subject": classify_subject(title, text_only, source.get("subject", "Multidisciplinary")),
            "is_update": bool(STATUS_WORDS.search(title)),
            "walk_in": bool(re.search(r"walk[\s-]?in", blob, re.I)),
            "last_date": guess_deadline(ctx),
            "link": link,
            "source_page": source["url"],
        })
        if len(items) >= MAX_PER_SOURCE:
            break
    return items


def text_of(el, tag):
    for child in el:
        if child.tag.split("}")[-1] == tag:
            return clean("".join(child.itertext()))
    return ""


def extract_rss(source, xml_text):
    """Official RSS/Atom feeds (used for international job boards and university feeds)."""
    import xml.etree.ElementTree as ET
    if isinstance(xml_text, str):  # already decoded: drop the encoding declaration so it isn't decoded twice
        xml_text = re.sub(r"^<\?xml[^>]*\?>", "", xml_text.lstrip()).encode("utf-8")
    root = ET.fromstring(xml_text)
    entries = [e for e in root.iter() if e.tag.split("}")[-1] in ("item", "entry")]
    items = []
    for e in entries:
        title = text_of(e, "title")
        link = text_of(e, "link")
        if not link:  # Atom: <link href="...">
            for child in e:
                if child.tag.split("}")[-1] == "link" and child.get("href"):
                    link = child.get("href"); break
        desc = BeautifulSoup(text_of(e, "description") or text_of(e, "summary"), "html.parser").get_text(" ")
        desc = clean(desc)[:600]
        blob = f"{title} {desc}"
        if not title or not link:
            continue
        if source.get("filter", True) and not RELEVANT.search(blob):
            continue
        if EXCLUDE.search(title):
            continue
        items.append({
            "id": hashlib.sha1((link + "|" + source["name"]).encode()).hexdigest()[:16],
            "title": title[:300],
            "institute": clean(desc.split(" - ")[0])[:90] if source.get("employer_from_desc") else source["name"],
            "org_type": source.get("type", "International job board"),
            "state": source.get("state", ""),
            "city": source.get("city", ""),
            "region": source.get("region", "International"),
            "country": source.get("country", ""),
            "category": classify(blob, CATEGORY_RULES, source.get("default_category", "Postdoc")),
            "subject": classify_subject(title, blob, source.get("subject", "Multidisciplinary")),
            "is_update": False,
            "walk_in": False,
            "last_date": guess_deadline(desc),
            "link": link,
            "source_page": source.get("home", source["url"]),
            "via": source["name"],
        })
        if len(items) >= source.get("max", 80):
            break
    return items


def load_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def prune(jobs):
    cutoff = (today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    t = today().isoformat()
    kept = []
    for j in jobs:
        if j["first_seen"] >= cutoff:
            kept.append(j)
        elif KEEP_IF_DEADLINE and j.get("last_date") and j["last_date"] >= t:
            kept.append(j)
    return kept


def write_feed(jobs):
    now = format_datetime(dt.datetime.now(dt.timezone.utc))
    entries = []
    for j in jobs[:150]:
        pub = format_datetime(dt.datetime.fromisoformat(j["first_seen"] + "T06:00:00+05:30"))
        desc = f'{j["category"]} | {j["subject"]} | {j["institute"]}'
        if j.get("last_date"):
            desc += f' | Last date (approx.): {j["last_date"]}'
        entries.append(
            f"<item><title>{escape(j['institute'] + ': ' + j['title'])}</title>"
            f"<link>{escape(j['link'])}</link><guid isPermaLink=\"false\">{j['id']}</guid>"
            f"<category>{escape(j['category'])}</category><pubDate>{pub}</pubDate>"
            f"<description>{escape(desc)}</description></item>"
        )
    FEED_FILE.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        f"<title>ShodhRadar - Research vacancies in India</title><link>{escape(SITE_URL)}</link>"
        "<description>JRF, SRF, project positions, postdocs and PhD admissions from official Indian institute websites.</description>"
        f"<lastBuildDate>{now}</lastBuildDate>{''.join(entries)}</channel></rss>\n",
        encoding="utf-8",
    )


def write_sitemap():
    d = today().isoformat()
    pages = ["", "about.html", "alerts.html", "advertise.html", "privacy.html"]
    urls = "".join(f"<url><loc>{escape(SITE_URL.rstrip('/') + '/' + p)}</loc><lastmod>{d}</lastmod></url>" for p in pages)
    SITEMAP_FILE.write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
        encoding="utf-8",
    )


def post_to_telegram(new_jobs):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat or not new_jobs:
        return 0
    sent = 0
    for j in [x for x in new_jobs if not x["is_update"]][:TELEGRAM_MAX_POSTS]:
        lines = [f"🔬 <b>{escape(j['category'])}</b> | {escape(j['subject'])}",
                 f"🏛 {escape(j['institute'])}", "", escape(j["title"][:280])]
        if j.get("last_date"):
            lines.append(f"\n⏳ Last date (check notice): {j['last_date']}")
        lines.append(f"\n🔗 Official link: {escape(j['link'])}")
        lines.append(f"🌐 More vacancies: {escape(SITE_URL)}")
        try:
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", timeout=20, data={
                "chat_id": chat, "text": "\n".join(lines), "parse_mode": "HTML",
                "disable_web_page_preview": "true"})
            if r.ok:
                sent += 1
            time.sleep(3.2)  # stay under Telegram's per-channel limit
        except requests.RequestException:
            pass
    return sent


def main():
    sources = [s for s in load_json(SOURCES_FILE, []) if s.get("enabled", True)]
    old = {j["id"]: j for j in load_json(JOBS_FILE, {"jobs": []}).get("jobs", [])}
    t = today().isoformat()
    status, fresh = [], {}

    for s in sources:
        started = time.time()
        try:
            page = fetch(s["url"], raw=s.get("kind") == "rss")
            found = extract_rss(s, page) if s.get("kind") == "rss" else extract(s, page)
            for item in found:
                fresh[item["id"]] = item
            status.append({"name": s["name"], "url": s["url"], "ok": True, "found": len(found),
                           "seconds": round(time.time() - started, 1)})
            print(f"[ok]   {len(found):3d}  {s['name']}")
        except Exception as e:  # keep going if one site is down
            status.append({"name": s["name"], "url": s["url"], "ok": False, "found": 0,
                           "error": f"{type(e).__name__}: {str(e)[:160]}"})
            print(f"[fail]      {s['name']}  ({type(e).__name__})")
        time.sleep(1.5)  # be polite to institute servers

    new_jobs = []
    merged = dict(old)
    for jid, item in fresh.items():
        if jid in merged:
            prev = merged[jid]
            item["first_seen"] = prev["first_seen"]
            item["last_date"] = item["last_date"] or prev.get("last_date")
            item["sponsored"] = prev.get("sponsored", False)
        else:
            item["first_seen"] = t
            new_jobs.append(item)
        item["last_seen"] = t
        merged[jid] = item

    jobs = prune(list(merged.values()))
    jobs.sort(key=lambda j: (j.get("sponsored", False), j["first_seen"], j.get("last_date") or ""), reverse=True)

    JOBS_FILE.parent.mkdir(parents=True, exist_ok=True)
    JOBS_FILE.write_text(json.dumps({"updated": dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat(timespec="minutes"),
                                     "count": len(jobs), "new_today": len(new_jobs), "jobs": jobs},
                                    ensure_ascii=False, indent=1), encoding="utf-8")
    ok = sum(1 for x in status if x["ok"])
    STATUS_FILE.write_text(json.dumps({"checked": t, "sources_ok": ok, "sources_total": len(status),
                                       "sources": status}, ensure_ascii=False, indent=1), encoding="utf-8")
    write_feed(jobs)
    write_sitemap()
    sent = post_to_telegram(new_jobs)
    print(f"\nSources OK: {ok}/{len(status)} | listings: {len(jobs)} | new today: {len(new_jobs)} | telegram posts: {sent}")


if __name__ == "__main__":
    sys.exit(main())
