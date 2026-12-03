"""Generate static, crawlable pages. Python is only used when editing or publishing."""
import json
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8-sig"))
COPY = json.loads((ROOT / "content.json").read_text(encoding="utf-8-sig"))
BASE = CONFIG["base_url"].rstrip("/") + "/"
parsed = urlsplit(BASE)
if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment:
    raise ValueError("base_url must be the HTTPS deployment root")
PLAY = escape(CONFIG["play_url"], quote=True)
EMAIL = escape(CONFIG["support_email"], quote=True)
LANGUAGES = {"uk": "Українська", "en": "English", "ru": "Русский"}
PAGES = ("", "privacy.html", "terms.html")


def w(path, contents):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents + "\n", encoding="utf-8")


def icon(name):
    return f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><use href="../assets/icons.svg#{name}"></use></svg>'


def language_switch(lang, page, label):
    links = "".join(
        f'<a href="../{code}/{page}" lang="{code}" hreflang="{code}" data-language'
        + (' aria-current="true"' if code == lang else '')
        + f'>{name}</a>'
        for code, name in LANGUAGES.items()
    )
    return f'<nav class="languages" aria-label="{escape(label)}">{links}</nav>'


def brand(href):
    return f'<a href="{href}" class="brand"><img src="../assets/icon.webp" alt="" width="36" height="36">Trako</a>'


def heading(label, title):
    return f'<p class="eyebrow">{escape(label)}</p><h2>{escape(title)}</h2>'


def button(label, href, kind="primary", symbol=None):
    return f'<a class="button {kind}" href="{href}">{icon(symbol) if symbol else ""}{escape(label)}</a>'


