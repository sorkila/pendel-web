#!/usr/bin/env python3
"""Builds the Pendel website into docs/.

The domain is one setting in site.json:
  base_url       the public root, e.g. https://sorkila.github.io/pendel-web
  custom_domain  empty for now; when set (e.g. pendel.example), base_url
                 becomes https://<custom_domain> and docs/CNAME is written.
Run: python3 build.py            builds docs/ (GitHub Pages): every page redirects to sorkila.com/pendel/
     python3 build.py sorkila    builds ../sorkila-ops/pendel/ (the real site, served at https://sorkila.com/pendel/)
"""
import html
import json
import math
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import urlparse

from content import T, EMAIL, UPDATED

ROOT = Path(__file__).parent
SORKILA = "sorkila" in sys.argv[1:]      # the sorkila.com/pendel/ build: English at the folder root
SORKILA_BASE = "https://sorkila.com/pendel"
OUT = (ROOT.parent / "sorkila-ops" / "pendel") if SORKILA else ROOT / "docs"
CFG = json.loads((ROOT / "site.json").read_text())
DOMAIN = "" if SORKILA else CFG.get("custom_domain", "").strip()
BASE = SORKILA_BASE if SORKILA else (f"https://{DOMAIN}" if DOMAIN else CFG["base_url"]).rstrip("/")
PREFIX = urlparse(BASE).path.rstrip("/") + "/"   # "/pendel-web/" now, "/" on a custom domain
LANGS = ["en", "de", "sv"]
APP_ID = "6846646392"  # App Store link goes live at launch, see README

e = html.escape


def url(path):  # absolute URL for canonical, sitemap, llms
    return BASE + "/" + path.lstrip("/")


def href(path):  # site-relative link that works under any prefix
    return PREFIX + path.lstrip("/")


def page_path(lang, key):
    if SORKILA:  # /pendel/ is English; German and Swedish sit under /pendel/de/ and /pendel/sv/
        pre = "" if lang == "en" else f"{lang}/"
        if key == "home":
            return pre
        return pre + (T[lang]["intent"]["slug"] if key == "intent" else key) + "/"
    if key == "home":
        return f"{lang}/"
    if key == "intent":
        return f"{lang}/{T[lang]['intent']['slug']}/"
    return f"{lang}/{key}/"


