"""Generate static, crawlable pages. Python is only used when editing or publishing."""
import json
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / "site.config.json").read_text(encoding="utf-8-sig"))
COPY = json.loads((ROOT / "content.json").read_text(encoding="utf-8-sig"))
CAMPAIGN = json.loads((ROOT / "campaign.json").read_text(encoding="utf-8-sig"))
CAMPAIGN_COPY = json.loads((ROOT / "campaign-content.json").read_text(encoding="utf-8-sig"))
CONSENT_COPY = json.loads((ROOT / "analytics-content.json").read_text(encoding="utf-8-sig"))
PLATFORMS = CAMPAIGN["platforms"]
BASE = CONFIG["base_url"].rstrip("/") + "/"
parsed = urlsplit(BASE)
if parsed.scheme != "https" or not parsed.netloc or parsed.query or parsed.fragment:
    raise ValueError("base_url must be the HTTPS deployment root")
PLAY = escape(CONFIG["play_url"], quote=True)
EMAIL = escape(CONFIG["support_email"], quote=True)
LANGUAGES = {
    "uk": ("Українська", "UA"), "en": ("English", "US"), "pl": ("Polski", "PL"),
    "de": ("Deutsch", "DE"), "ro": ("Română", "RO"), "tr": ("Türkçe", "TR"),
    "bg": ("Български", "BG"), "cs": ("Čeština", "CZ"), "sk": ("Slovenčina", "SK"),
    "hu": ("Magyar", "HU"), "lt": ("Lietuvių", "LT"), "ru": ("Русский", "RU"),
    "es": ("Español", "ES"), "fr": ("Français", "FR"), "it": ("Italiano", "IT"),
    "nl": ("Nederlands", "NL"), "kk": ("Қазақша", "KZ"), "be": ("Беларуская", "BY"),
    "lv": ("Latviešu", "LV"), "ro-MD": ("Română (Moldova)", "MD"),
}
PAGES = ("", "privacy.html", "terms.html")

def campaign_copy(lang):
    source = lang.split("-")[0]
    localized = CAMPAIGN_COPY[source]
    context = dict(CAMPAIGN, platform_names=", ".join(p["name"] for p in PLATFORMS),
                   review=localized["review"], schedule_status=localized["schedule_status"])

    def format_values(value):
        if isinstance(value, str):
            return value.format_map(context)
        if isinstance(value, list):
            return [format_values(item) for item in value]
        return {k: format_values(v) for k, v in value.items()}

    result = format_values(COPY[source] | localized)
    regional_faq = CAMPAIGN_COPY.get(lang, {}).get("video_removal_faq")
    if regional_faq:
        result["faq"][1][3] = regional_faq
    return result


def w(path, contents):
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents + "\n", encoding="utf-8")


def icon(name):
    return f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><use href="../assets/icons.svg#{name}"></use></svg>'


def language_switch(lang, page, label):
    links = "".join(
        f'<a href="../{code.lower()}/{page}" lang="{code}" hreflang="{code}" data-language'
        + (' aria-current="true"' if code == lang else '')
        + f'>{name}</a>'
        for code, (name, _) in LANGUAGES.items()
    )
    current = LANGUAGES[lang][0]
    return (f'<details class="languages"><summary aria-label="{escape(label, quote=True)}: {escape(current, quote=True)}">'
            f'{icon("globe")} {escape(current)}</summary>'
            f'<nav class="language-menu" aria-label="{escape(label, quote=True)}">{links}</nav></details>')


def brand(href):
    return f'<a href="{href}" class="brand"><img src="../assets/icon.webp" alt="" width="36" height="36">Trako</a>'


def heading(label, title):
    return f'<p class="eyebrow">{escape(label)}</p><h2>{escape(title)}</h2>'


def button(label, href, kind="primary", symbol=None):
    return f'<a class="button {kind}" href="{href}">{icon(symbol) if symbol else ""}{escape(label)}</a>'


def head(lang, page, title, description):
    url = escape(BASE + lang.lower() + "/" + page, quote=True)
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{code}" href="{escape(BASE + code.lower() + "/" + page, quote=True)}">'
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
<meta property="og:locale" content="{lang.split('-')[0]}_{LANGUAGES[lang][1]}">
<meta property="og:title" content="{escape(title, quote=True)}">
<meta property="og:description" content="{escape(description, quote=True)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{escape(BASE + 'assets/hero.webp', quote=True)}">
<link rel="icon" href="../assets/icon.webp" type="image/webp">
<link rel="stylesheet" href="../assets/site.css">
<meta name="referrer" content="strict-origin">
<meta name="trako-ga4" content="{escape(CONFIG["ga4_measurement_id"], quote=True)}">
<script type="module" src="../assets/analytics.js"></script>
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
    settings, message, accept, decline = map(escape, CONSENT_COPY[lang])
    return f'''<footer class="footer"><div class="container footer-grid">
{brand('./')}{language_switch(lang, page, c['language'])}
<nav class="footer-links" aria-label="Trako">
<a href="{PLAY}">Google Play</a>
<a href="privacy.html">{escape(f[0])}</a>
<a href="terms.html">{escape(f[1])}</a>
<a href="mailto:{EMAIL}">{escape(f[2])}</a>
</nav><a class="email" href="mailto:{EMAIL}">{EMAIL}</a>
<button id="analytics-settings" type="button" class="button secondary" hidden>{settings}</button>
</div></footer>
<aside id="analytics-consent" aria-labelledby="analytics-consent-title" hidden>
<h2 id="analytics-consent-title">{settings}</h2><p>{message}</p>
<div class="actions">
<button type="button" class="button secondary" data-analytics-decline>{decline}</button>
<button type="button" class="button primary" data-analytics-accept>{accept}</button>
</div></aside></body></html>'''


