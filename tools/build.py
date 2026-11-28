#!/usr/bin/env python3
"""Build Start Smart Mzansi: turn episode scripts into audio, a podcast feed and a web page.

Reads episodes/sNNeMM.md, creates site/audio/sNNeMM.mp3 for any approved episode whose
release date has arrived and that has no audio yet, then rewrites site/feed.xml and site/index.html.

Two voices: lines that start with a speaker label in capitals (THANDI:, SIPHO:, MME DINEO:)
are read in that character's voice from podcast.json; every other line is read by the HOST.

Usage: python3 tools/build.py [--no-audio]   (--no-audio only checks scripts and rebuilds the feed)
"""
import asyncio, datetime as dt, html, json, re, shutil, sys, time
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
EP_DIR, SITE, AUDIO = ROOT / "episodes", ROOT / "site", ROOT / "site" / "audio"
CFG = json.loads((ROOT / "podcast.json").read_text(encoding="utf-8"))
SAST = dt.timezone(dt.timedelta(hours=2))
MIN_WORDS, MAX_WORDS = 900, 2700           # about 6 to 18 minutes
SEGMENTS = ["STORY", "PULSE", "LESSON", "AI ASSIST", "DON'T GET CAUGHT", "YOUR MOVE"]
SPEAKERS = [k for k in CFG["voices"] if k != "HOST"]
SPEAKER_RE = re.compile(r"^\**(" + "|".join(re.escape(s) for s in SPEAKERS) + r")\**:\**\s*(.+)$", re.I)


def parse(path):
    text = path.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise ValueError("missing the --- header block at the top")
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip().strip('"')
    sections = {}
    for p in re.split(r"^##\s+", m.group(2), flags=re.M)[1:]:
        head, _, rest = p.partition("\n")
        sections[head.strip().lower()] = rest.strip()
    if "script" not in sections:
        raise ValueError("missing a '## Script' section")
    sm = re.fullmatch(r"s(\d{2})e(\d{2})", path.stem)
    if not sm:
        raise ValueError("file name must be sNNeMM.md, for example s01e01.md")
    if meta.get("season") != str(int(sm.group(1))) or meta.get("episode") != str(int(sm.group(2))):
        raise ValueError("season and episode in the header do not match the file name")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", meta.get("date", "")):
        raise ValueError("date must be YYYY-MM-DD (the release date)")
    for k in ("title", "description"):
        if not meta.get(k):
            raise ValueError(f"missing '{k}' in the header")
    kind = meta.get("type", "full").lower()
    if kind not in ("full", "trailer", "bonus"):
        raise ValueError("type must be full, trailer or bonus")
    if kind == "full":
        labels = [l.upper() for l in re.findall(r"^\**\[([^\]]+)\]\**\s*$", sections["script"], re.M)]
        missing = [s for s in SEGMENTS if s not in labels]
        if missing:
            raise ValueError("script is missing segment(s): " + ", ".join(missing))
    parts = spoken_parts(sections["script"])
    words = sum(len(t.split()) for _, t in parts)
    lo, hi = (MIN_WORDS, MAX_WORDS) if kind == "full" else (60, 900)
    if not lo <= words <= hi:
        raise ValueError(f"script is {words} words; expected {lo} to {hi}")
    link = r"\[([^\]]+)\]\((https?://[^)\s]+)\)"
    return {"slug": path.stem, "meta": meta, "parts": parts, "words": words, "kind": kind,
            "season": int(sm.group(1)), "episode": int(sm.group(2)),
            "sources": re.findall(link, sections.get("sources", "")),
            "prompt": sections.get("ai prompt of the week", "").strip(),
            "move": sections.get("your move", "").strip()}


def clean(line):
    line = re.sub(r"\*\*|__|`|^#+\s*|^[-*]\s+", "", line)
    line = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line)
    return line.replace("—", ", ").replace("–", ", ").strip()


def spoken_parts(script):
    """Return [(speaker, text), ...], merging neighbouring lines by the same speaker."""
    out = []
    for raw in script.splitlines():
        line = raw.strip()
        if not line or re.fullmatch(r"\**\[[^\]]+\]\**", line) or line.startswith("<!--"):
            continue  # segment labels such as **[THE PULSE]** and comments are not read aloud
        m = SPEAKER_RE.match(line)
        who, text = (m.group(1).upper(), m.group(2)) if m else ("HOST", line)
        text = clean(text)
        if out and out[-1][0] == who:
            out[-1] = (who, out[-1][1] + "\n\n" + text)
        else:
            out.append((who, text))
    return out


def publishable(ep, today):
    status = ep["meta"].get("status", "draft").lower()
    if status == "draft":
        return False, "draft"
    if not (CFG.get("auto_publish", False) or status == "approved"):
        return False, f"status '{status}' (needs 'approved')"
    if dt.date.fromisoformat(ep["meta"]["date"]) > today:
        return False, f"scheduled for {ep['meta']['date']}"
    return True, ""