# ------------------------------------------------------------------ graphics
def pendulum_svg(cls="mark", animate=False, label=None):
    """The Settle v1 pendulum (from the locked icon layers), drawn in ink and signal."""
    ticks = [((814.45, 525.90), (878.68, 597.24)), ((724.20, 589.09), (769.27, 673.86)),
             ((621.35, 628.57), (644.57, 721.72)), ((402.65, 628.57), (379.43, 721.72)),
             ((299.80, 589.09), (254.73, 673.86)), ((209.55, 525.90), (145.32, 597.24))]
    t = "".join(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/>' for a, b in ticks)
    aria = f'role="img" aria-label="{e(label)}"' if label else 'aria-hidden="true" focusable="false"'
    swing = ' class="swing"' if animate else ""
    return (f'<svg class="{cls}" viewBox="110 150 804 650" {aria}>'
            f'<g class="ink-stroke" stroke-width="29" stroke-linecap="round">{t}</g>'
            f'<g{swing}><circle cx="512" cy="190" r="26" class="ink-fill"/>'
            f'<line x1="512" y1="190" x2="512" y2="622.8" class="ink-stroke" stroke-width="23" stroke-linecap="round"/>'
            f'<circle cx="512" cy="690" r="96" class="signal-fill"/></g></svg>')


def dial_svg(c):
    cx = cy = 180
    r = 128

    def pt(deg, rad):
        a = math.radians(deg)
        return cx + rad * math.sin(a), cy - rad * math.cos(a)

    def ang(hours_after_mark):
        return hours_after_mark / 168 * 360

    parts = [f'<circle cx="{cx}" cy="{cy}" r="{r}" class="rule-stroke" stroke-width="1.5" fill="none"/>']
    # minor ticks every 6 h, majors at midnights; Thursday 00:00 is 8 h before the 08:00 mark
    for k in range(28):
        h = -8 + 6 * k
        major = k % 4 == 0
        a = ang(h)
        x1, y1 = pt(a, r)
        x2, y2 = pt(a, r - (16 if major else 8))
        cls = "graphic-stroke" if major else "rule-stroke"
        parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" class="{cls}" stroke-width="{2.5 if major else 1.5}" stroke-linecap="round"/>')
    # elapsed arc: last dose Thu 08:00 (the mark) to now, Mon 10:00
    now = ang(4 * 24 + 2)
    x0, y0 = pt(0, r)
    x1, y1 = pt(now, r)
    parts.append(f'<path d="M{x0:.2f} {y0:.2f} A{r} {r} 0 {1 if now > 180 else 0} 1 {x1:.2f} {y1:.2f}" class="ink-stroke" stroke-width="6" fill="none" stroke-linecap="round"/>')
    # day ticks knocked out of the arc
    for k in range(1, 5):
        a = ang(-8 + 24 * k)
        xa, ya = pt(a, r - 5)
        xb, yb = pt(a, r + 5)
        parts.append(f'<line x1="{xa:.2f}" y1="{ya:.2f}" x2="{xb:.2f}" y2="{yb:.2f}" class="bg-stroke" stroke-width="2.5"/>')
    # now hand and planned-day mark
    xa, ya = pt(now, r - 2)
    xb, yb = pt(now, r - 22)
    parts.append(f'<line x1="{xa:.2f}" y1="{ya:.2f}" x2="{xb:.2f}" y2="{yb:.2f}" class="signal-stroke" stroke-width="3" stroke-linecap="round"/>')
    parts.append(f'<circle cx="{x0:.2f}" cy="{y0:.2f}" r="8" class="signal-fill"/>')
    # weekday initials at noon of each day, today (index 4) emphasised
    for i, d in enumerate(c["dial_days"]):
        x, y = pt(ang(-8 + 12 + 24 * i), r + 22)
        cls = "day today" if i == 4 else "day"
        parts.append(f'<text x="{x:.1f}" y="{y:.1f}" class="{cls}" text-anchor="middle" dominant-baseline="central">{e(d)}</text>')
    parts.append(f'<text x="{cx}" y="{cy - 6}" class="dial-num" text-anchor="middle">{e(c["dial_num"])}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 30}" class="dial-word" text-anchor="middle">{e(c["dial_word"])}</text>')
    return f'<svg class="dial" viewBox="0 0 360 360" role="img" aria-label="{e(c["dial_alt"])}">{"".join(parts)}</svg>'


FAVICON = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024">'
           '<style>.i{stroke:#0A0A0A;fill:#0A0A0A}.b{fill:#FFFFFF}.s{fill:#E4500E}'
           '@media (prefers-color-scheme:dark){.i{stroke:#F2F2F2;fill:#F2F2F2}.b{fill:#111111}.s{fill:#FF6A2B}}</style>'
           '<rect width="1024" height="1024" rx="230" class="b"/>'
           '<g class="i" stroke-width="40" stroke-linecap="round">'
           '<line x1="814" y1="526" x2="879" y2="597"/><line x1="724" y1="589" x2="769" y2="674"/>'
           '<line x1="621" y1="629" x2="645" y2="722"/><line x1="403" y1="629" x2="379" y2="722"/>'
           '<line x1="300" y1="589" x2="255" y2="674"/><line x1="210" y1="526" x2="145" y2="597"/></g>'
           '<circle cx="512" cy="190" r="34" class="i"/>'
           '<line x1="512" y1="190" x2="512" y2="623" class="i" stroke-width="34" stroke-linecap="round"/>'
           '<circle cx="512" cy="690" r="110" class="s"/></svg>')