def field(kind, name, label, error="", hint="", options=()):
    described = f'{name}-hint ' if hint else ''
    validation = f'required aria-describedby="{described}{name}-error" data-error="{escape(error, quote=True)}"'
    if kind == "select":
        choices = "".join(f'<option value="{escape(value, quote=True)}">{escape(text)}</option>' for value, text in options)
        control = f'<select id="{name}" name="{name}" {validation}>{choices}</select>'
    elif kind == "url":
        control = f'<input id="{name}" name="{name}" type="url" inputmode="url" autocapitalize="off" spellcheck="false" maxlength="900" {validation}>'
    else:
        control = f'<input id="{name}" name="{name}" type="text" autocomplete="name" maxlength="100">'
    help_text = f'<small id="{name}-hint">{escape(hint)}</small>' if hint else ""
    error_text = f'<small class="field-error" id="{name}-error"></small>' if error else ""
    return f'<div class="field"><label for="{name}">{escape(label)}</label>{control}{help_text}{error_text}</div>'


def disclosure(c):
    title = c["disclosure"]
    links = " · ".join(f'<a href="{escape(p["policy"], quote=True)}" data-analytics-event="social_link_click" data-analytics-id="{escape(p["id"], quote=True)}">{escape(p["name"])}</a>' for p in PLATFORMS)
    return f'<section class="disclosure" id="disclosure"><h2>{escape(title)}</h2><p>{links}</p></section>'