async def edge(text, out, v):
    import edge_tts
    await edge_tts.Communicate(text, v["voice"], rate=v.get("rate", "+0%"), pitch=v.get("pitch", "+0Hz")).save(str(out))


def edge_part(text, out, v):
    for attempt in range(3):
        try:
            asyncio.run(asyncio.wait_for(edge(text, out, v), timeout=120))
            if out.stat().st_size > 2000:
                return True
        except Exception as e:  # network or service change
            print(f"  edge voice attempt {attempt + 1} failed: {e}", file=sys.stderr)
        time.sleep(8 * (attempt + 1))
    return False


def synthesise(parts, out):
    """Voice each part with its speaker's voice and join them into one MP3."""
    tmpdir = out.parent / f".{out.stem}-parts"
    tmpdir.mkdir(exist_ok=True)
    try:
        files = []
        for i, (who, text) in enumerate(parts):
            f = tmpdir / f"{i:03d}.mp3"
            if not edge_part(text, f, CFG["voices"].get(who, CFG["voices"]["HOST"])):
                raise RuntimeError("edge voice unavailable")
            files.append(f)
        with open(out, "wb") as dst:  # edge voices share one MP3 format, so the parts join cleanly
            for f in files:
                dst.write(f.read_bytes())
        return "Microsoft Edge voices: " + ", ".join(sorted({CFG["voices"].get(w, CFG["voices"]["HOST"])["voice"] for w, _ in parts}))
    except RuntimeError:
        from gtts import gTTS  # fallback: one Google voice with a South African accent
        gTTS("\n\n".join(t for _, t in parts), lang="en", tld=CFG.get("fallback_voice_tld", "co.za")).save(str(out))
        return "fallback Google voice (co.za), single voice"
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def duration(mp3):
    from mutagen.mp3 import MP3
    return int(round(MP3(str(mp3)).info.length))


def hms(sec):
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def notes_html(ep):
    m = ep["meta"]
    n = f"<p>{escape(m['description'])}</p>"
    if ep["move"]:
        n += f"<p><strong>Your move:</strong> {escape(clean(ep['move']))}</p>"
    if ep["prompt"]:
        n += f"<p><strong>AI prompt of the week</strong> (copy it into any free chat assistant):</p><pre>{escape(ep['prompt'].strip('`').strip())}</pre>"
    n += f"<p>{escape(CFG['credit'])}</p>"
    if ep["sources"]:
        n += "<p>Sources:</p><ul>" + "".join(f'<li><a href="{escape(u)}">{escape(t)}</a></li>' for t, u in ep["sources"]) + "</ul>"
    n += f'<p>Made by <a href="{escape(CFG["contact_url"])}">GoTo Communications</a>.</p>'
    return n


def build_feed(eps):
    base = CFG["site_url"].rstrip("/") + "/"
    items = []
    for ep in eps:
        m, mp3 = ep["meta"], AUDIO / f"{ep['slug']}.mp3"
        pub = dt.datetime.fromisoformat(m["date"]).replace(hour=6, tzinfo=SAST)
        items.append(f"""    <item>
      <title>{escape(m['title'])}</title>
      <description><![CDATA[{notes_html(ep)}]]></description>
      <itunes:summary>{escape(m['description'])}</itunes:summary>
      <pubDate>{format_datetime(pub)}</pubDate>
      <guid isPermaLink="false">{escape(base)}episodes/{ep['slug']}</guid>
      <enclosure url="{escape(base)}audio/{ep['slug']}.mp3" length="{mp3.stat().st_size}" type="audio/mpeg"/>
      <itunes:duration>{hms(ep['seconds'])}</itunes:duration>
      <itunes:season>{ep['season']}</itunes:season>
      {f"<itunes:episode>{ep['episode']}</itunes:episode>" if ep['kind'] == 'full' else ''}
      <itunes:episodeType>{ep['kind']}</itunes:episodeType>
      <itunes:explicit>false</itunes:explicit>
    </item>""")
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{escape(CFG['title'])}</title>
    <link>{escape(base)}</link>
    <atom:link href="{escape(base)}feed.xml" rel="self" type="application/rss+xml"/>
    <description>{escape(CFG['description'])}</description>
    <language>{CFG['language']}</language>
    <lastBuildDate>{format_datetime(dt.datetime.now(SAST))}</lastBuildDate>
    <itunes:author>{escape(CFG['author'])}</itunes:author>
    <itunes:summary>{escape(CFG['description'])}</itunes:summary>
    <itunes:owner><itunes:name>{escape(CFG['owner_name'])}</itunes:name><itunes:email>{escape(CFG['owner_email'])}</itunes:email></itunes:owner>
    <itunes:image href="{escape(base)}cover.jpg"/>
    <image><url>{escape(base)}cover.jpg</url><title>{escape(CFG['title'])}</title><link>{escape(base)}</link></image>
    <itunes:category text="{escape(CFG['category'])}"><itunes:category text="{escape(CFG['subcategory'])}"/></itunes:category>
    <itunes:explicit>{'true' if CFG['explicit'] else 'false'}</itunes:explicit>
    <itunes:type>{CFG.get('show_type', 'episodic')}</itunes:type>
{chr(10).join(items)}
  </channel>