# ------------------------------------------------------------------ styles
CSS = """
:root{--bg:#fff;--ink:#0a0a0a;--ink2:#595959;--graphic:#8a8a8a;--rule:#d4d4d4;--signal:#e4500e;--signal-text:#b83e08;--panel:#f5f5f5;color-scheme:light dark}
@media (prefers-color-scheme:dark){:root{--bg:#000;--ink:#f2f2f2;--ink2:#a6a6a6;--graphic:#7a7a7a;--rule:#383838;--signal:#ff6a2b;--signal-text:#ff8a57;--panel:#111}}
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:400 1.0625rem/1.55 -apple-system,BlinkMacSystemFont,"SF Pro Text",system-ui,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration-thickness:1px;text-underline-offset:.2em}
a:hover{color:var(--signal-text)}
:focus-visible{outline:2px solid var(--signal);outline-offset:3px;border-radius:2px}
.skip{position:absolute;left:-999px;top:8px;background:var(--bg);padding:8px 12px;z-index:9}
.skip:focus{left:16px}
.wrap{max-width:44rem;margin:0 auto;padding:0 16px}
@media (min-width:640px){.wrap{padding:0 24px}}
header.top{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:20px 0}
.brand{display:inline-flex;align-items:center;gap:10px;text-decoration:none;font-weight:600;letter-spacing:-.01em;min-height:44px}
.brand .mark{width:30px;height:auto}
.langs{display:flex;gap:4px;margin:0;padding:0;list-style:none;font-size:.9375rem}
.langs a{display:inline-block;min-width:44px;min-height:44px;line-height:44px;text-align:center;text-decoration:none;color:var(--ink2)}
.langs a[aria-current]{color:var(--ink);font-weight:600}
.ink-stroke{stroke:var(--ink)}.ink-fill{fill:var(--ink)}.signal-fill{fill:var(--signal)}.signal-stroke{stroke:var(--signal)}
.rule-stroke{stroke:var(--rule)}.graphic-stroke{stroke:var(--graphic)}.bg-stroke{stroke:var(--bg)}
h1,h2,h3{font-weight:600;letter-spacing:-.02em;line-height:1.1;font-stretch:125%}
h1{font-size:clamp(2.5rem,9vw,4.25rem);margin:.2em 0 .25em}
h2{font-size:clamp(1.6rem,5vw,2.2rem);margin:0 0 .5em}
h3{font-size:1.125rem;letter-spacing:-.01em;margin:0 0 .25em;line-height:1.3}
p{margin:0 0 1em}
.lead{font-size:clamp(1.2rem,3.6vw,1.45rem);line-height:1.4;color:var(--ink)}
.eyebrow{font-size:.9375rem;color:var(--ink2);margin:0}
.muted{color:var(--ink2)}
.hero{padding:24px 0 48px;text-align:center}
.hero .mark{width:min(68vw,320px);height:auto;margin:8px auto 8px;display:block}
.status{display:inline-flex;flex-direction:column;align-items:center;gap:2px;margin-top:16px;padding:14px 24px;border:1.5px solid var(--ink);border-radius:999px}
.status b{font-weight:600;font-stretch:125%}
.status span{font-size:.875rem;color:var(--ink2)}
section{padding:48px 0;border-top:1px solid var(--rule)}
.shot{margin:8px auto 28px;max-width:min(88vw,402px);border-radius:28px;overflow:hidden;border:1px solid var(--rule);box-shadow:0 18px 50px -24px rgba(0,0,0,.35)}
.shot img{display:block;width:100%;height:auto}
.dial{display:block;width:min(86vw,360px);height:auto;margin:8px auto 24px}
.dial .day{font-size:15px;fill:var(--ink2)}
.dial .day.today{fill:var(--ink);font-weight:600}
.dial .dial-num{font-size:92px;font-weight:600;fill:var(--ink);font-stretch:125%;font-variant-numeric:tabular-nums}
.dial .dial-word{font-size:16px;font-weight:500;fill:var(--ink2)}
ol.values{list-style:none;margin:0;padding:0;counter-reset:v}
ol.values li{counter-increment:v;display:grid;grid-template-columns:3rem 1fr;gap:0 8px;padding:20px 0;border-top:1px solid var(--rule)}
ol.values li:first-child{border-top:0}
ol.values li::before{content:"0" counter(v);font-weight:600;font-variant-numeric:tabular-nums;color:var(--signal-text);font-stretch:125%;line-height:1.3;font-size:1.125rem}
ol.values p{margin:0;color:var(--ink2)}
.tiers{display:grid;gap:16px;margin-top:8px}
@media (min-width:640px){.tiers{grid-template-columns:1fr 1fr}}
.tier{background:var(--panel);border-radius:20px;padding:24px}
.tier ul{margin:0;padding:0;list-style:none}
.tier li{padding:8px 0;border-top:1px solid var(--rule)}
.tier li:first-of-type{border-top:0}
.tier.plus h3::after{content:"";display:inline-block;width:.5em;height:.5em;border-radius:50%;background:var(--signal);margin-left:.4em;vertical-align:.1em}
.note{font-size:.9375rem;color:var(--ink2);margin-top:16px}
dl.facts{margin:0}
dl.facts div{padding:16px 0;border-top:1px solid var(--rule)}
dl.facts div:first-child{border-top:0}
dl.facts dt{font-weight:600}
dl.facts dd{margin:4px 0 0;color:var(--ink2)}
.mail{display:inline-block;font-size:clamp(1.3rem,5vw,1.75rem);font-weight:600;font-stretch:125%;letter-spacing:-.01em;padding:8px 0;color:var(--signal-text);word-break:break-all}
ol.check{list-style:none;margin:0;padding:0;counter-reset:c}
ol.check>li{counter-increment:c;padding:24px 0;border-top:1px solid var(--rule)}
ol.check>li:first-child{border-top:0}
ol.check h2{font-size:1.25rem;letter-spacing:-.01em;margin:0 0 .25em;line-height:1.3} ol.check h2::before{content:counter(c) ". ";color:var(--signal-text)}
ol.check p{margin:.25em 0 0}
ol.check .ours{margin-top:8px}
ol.check .ours b{font-weight:600}
.safety{font-size:.9375rem;color:var(--ink2)}
.cta{text-align:center}
.cta .mark{width:120px;height:auto;margin:0 auto 16px;display:block}
footer{padding:32px 0 48px;border-top:1px solid var(--rule);font-size:.9375rem;color:var(--ink2)}
footer nav ul{list-style:none;display:flex;flex-wrap:wrap;gap:0 20px;margin:0 0 12px;padding:0}
footer nav a{display:inline-block;min-height:44px;line-height:44px;color:var(--ink)}
.choose{min-height:100vh;display:flex;flex-direction:column;justify-content:center;text-align:center;padding:48px 0}
.choose ul{list-style:none;padding:0;margin:32px 0 0;display:grid;gap:12px}
.choose a.big{display:block;padding:16px;border:1.5px solid var(--ink);border-radius:999px;text-decoration:none;font-weight:600}
.choose a.big span{display:block;font-weight:400;color:var(--ink2);font-size:.9375rem}
@media (prefers-reduced-motion:no-preference){
.swing{transform-origin:512px 190px;transform-box:view-box;animation:settle 3.2s cubic-bezier(.3,0,.2,1) .2s both}
@keyframes settle{0%{transform:rotate(16deg)}18%{transform:rotate(-11deg)}36%{transform:rotate(7deg)}54%{transform:rotate(-4deg)}72%{transform:rotate(2deg)}86%{transform:rotate(-.6deg)}100%{transform:rotate(0)}}
}
"""
CSS = " ".join(line.strip() for line in CSS.strip().splitlines())