def landing(lang, c):
    h, how, places, p, examples, steps, f, faq, d = (c[k] for k in ("hero", "how", "places", "promo", "examples", "steps", "form", "faq", "download"))
    features = "".join(f'<li>{icon(i)}<div><h3>{escape(t)}</h3><p>{escape(s)}</p></div></li>' for i, (t, s) in zip(("camera", "target", "bell"), c["features"]))
    contexts = "".join(f'''<article class="place"><img src="../assets/{image}.webp" alt="{escape(alt)}" loading="lazy" width="600" height="400"><div><h3>{escape(t)}</h3><p>{escape(s)}</p></div></article>''' for image, (t, s, alt) in zip(("hero", "queue-day", "warehouse", "port"), c["contexts"]))
    videos = "".join(f'''<article class="example"><div class="example-art" style="--thumb:url('../assets/{image}.webp')">{icon(symbol)}</div><h3>{escape(t)}</h3><p>{escape(storyboard)}</p></article>'''
                     for image, symbol, (t, storyboard) in zip(("hero", "queue-day", "queue-night"),
                                                              ("camera", "target", "bell"), examples[2]))
    step_list = "".join(f'<li><div>{icon(symbol)}<h3>{escape(title)}</h3><p>{escape(detail)}</p></div></li>'
                        for symbol, (title, detail) in zip(("camera", "play", "target", "mail"), steps[2]))
    question_ids = ("video_requirements", "platforms", "views", "video_removal", "reward", "play_review")
    questions = "".join(f'<details data-analytics-id="{key}"><summary>{escape(q)}</summary><p>{escape(a)}</p></details>'
                        for key, (q, a) in zip(question_ids, faq[1], strict=True))
    promo_steps = "".join(f'<li>{icon(i)}{escape(t)}</li>' for i, t in zip(("camera", "play", "mail"), c["highlights"]))
    fields = c["fields"]
    options = [("", fields["select"]), *((p["id"], p["name"]) for p in PLATFORMS)]
    form_fields = "".join((
        field("select", "platform", fields["platform"], fields["platform_error"], options=options),
        field("url", "video", f[5], fields["link_error"], f[7]),
        field("text", "name", fields["name"]),
    ))
    hosts = {p["id"]: p["hosts"] for p in PLATFORMS}
    form_config = " ".join(f'data-{k}="{escape(v, quote=True)}"' for k,v in {
        "email":CONFIG["support_email"], "subject":f[16], "draft":f[13], "copied":f[11], "copy-failed":f[12],
        "hosts":json.dumps(hosts),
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
<figure class="phone-stage">{screen_image(lang, c, how)}</figure>
</section>
<section class="section container" id="places">
{heading(places[0], places[1])}<div class="places-grid">{contexts}</div>
</section>
<section class="section container" id="promotion">
<div class="promotion-card"><div><p class="campaign-badge">{escape(c['badge'])}</p>
<h2>{escape(p[1])} <span class="reward">{escape(p[2])}</span></h2>
<p class="intro">{escape(c['offer'])}</p><ul class="promo-steps">{promo_steps}</ul>
<p class="campaign-status" id="campaign-rules">{escape(c['rules'])}</p>
<div class="actions">{button(p[4], '#entry', symbol='gift')}{button(c['terms_link'], 'terms.html', 'secondary')}</div></div>
<div class="promo-art" aria-hidden="true">{icon('play')}{icon('gift')}</div></div>
</section>
<section class="section container" id="examples">
{heading(examples[0], examples[1])}<div class="examples-grid">{videos}</div>
</section>
<section class="section container participation" id="entry">
<div class="steps">{heading(steps[0], steps[1])}<ol>{step_list}</ol></div>
<div class="form-card">
{heading(f[0], f[1])}<p class="intro">{escape(fields['instructions'])}</p>
<form id="entry-form" action="./" method="post" {form_config}>
<div class="fields campaign-fields">{form_fields}</div>
<button class="button primary" type="submit" disabled>{icon('mail')}{escape(f[8])}</button>
<p id="form-status" class="form-status" role="status"></p>
</form>
<p class="review-note">{escape(c['review'])}</p>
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
        if kind == "privacy" and i == len(c[kind]) - 1:
            paragraph = f'<a href="{escape(CONFIG["app_privacy_url"], quote=True)}" data-analytics-id="app_privacy">{paragraph}</a>'
        sections.append(f'<section><h2>{escape(label)}</h2><p>{paragraph}</p></section>')
    if kind == "privacy":
        settings, message, _, _ = map(escape, CONSENT_COPY[lang])
        sections.append(f'<section><h2>{settings}</h2><p>{message}</p></section>')
    if kind == "terms":
        sections.insert(4, disclosure(c))
        sections.append(f'<p><a href="privacy.html">{escape(c["footer"][0])}</a></p>')
    description = c["offer"] if kind == "terms" else c[kind][0][1]
    return head(lang, page, f"{title} — Trako", description) + header(lang, page, c) + f'''
<main id="main" class="container legal"{' data-campaign-rules' if kind == 'terms' else ''}>
<a href="./">{escape(c['footer'][3])}</a>
<h1>{escape(title)}</h1>
{"".join(sections)}
<a class="email" href="mailto:{EMAIL}">{EMAIL}</a>
</main>''' + footer(lang, page, c)


def screen_image(lang, c, how):
    asset = "screen-" + lang.split("-")[0] + ".webp"
    if (ROOT / "assets" / asset).is_file():
        return f'<img src="../assets/{asset}" loading="lazy" alt="{escape(how[3], quote=True)}">'
    return f'<img src="../assets/queue-day.webp" loading="lazy" alt="{escape(c["contexts"][1][2], quote=True)}">'


def main():
    for lang in LANGUAGES:
        c = campaign_copy(lang)
        directory = lang.lower()
        w(directory + "/index.html", landing(lang, c))
        w(directory + "/privacy.html", legal(lang, c, "privacy.html", "privacy", 0))
        w(directory + "/terms.html", legal(lang, c, "terms.html", "terms", 1))

    alternates = "".join(f'<link rel="alternate" hreflang="{code}" href="{escape(BASE + code.lower() + "/", quote=True)}">' for code in LANGUAGES)
    entries = "".join(f'<a href="{code.lower()}/" lang="{code}" hreflang="{code}" data-entry-language>{escape(name)}</a>'
                      for code, (name, _) in LANGUAGES.items())
    default_copy = campaign_copy("uk")
    w("index.html", f'''<!doctype html>
<html lang="uk"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(default_copy["title"])}</title>
<meta name="description" content="{escape(default_copy["description"], quote=True)}">
<link rel="canonical" href="{escape(BASE, quote=True)}">
{alternates}<link rel="alternate" hreflang="x-default" href="{escape(BASE, quote=True)}">
<link rel="stylesheet" href="assets/site.css"><script type="module" src="assets/redirect.js"></script></head>
<body><main class="container legal"><h1>Trako</h1><nav class="language-index" aria-label="Мова сайту">
{entries}
</nav></main></body></html>''')
    urls = []
    for page in PAGES:
        for lang in LANGUAGES:
            links = "".join(f'<xhtml:link rel="alternate" hreflang="{code}" href="{escape(BASE + code.lower() + "/" + page, quote=True)}"/>' for code in LANGUAGES)
            default = escape(BASE if not page else BASE + "uk/" + page, quote=True)
            links += f'<xhtml:link rel="alternate" hreflang="x-default" href="{default}"/>'
            urls.append(f'<url><loc>{escape(BASE + lang.lower() + "/" + page)}</loc>{links}</url>')
    w("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>")
    w("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml")
    (ROOT / ".nojekyll").touch()


if __name__ == "__main__":
    main()