</rss>
"""
    (SITE / "feed.xml").write_text(feed, encoding="utf-8")


def build_page(eps):
    e_ = html.escape
    rows = "".join(f"""
    <article>
      <p class="tag">{f"Season {e['season']} · Episode {e['episode']}" if e['kind'] == 'full' else e['kind'].capitalize()}</p>
      <h2>{e_(e['meta']['title'])}</h2>
      <p>{e_(e['meta']['description'])}</p>
      <audio controls preload="none" src="audio/{e['slug']}.mp3"></audio>
      {f'<p><strong>Your move:</strong> {e_(clean(e["move"]))}</p>' if e['move'] else ''}
      {f'<details><summary>AI prompt of the week</summary><pre>{e_(e["prompt"].strip("`").strip())}</pre></details>' if e['prompt'] else ''}
      {'<details><summary>Sources</summary><ul>' + ''.join(f'<li><a href="{e_(u)}">{e_(t)}</a></li>' for t, u in e['sources']) + '</ul></details>' if e['sources'] else ''}
    </article>""" for e in eps)
    page = f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e_(CFG['title'])}</title>
<meta name="description" content="{e_(CFG['description'])}">
<link rel="alternate" type="application/rss+xml" title="{e_(CFG['title'])}" href="feed.xml">
<style>
body{{font:17px/1.6 Georgia,serif;max-width:740px;margin:0 auto;padding:32px 20px;color:#1C1A16;background:#F6F3EE}}
header{{display:flex;gap:22px;align-items:center;margin-bottom:28px;flex-wrap:wrap}} header img{{width:140px;border-radius:10px}}
h1{{margin:0;font-size:30px}} h2{{font-size:20px;margin:0 0 6px}} article{{padding:20px 0;border-top:1px solid #ddd3c2}}
.tag{{margin:0;color:#B8842A;font:600 13px/1.4 system-ui,sans-serif;text-transform:uppercase;letter-spacing:.06em}}
audio{{width:100%;margin-top:6px}} a{{color:#8a6118}} .sub{{color:#4a463e;font-size:15px}}
pre{{white-space:pre-wrap;background:#fff;border:1px solid #ddd3c2;border-radius:8px;padding:12px;font-size:14px}}
footer{{margin-top:36px;color:#6b665c;font-size:14px;border-top:1px solid #ddd3c2;padding-top:16px}}
</style></head><body>
<header><img src="cover.jpg" alt="Start Smart Mzansi cover"><div><h1>{e_(CFG['title'])}</h1>
<p class="sub">{e_(CFG['description'])}</p><p class="sub"><a href="feed.xml">Podcast feed (RSS)</a></p></div></header>
{rows or '<p>The first episodes are on their way.</p>'}
<footer>{e_(CFG['credit'])} Made by <a href="{e_(CFG['contact_url'])}">GoTo Communications</a>.</footer>
</body></html>
"""
    (SITE / "index.html").write_text(page, encoding="utf-8")


def main():
    make_audio = "--no-audio" not in sys.argv
    today = dt.datetime.now(SAST).date()
    AUDIO.mkdir(parents=True, exist_ok=True)
    if (ROOT / "cover.jpg").exists():
        shutil.copy(ROOT / "cover.jpg", SITE / "cover.jpg")
    eps, problems = [], []
    for path in sorted(EP_DIR.glob("*.md")):
        try:
            ep = parse(path)
        except ValueError as e:
            problems.append(f"{path.name}: {e}")
            continue
        ok, why = publishable(ep, today)
        if not ok:
            print(f"{path.name}: valid ({ep['words']} words), not published: {why}")
            continue
        mp3 = AUDIO / f"{ep['slug']}.mp3"
        if not mp3.exists():
            if not make_audio:
                print(f"{path.name}: valid, {ep['words']} words, audio not made (--no-audio)")
                continue
            print(f"{path.name}: making audio ({ep['words']} words, {len(ep['parts'])} voice parts)")
            print("  voices used:", synthesise(ep["parts"], mp3))
        ep["seconds"] = duration(mp3)
        eps.append(ep)
    eps.sort(key=lambda e: e["slug"])
    build_feed(eps)
    build_page(eps)
    print(f"Feed built with {len(eps)} episode(s).")
    if problems:
        print("Scripts with problems (not published):\n  " + "\n  ".join(problems), file=sys.stderr)
        sys.exit(3)  # the workflow still publishes the good episodes, then reports the failure


if __name__ == "__main__":
    main()