# ------------------------------------------------------------------ layout
def head(lang, title, desc, path, alternates, extra=""):
    alts = "".join(f'<link rel="alternate" hreflang="{l}" href="{url(p)}">' for l, p in alternates.items())
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url(path)}">
{alts}
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#000000" media="(prefers-color-scheme: dark)">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Pendel">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url(path)}">
<meta property="og:image" content="{url('icon-512.png')}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="{href('favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="{href('icon-192.png')}" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="{href('apple-touch-icon.png')}">
<style>{CSS}</style>
{extra}
</head>
"""


CUR = ' aria-current="page"'


def top(lang, key):
    c = T[lang]
    links = "".join(
        f'<li><a href="{href(page_path(l, key))}" hreflang="{l}" lang="{l}"'
        f'{CUR if l == lang else ""} title="{e(T[l]["lang_name"])}">{l.upper()}</a></li>'
        for l in LANGS)
    return (f'<body><a class="skip" href="#main">{e(c["skip"])}</a><div class="wrap">'
            f'<header class="top"><a class="brand" href="{href(page_path(lang, "home"))}">'
            f'{pendulum_svg()}<span>Pendel</span></a>'
            f'<nav aria-label="{e(c["lang_label"])}"><ul class="langs">{links}</ul></nav></header>'
            f'<main id="main">')


def bottom(lang):
    c = T[lang]
    items = [("home", "Pendel"), ("privacy", c["nav_privacy"]), ("support", c["nav_support"]), ("intent", c["nav_guide"])]
    nav = "".join(f'<li><a href="{href(page_path(lang, k))}">{e(t)}</a></li>' for k, t in items)
    return (f'</main><footer><nav aria-label="Pendel"><ul>{nav}</ul></nav>'
            f'<p>{e(c["nonaffil"])}</p><p>{e(c["maker"])} © 2026</p></footer></div></body></html>\n')


def alternates_for(key):
    a = {l: page_path(l, key) for l in LANGS}
    a["x-default"] = "" if key == "home" else page_path("en", key)
    return a


# ------------------------------------------------------------------ pages
def home(lang):
    c, h = T[lang], T[lang]["home"]
    ld = {
        "@context": "https://schema.org", "@type": "SoftwareApplication", "name": "Pendel",
        "operatingSystem": "iOS 26 or later", "applicationCategory": "HealthApplication",
        "description": h["desc"], "url": url(page_path(lang, "home")), "inLanguage": LANGS,
        "image": url("icon-512.png"),
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "EUR"},
        "author": {"@type": "Person", "name": "Erik Nielsen"},
    }
    extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>'
    vals = "".join(f'<li><div><h3>{e(t)}</h3><p>{e(p)}</p></div></li>' for t, p in h["values"])
    free = "".join(f"<li>{e(x)}</li>" for x in h["free"])
    plus = "".join(f"<li>{e(x)}</li>" for x in h["plus"])
    body = f"""<div class="hero">
<p class="eyebrow">{e(h['eyebrow'])}</p>
{pendulum_svg(cls="mark", animate=True)}
<h1>{e(h['h1'])}</h1>
<p class="lead">{e(h['lead'])}</p>
<p class="status"><b>{e(c['status'])}</b><span>{e(c['status_sub'])}</span></p>
</div>
<section aria-labelledby="dial-h">
<figure class="shot"><img src="{href('today-week.webp')}" width="804" height="947" alt="{e(h['dial_alt'])}" loading="lazy" decoding="async"></figure>
<h2 id="dial-h">{e(h['dial_h'])}</h2>
<p class="muted">{e(h['dial_p'])}</p>
</section>
<section aria-labelledby="values-h">
<h2 id="values-h">{e(h['values_h'])}</h2>
<ol class="values">{vals}</ol>
<div class="tiers">
<div class="tier"><h3>{e(h['free_h'])}</h3><ul>{free}</ul></div>
<div class="tier plus"><h3>{e(h['plus_h'])}</h3><ul>{plus}</ul></div>
</div>
<p class="note">{e(h['price_note'])}</p>
</section>
<section><p class="safety">{e(c['medical'])}</p></section>"""
    return head(lang, h["title"], h["desc"], page_path(lang, "home"), alternates_for("home"), extra) + top(lang, "home") + body + bottom(lang)


def facts(items):
    return '<dl class="facts">' + "".join(f"<div><dt>{e(t)}</dt><dd>{e(d)}</dd></div>" for t, d in items) + "</dl>"


def privacy(lang):
    c, p = T[lang], T[lang]["privacy"]
    web = facts(p["web"])
    body = f"""<h1>{e(p['h1'])}</h1>
<p class="lead">{e(p['lead'])}</p>
<p class="muted">{e(c['updated'])}: {e(UPDATED[lang])}</p>
<section aria-labelledby="app-h"><h2 id="app-h">{e(p['app_h'])}</h2>{facts(p['app'])}<p class="note"><b>{e(p['label'])}</b></p></section>
<section aria-labelledby="web-h"><h2 id="web-h">{e(p['web_h'])}</h2>{web}</section>
<section aria-labelledby="q-h"><h2 id="q-h">{e(p['contact_h'])}</h2><p>{e(p['contact'])} <a class="mail" href="mailto:{EMAIL}">{EMAIL}</a></p></section>"""
    return head(lang, p["title"], p["desc"], page_path(lang, "privacy"), alternates_for("privacy")) + top(lang, "privacy") + body + bottom(lang)


def support(lang):
    c, s = T[lang], T[lang]["support"]
    body = f"""<h1>{e(s['h1'])}</h1>
<p class="lead">{e(s['lead'])}</p>
<p><a class="mail" href="mailto:{EMAIL}?subject=Pendel">{EMAIL}</a></p>
<p class="muted">{e(s['mail_hint'])}</p>
<section aria-labelledby="faq-h"><h2 id="faq-h">{e(s['faq_h'])}</h2>{facts(s['faq'])}</section>
<section><p class="safety">{e(c['medical'])}</p></section>"""
    return head(lang, s["title"], s["desc"], page_path(lang, "support"), alternates_for("support")) + top(lang, "support") + body + bottom(lang)


def intent(lang):
    c, it = T[lang], T[lang]["intent"]
    items = "".join(
        f'<li><h2>{e(t)}</h2><p class="muted"><span>{e(it["why"])}: </span>{e(w)}</p>'
        f'<p class="ours"><b>{e(it["ours"])}:</b> {e(o)}</p></li>' for t, w, o in it["items"])
    body = f"""<h1>{e(it['h1'])}</h1>
<p class="lead">{e(it['lead'])}</p>
<section><ol class="check">{items}</ol></section>
<section class="cta">{pendulum_svg()}<h2>{e(it['close_h'])}</h2><p class="muted">{e(it['close_p'])}</p>
<p class="status"><b>{e(c['status'])}</b><span>{e(c['status_sub'])}</span></p>
<p><a href="{href(page_path(lang, 'home'))}">{e(it['close_link'])}</a></p></section>
<section><p class="safety">{e(c['medical'])}</p></section>"""
    return head(lang, it["title"], it["desc"], page_path(lang, "intent"), alternates_for("intent")) + top(lang, "intent") + body + bottom(lang)


def root():
    alts = alternates_for("home")
    links = "".join(
        f'<li><a class="big" href="{href(page_path(l, "home"))}" hreflang="{l}" lang="{l}">{e(T[l]["lang_name"])}'
        f'<span>{e(T[l]["home"]["lead"].split(".")[0])}.</span></a></li>' for l in LANGS)
    return (head("en", "Pendel: a calm GLP-1 dose log for iPhone", T["en"]["home"]["desc"], "", alts)
            + f'<body><main class="wrap choose">{pendulum_svg(cls="mark", animate=True, label="Pendel")}'
            + '<h1>Pendel</h1><p class="lead">Your doses, kept.</p>'
            + f'<nav aria-label="Language"><ul>{links}</ul></nav></main></body></html>\n')


def not_found():
    return (head("en", "Not found | Pendel", "This page does not exist.", "404.html", {})
            .replace('<link rel="canonical" href="' + url("404.html") + '">', '<meta name="robots" content="noindex">')
            + f'<body><main class="wrap choose">{pendulum_svg(cls="mark")}<h1>Not found</h1>'
            + f'<p class="lead">This page does not exist.</p><ul>'
            + "".join(f'<li><a class="big" href="{href(page_path(l, "home"))}" lang="{l}">{e(T[l]["lang_name"])}</a></li>' for l in LANGS)
            + '</ul></main></body></html>\n')


def llms():
    h = T["en"]["home"]
    lines = [
        "# Pendel",
        "",
        "> Pendel is a calm log for GLP-1 medicines on iPhone: the person's own schedule, doses, injection sites, weight and side effects. No account, no server, no cloud sync, no analytics. The log is stored in the app and moves with the person's own iPhone backup. It is a log for the person's own records, not a medical device, and it gives no medical or dosing advice. Coming to the App Store in January 2027.",
        "",
        "## Facts",
        "",
        "- Platform: iPhone, iOS 26 or later. Not on the App Store yet; launch planned for January 2027.",
        "- Languages: English, German and Swedish, among others.",
        "- What it logs: doses for weekly pens, daily pens and daily tablets, on the day and time the person's prescriber set; skipped doses; the wait after a tablet as the leaflet describes it; injection sites on a body map; weight; side effects; notes.",
        "- What it does not do: no dose calculator, no suggested amounts, no titration advice, no medical advice. Medicine brand names appear only inside the app's medicine picker.",
        "- Privacy: no account, no Pendel server, no cloud sync, no analytics or advertising SDKs. The log is stored in the app on the device and is included in the person's own iPhone backup, so it comes back on a new iPhone. App Store privacy label: Data Not Collected. Apple Health (weight read and write, protein and water write) only when the person turns it on. Exports (CSV, a PDF summary for the doctor, a share card) only when the person makes them.",
        "- Free for good: logging, reminders, injection sites, full history, weight entry, import from a CSV file and CSV export. The log is never locked; nothing free today moves into Plus later.",
        "- Plus (optional): Lock Screen and Home Screen widgets, a PDF summary for the doctor, trends with weight beside logged doses, Apple Health, protein and water. EUR 29.99 a year with a 7-day free trial, EUR 4.99 a month, or EUR 59.99 once. The App Store shows local prices. The starting price stays for as long as the subscription is kept.",
        "- Maker: Erik Nielsen, an independent developer in Stockholm, Sweden. Pendel is not connected to any medicine maker.",
        f"- Contact: {EMAIL}",
        "",
        "## Pages",
        "",
    ]
    names = {"home": "Home", "privacy": "Privacy", "support": "Support", "intent": "What to look for in a GLP-1 tracker"}
    for l in LANGS:
        for k in ["home", "privacy", "support", "intent"]:
            lines.append(f"- [{names[k]} ({T[l]['lang_name']})]({url(page_path(l, k))})")
    return "\n".join(lines) + "\n"


def robots():
    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User", "anthropic-ai",
            "PerplexityBot", "Perplexity-User", "Google-Extended", "Applebot-Extended", "CCBot", "Bingbot", "Googlebot"]
    out = ["User-agent: *", "Allow: /", ""]
    out += ["# AI crawlers, explicitly allowed"]
    for b in bots:
        out += [f"User-agent: {b}", "Allow: /", ""]
    out += [f"Sitemap: {url('sitemap.xml')}"]
    return "\n".join(out) + "\n"


def sitemap(paths):
    rows = []
    for key in ["home", "privacy", "support", "intent"]:
        for l in LANGS:
            alts = "".join(f'<xhtml:link rel="alternate" hreflang="{a}" href="{url(p)}"/>' for a, p in alternates_for(key).items())
            rows.append(f"<url><loc>{url(page_path(l, key))}</loc><lastmod>2026-12-13</lastmod>{alts}</url>")
    rows.insert(0, f"<url><loc>{url('')}</loc><lastmod>2026-12-13</lastmod></url>")
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def redirect_all():
    """GitHub Pages copy: every page points to its sorkila.com/pendel/ twin (canonical + meta refresh)."""
    global SORKILA, BASE, PREFIX
    legacy = (SORKILA, BASE, PREFIX)
    pages = {}
    SORKILA, BASE = True, SORKILA_BASE
    for l in LANGS:
        for k in ["home", "privacy", "support", "intent"]:
            pages[legacy_path(l, k)] = url(page_path(l, k))
    SORKILA, BASE, PREFIX = legacy
    for f in OUT.rglob("*.html"):
        rel = f.relative_to(OUT).as_posix()
        if rel == "404.html":
            continue
        key = rel[: -len("index.html")]
        target = pages.get(key, SORKILA_BASE + "/")
        t = f.read_text()
        t = re.sub(r'<link rel="alternate" hreflang[^>]*>', "", t)
        t = re.sub(r'<link rel="canonical" href="[^"]*">',
                   f'<link rel="canonical" href="{target}"><meta http-equiv="refresh" content="0;url={target}">', t)
        t = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{target}">', t)
        f.write_text(t)


def legacy_path(lang, key):
    if key == "home":
        return f"{lang}/"
    return f"{lang}/{T[lang]['intent']['slug'] if key == 'intent' else key}/"


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def main():
    if OUT.exists():
        assert OUT.name in ("docs", "pendel"), OUT
        shutil.rmtree(OUT)
    OUT.mkdir()
    if not SORKILA:
        write("index.html", root())
        write("404.html", not_found())
    for l in LANGS:
        write(page_path(l, "home") + "index.html", home(l))
        write(page_path(l, "privacy") + "index.html", privacy(l))
        write(page_path(l, "support") + "index.html", support(l))
        write(page_path(l, "intent") + "index.html", intent(l))
    if not SORKILA:
        write("llms.txt", llms())
        write("robots.txt", "User-agent: *\nAllow: /\n")
        write(".nojekyll", "")
    write("favicon.svg", FAVICON)
    for f in (ROOT / "static").iterdir():
        shutil.copy(f, OUT / f.name)
    if not SORKILA:
        redirect_all()
    if DOMAIN:
        write("CNAME", DOMAIN + "\n")
    # copy-rule guard
    banned = ["—", "!", "Ozempic", "Wegovy", "Mounjaro", "Zepbound", "Rybelsus", "Saxenda", "Victoza", "Trulicity",
              "Foundayo", "nothing leaves", "stays on this iPhone", "bleibt auf diesem iPhone", "stannar på den här iPhonen", "lose weight", "abnehmen mit", "gå ner i vikt"]
    for f in OUT.rglob("*"):
        if f.suffix in (".html", ".txt", ".xml"):
            txt = f.read_text()
            vis = txt.replace("<!doctype", "").replace("<!--", "")
            for b in banned:
                if b.lower() in vis.lower():
                    raise SystemExit(f"copy rule broken: {b!r} in {f.relative_to(OUT)}")
    print(f"built {sum(1 for _ in OUT.rglob('*.html'))} pages for {BASE}")


if __name__ == "__main__":
    main()