def head(lang, page, title, description):
    url = escape(BASE + lang + "/" + page, quote=True)
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{code}" href="{escape(BASE + code + "/" + page, quote=True)}">'
        for code in LANGUAGES
    )
    default = escape(BASE if not page else BASE + "uk/" + page, quote=True)
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#0a0d12">
<title>{escape(title)}</title>
<meta name="description" content="{escape(description, quote=True)}">
<link rel="canonical" href="{url}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{default}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Trako">
<meta property="og:locale" content="{ {'uk':'uk_UA','en':'en_US','ru':'ru_RU'}[lang]}">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(description, quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{escape(BASE + 'assets/hero.webp', quote=True)}">
<link rel="icon" href="../assets/icon.webp" type="image/webp">
<link rel="stylesheet" href="../assets/site.css">
<script defer src="../assets/site.js"></script>
</head>
<body>'''


def header(lang, page, c):
    nav = "".join(f'<a href="./#{anchor}">{escape(label)}</a>' for anchor, label in zip(("how", "promotion", "faq"), c["nav"]))
    return f'''<a class="skip" href="#main">{escape(c['skip'])}</a>
<header class="header"><div class="container topbar">{brand('./')}
<nav class="primary-nav" aria-label="Trako">{nav}</nav>
{language_switch(lang, page, c['language'])}</div></header>'''


def footer(lang, page, c):
    f = c["footer"]
    return f'''<footer class="footer"><div class="container footer-grid">
{brand('./')}{language_switch(lang, page, c['language'])}
<nav class="footer-links" aria-label="Trako">
<a href="{PLAY}">Google Play</a>
<a href="privacy.html">{escape(f[0])}</a>
<a href="terms.html">{escape(f[1])}</a>
<a href="mailto:{EMAIL}">{escape(f[2])}</a>
</nav><a class="email" href="mailto:{EMAIL}">{EMAIL}</a></div></footer></body></html>'''


def field(kind, name, label, error, hint=""):
    label = escape(label)
    if kind == "textarea":
        control = f'<textarea id="{name}" name="{name}" rows="3" maxlength="1000"></textarea>'
    else:
        extra = 'inputmode="url" autocapitalize="off" spellcheck="false" maxlength="900"' if kind == "url" else f'autocomplete="{ "name" if name == "name" else "country-name" }" maxlength="100"'
        described = f'{name}-hint ' if hint else ''
        control = f'<input id="{name}" name="{name}" type="{kind}" {extra} required aria-describedby="{described}{name}-error" data-error="{escape(error, quote=True)}">'
    help_text = f'<small id="{name}-hint">{escape(hint)}</small>' if hint else ""
    error_text = f'<small class="field-error" id="{name}-error"></small>' if kind != "textarea" else ""
    return f'<div class="field"><label for="{name}">{label}</label>{control}{help_text}{error_text}</div>'


def landing(lang, c):
    h, how, places, p, examples, steps, f, faq, d = (c[k] for k in ("hero", "how", "places", "promo", "examples", "steps", "form", "faq", "download"))
    features = "".join(f'<li>{icon(i)}<div><h3>{escape(t)}</h3><p>{escape(s)}</p></div></li>' for i, (t, s) in zip(("camera", "target", "bell"), c["features"]))
    contexts = "".join(f'''<article class="place"><img src="../assets/{image}.webp" alt="{escape(alt)}" loading="lazy" width="600" height="400"><div><h3>{escape(t)}</h3><p>{escape(s)}</p></div></article>''' for image, (t, s, alt) in zip(("hero", "queue-day", "warehouse", "port"), c["contexts"]))
    videos = "".join(f'''<article class="example"><div class="example-art" style="--thumb:url('../assets/{image}.webp')">{icon('play')}</div><h3>{escape(t)}</h3><p>{escape(examples[2])}</p></article>''' for image, t in zip(("warehouse", "queue-day", "queue-night"), examples[3]))
    step_list = "".join(f'<li><span>{escape(s)}</span></li>' for s in steps[2])
    questions = "".join(f'<details><summary>{escape(q)}</summary><p>{escape(a)}</p></details>' for q, a in faq[1])
    promo_steps = "".join(f'<li>{icon(i)}{escape(t)}</li>' for i, t in zip(("camera", "play", "mail"), p[5:]))
    fields = field("text", "name", f[3], f[15]) + field("text", "country", f[4], f[15]) + field("url", "video", f[5], f[14], f[7]) + field("textarea", "message", f[6], "")
    form_config = " ".join(f'data-{k}="{escape(v, quote=True)}"' for k,v in {
        "email":CONFIG["support_email"], "subject":f[16], "draft":f[13], "copied":f[11], "copy-failed":f[12]
    }.items())

    return head(lang, "", c["title"], c["description"]) + header(lang, "", c) + f'''
<main id="main">
<section class="hero" aria-labelledby="hero-title">
<img class="hero-image" src="../assets/hero.webp" alt="{escape(h[5])}" width="1600" height="800" fetchpriority="high">
<div class="container hero-content">
<h1 id="hero-title">{escape(h[0])} <span>{escape(h[1])}</span></h1>
<p>{escape(h[2])}</p>
<div class="actions">{button(h[3], PLAY, symbol='play')}{button(h[4], '#promotion', 'secondary', 'gift')}</div>
</div>
</section>
<section class="section container how" id="how">
<div class="how-copy">{heading(how[0], how[1])}<p class="intro">{escape(how[2])}</p><ul class="feature-list">{features}</ul></div>
<figure class="phone-stage"><img src="../assets/screen-{lang}.webp" width="486" height="1080" loading="lazy" alt="{escape(how[3])}"></figure>
</section>
<section class="section container" id="places">
{heading(places[0], places[1])}<div class="places-grid">{contexts}</div>
</section>
<section class="section container" id="promotion">
<div class="promotion-card"><div>{heading(p[0], p[1])}<p class="reward">{escape(p[2])}</p>
<p class="intro">{escape(p[3])}</p><ul class="promo-steps">{promo_steps}</ul>{button(p[4], '#entry', symbol='gift')}</div>
<div class="promo-art" aria-hidden="true">{icon('play')}{icon('gift')}</div></div>
</section>
<section class="section container" id="examples">
{heading(examples[0], examples[1])}<div class="examples-grid">{videos}</div>
</section>
<section class="section container participation" id="entry">
<div class="steps">{heading(steps[0], steps[1])}<ol>{step_list}</ol></div>
<div class="form-card">
{heading(f[0], f[1])}<p class="intro">{escape(f[2])}</p>
<form id="entry-form" action="mailto:{EMAIL}" method="post" enctype="text/plain" {form_config}>
<div class="fields">{fields}</div>
<button class="button primary" type="submit">{icon('mail')}{escape(f[8])}</button>
<p id="form-status" class="form-status" role="status"></p>
</form>
<p class="fallback">{escape(f[9])}</p>
<div class="copy-row"><a class="email" href="mailto:{EMAIL}">{EMAIL}</a><button type="button" id="copy-email" class="button secondary">{escape(f[10])}</button></div>
<p id="copy-status" class="form-status" role="status"></p>
</div>
</section>
<section class="section container faq" id="faq"><h2>{escape(faq[0])}</h2><div>{questions}</div></section>
<section class="section container download" id="download"><div>
<img src="../assets/icon.webp" width="64" height="64" alt="" loading="lazy">
<div><h2>{escape(d[0])}</h2><p>{escape(d[1])}</p></div>
{button(d[2], PLAY, symbol='play')}
</div></section></main>
''' + footer(lang, "", c)


def legal(lang, c, page, kind, heading_index):
    title = c["footer"][heading_index]
    sections = []
    for i, (label, body) in enumerate(c[kind]):
        paragraph = escape(body)
        if kind == "privacy" and i == 3:
            paragraph = f'<a href="{escape(CONFIG["app_privacy_url"], quote=True)}">{paragraph}</a>'
        sections.append(f'<section><h2>{escape(label)}</h2><p>{paragraph}</p></section>')
    return head(lang, page, f"{title} — Trako", c[kind][0][1]) + header(lang, page, c) + f'''
<main id="main" class="container legal">
<a href="./">{escape(c['footer'][3])}</a>
<h1>{escape(title)}</h1>
{"".join(sections)}
<a class="email" href="mailto:{EMAIL}">{EMAIL}</a>
</main>''' + footer(lang, page, c)


def main():
    for lang, c in COPY.items():
        w(lang + "/index.html", landing(lang, c))
        w(lang + "/privacy.html", legal(lang, c, "privacy.html", "privacy", 0))
        w(lang + "/terms.html", legal(lang, c, "terms.html", "terms", 1))

    alternates = "".join(f'<link rel="alternate" hreflang="{code}" href="{escape(BASE + code + "/", quote=True)}">' for code in LANGUAGES)
    w("index.html", f'''<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(COPY["uk"]["title"])}</title>
<meta name="description" content="{escape(COPY["uk"]["description"], quote=True)}">
<link rel="canonical" href="{escape(BASE, quote=True)}">
{alternates}<link rel="alternate" hreflang="x-default" href="{escape(BASE, quote=True)}">
<link rel="stylesheet" href="assets/site.css"><script src="assets/redirect.js"></script></head>
<body><main class="container legal"><h1>Trako</h1><nav class="languages" aria-label="Мова сайту">
<a href="uk/" lang="uk">Українська</a><a href="en/" lang="en">English</a><a href="ru/" lang="ru">Русский</a>
</nav></main></body></html>''')
    urls = []
    for page in PAGES:
        for lang in LANGUAGES:
            links = "".join(f'<xhtml:link rel="alternate" hreflang="{code}" href="{escape(BASE + code + "/" + page, quote=True)}"/>' for code in LANGUAGES)
            default = escape(BASE if not page else BASE + "uk/" + page, quote=True)
            links += f'<xhtml:link rel="alternate" hreflang="x-default" href="{default}"/>'
            urls.append(f'<url><loc>{escape(BASE + lang + "/" + page)}</loc>{links}</url>')
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>")
    w("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml")
    (ROOT / ".nojekyll").touch()


if __name__ == "__main__":
    main()
