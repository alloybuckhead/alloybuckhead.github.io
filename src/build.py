#!/usr/bin/env python3
"""Static site builder for Alloy Personal Training Buckhead.

Usage: python3 src/build.py   (run from the repo root)
Reads src/site.json and src/posts.json, writes the site to the repo root:
index.html, blog/index.html, blog/<slug>/index.html, sitemap.xml, robots.txt,
404.html, style.css, CNAME (if custom_domain set), .nojekyll.

To add a post: insert a new object at the TOP of src/posts.json, then rebuild.
"""
import json, os, shutil, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
S = json.load(open(os.path.join(SRC, "site.json")))
POSTS = json.load(open(os.path.join(SRC, "posts.json")))
POSTS.sort(key=lambda p: p["date"], reverse=True)
PAGES = json.load(open(os.path.join(SRC, "pages.json")))

BASE = ("https://" + S["custom_domain"]) if S.get("custom_domain") else S["base_url"].rstrip("/")
e = lambda t: html.escape(str(t), quote=True)


def fmt(d):
    dt = datetime.date.fromisoformat(d)
    return dt.strftime("%B ") + str(dt.day) + dt.strftime(", %Y")


def excerpt(p):
    return p.get("dek") or next((b["p"] for b in p["body"] if "p" in b), "")


def book(campaign):
    """Booking link tagged so GoHighLevel shows which page/button the lead came from."""
    sep = "&" if "?" in S["booking_url"] else "?"
    return f"{S['booking_url']}{sep}utm_source=alloybuckhead.com&utm_medium=website&utm_campaign={campaign}"


def guide(campaign):
    """Link to the Longevity Strength Guide page, tagged so GoHighLevel shows where the lead came from."""
    return f"/guide/?utm_source=alloybuckhead.com&utm_medium=website&utm_campaign={campaign}"


def guide_cta(campaign, cls="post-cta guide-cta"):
    return (f'<div class="{cls}"><div><b>Free: The Longevity Strength Guide</b>'
            f'<p>Simple strength habits to stay strong, steady and independent for decades.</p></div>'
            f'<a class="btn" href="{guide(campaign)}">Get the Free Guide</a></div>')


def studio_video():
    return ('<video class="tour" controls playsinline preload="metadata" poster="/media/studio-tour-poster.jpg" '
            'aria-label="Inside Alloy Personal Training Buckhead">'
            '<source src="/media/studio-tour.mp4" type="video/mp4"></video>')


def booking_embed(campaign, heading="Book your free first session + InBody scan"):
    """The GoHighLevel booking calendar right on the page, so visitors can book wherever they are."""
    return (f'<div class="book-embed"><h2>{e(heading)}</h2><p>Pick a time below. Prefer to talk first? '
            f'Call or text <a href="tel:{e(S["phone_e164"])}">{e(S["phone"])}</a>.</p>'
            f'<iframe src="{e(book(campaign))}" loading="lazy" style="width:100%;min-height:760px;border:none;overflow:hidden" '
            f'scrolling="no" id="booking-{e(campaign)}" title="Book your free first session"></iframe>'
            f'<script src="{S["form_host"]}/js/form_embed.js" defer></script></div>')


RELATED = [
    (("new year", "resolution", "2027", "goals you", "stick with", "motivation"), "new-year-strength-training-buckhead"),
    (("glp", "weight loss", "lose weight", "losing fat"), "keep-muscle-while-losing-weight-glp1-buckhead"),
    (("menopause",), "menopause-strength-training-buckhead"),
    (("bone",), "bone-density-osteoporosis-strength-training-buckhead"),
    (("balance", "fall", "steady"), "balance-fall-prevention-training-buckhead"),
    (("pain", "injur", "knee", "shoulder", "soreness"), "training-around-pain-or-injury-buckhead"),
    (("body composition", "inbody", "protein", "first session"), "free-first-session-inbody-scan-buckhead"),
    (("women", "moms", "mother"), "personal-training-women-over-50-buckhead"),
    (("senior", "older", "50", "60", "70", "longevity", "aging", "grip", "squat", "floor"), "strength-training-for-seniors-atlanta"),
]


def related_page(p):
    text = (p["title"] + " " + p.get("dek", "") + " " + p["category"]).lower()
    slug = next((s for keys, s in RELATED if any(k in text for k in keys)), "small-group-personal-training-buckhead")
    return next(x for x in PAGES if x["slug"] == slug)


def ga4():
    gid = S.get("ga4_id")
    if not gid:
        return ""
    return (f'<script async src="https://www.googletagmanager.com/gtag/js?id={e(gid)}"></script>'
            f'<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments)}}gtag("js",new Date());gtag("config","{e(gid)}");'
            'document.addEventListener("click",function(ev){var a=ev.target.closest&&ev.target.closest("a");if(!a)return;var h=a.getAttribute("href")||"";'
            'if(h.indexOf("/widget/booking/")>-1||h.indexOf("/book")===0)gtag("event","booking_click",{link_url:h});'
            'else if(h.indexOf("tel:")===0)gtag("event","phone_click");else if(h.indexOf("sms:")===0)gtag("event","text_click");});'
            'window.addEventListener("message",function(m){try{var d=typeof m.data==="string"?m.data:JSON.stringify(m.data);'
            'if(/form-submit|formSubmit|appointment|booking/i.test(d))gtag("event","generate_lead",{method:"ghl_embed"});}catch(_){}});</script>')


def offer_active():
    o = S.get("offer")
    return bool(o) and datetime.date.today().isoformat() <= o["ends"]


def offer_bar():
    if not offer_active():
        return ""
    o = S["offer"]
    end = datetime.date.fromisoformat(o["ends"])
    return (f'<div class="offerbar" data-ends="{e(o["ends"])}"><div class="wrap"><span>{e(o["text"])} '
            f'Ends {end.strftime("%B")} {end.day}.</span>{ext(book("offer-bar"), "Claim It", "btn sm")}</div></div>'
            '<script>(function(){var b=document.querySelector(".offerbar");if(b&&new Date()>new Date(b.dataset.ends+"T23:59:59-05:00"))b.remove();})();</script>')


def rating(cls="rating"):
    r = S.get("rating")
    if not r: return ""
    return f'<a class="{cls}" href="{e(S["maps_url"])}" target="_blank" rel="noopener"><span class="stars">★★★★★</span> <b>{e(r["stars"])}</b> on Google · {r["count"]} reviews</a>'


def hours_html():
    return "".join(f"<span><b>{e(d)}</b> {e(h)}</span>" for d, h in S.get("hours", []))


def reviews_section(campaign, n=3):
    rv = S.get("reviews", [])[:n]
    if not rv: return ""
    cards = "".join(f'<figure class="review"><div class="stars">★★★★★</div><blockquote>“{e(r["text"])}”</blockquote><figcaption>{e(r["name"])} · Google review</figcaption></figure>' for r in rv)
    return f"""<section class="reviews-sec"><div class="wrap">
    <div class="sec-head"><div class="kicker">What members say</div><h2>Rated {e(S['rating']['stars'])} by {S['rating']['count']} Google reviewers.</h2></div>
    <div class="reviews">{cards}</div>
    <div style="margin-top:28px;display:flex;gap:12px;flex-wrap:wrap">{ext(book(campaign), 'Book Your Free First Session')}{ext(S['maps_url'], 'Read all Google reviews', 'btn ghost dark')}</div>
  </div></section>"""


def ext(url, label, cls="btn"):
    return f'<a class="{cls}" href="{e(url)}" target="_blank" rel="noopener">{label}</a>'


def page(title, desc, path, body, jsonld=None, og_type="website"):
    canon = BASE + path
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>' if jsonld else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(canon)}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canon)}">
<meta property="og:site_name" content="{e(S['name'])}">
<meta name="twitter:card" content="summary">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' fill='%23EBE821'/%3E%3Ctext x='16' y='23' font-family='Arial' font-weight='900' font-size='20' text-anchor='middle' fill='%23221E1F'%3EA%3C/text%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;800;900&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">
<link rel="alternate" type="application/rss+xml" title="{e(S['name'])} Blog" href="/feed.xml">
{ld}
{ga4()}
</head>
<body>
{offer_bar()}<div class="topbar"><div class="wrap">{rating("rating top")}<span>{e(S['street'])} · Buckhead, Atlanta, GA</span><a href="tel:{e(S['phone_e164'])}">{e(S['phone'])}</a></div></div>
<header class="nav"><div class="wrap">
  <a class="brand" href="/"><span class="brand-mark">A</span><span class="brand-name">Alloy Personal Training<small>Buckhead</small></span></a>
  <nav class="links"><a href="/">Home</a><a href="/blog/">Blog</a><a href="/free-first-session-inbody-scan-buckhead/">Free Session + InBody</a><a href="/guide/">Free Guide</a><a href="/#visit">Visit</a>{ext(book('nav'), 'Free Session', 'btn sm')}</nav>
</div></header>
{body}
<footer><div class="wrap">
  <div>© {datetime.date.today().year} {e(S['name'])} · {e(S['street'])}, {e(S['city'])}, {e(S['region'])} {e(S['postal'])} · <a href="tel:{e(S['phone_e164'])}">{e(S['phone'])}</a></div>
  <div class="foot-links"><b>Training</b>{''.join(f'<a href="/{e(x["slug"])}/">{e(x["nav"])}</a>' for x in PAGES if x.get("group")!="Programs")}</div>
  <div class="foot-links"><b>Programs</b>{''.join(f'<a href="/{e(x["slug"])}/">{e(x["nav"])}</a>' for x in PAGES if x.get("group")=="Programs")}</div>
  <div class="foot-links"><b>Areas we serve</b><span>{" · ".join(AREAS)}</span><a href="/areas-we-serve/">All areas we serve</a><a href="/privacy/">Privacy policy</a></div>
  <div class="disc">Blog content is for general education and isn't medical advice. Talk with your doctor before starting a new exercise or nutrition program.<br><br>{e(S['name'])} is an independently owned and operated Alloy franchise.</div>
</div></footer>
<div class="sticky-cta">{ext(book('sticky-mobile'), 'Free Session')}<a class="btn ghost" href="sms:{e(S['phone_e164'])}">Text Us</a><a class="btn ghost" href="tel:{e(S['phone_e164'])}">Call</a></div>
</body>
</html>
"""


def read_min(p):
    words = sum(len((b.get("p") or b.get("h") or " ".join(b.get("ul", []))).split()) for b in p["body"])
    return max(2, round(words / 220))


def card(p):
    return f"""<a class="post-card" data-cat="{e(p['category'])}" href="/blog/{e(p['slug'])}/"><div class="bar"></div><div class="body">
    <span class="tag">{e(p['category'])} · {read_min(p)} min read · {fmt(p['date'])}</span>
    <h3>{e(p['title'])}</h3><p>{e(excerpt(p))}</p><span class="more">Read post →</span></div></a>"""


BUSINESS = {
    "@context": "https://schema.org", "@type": "HealthClub", "name": S["name"],
    "description": S["description"], "url": BASE + "/", "telephone": S["phone_e164"],
    "address": {"@type": "PostalAddress", "streetAddress": S["street"], "addressLocality": S["city"],
                "addressRegion": S["region"], "postalCode": S["postal"], "addressCountry": "US"},
    "openingHoursSpecification": [
        {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "06:00", "closes": "20:00"},
        {"@type": "OpeningHoursSpecification", "dayOfWeek": "Saturday", "opens": "07:00", "closes": "12:00"}],
    "areaServed": [a + ", GA" for a in ["Buckhead, Atlanta", "Brookhaven", "Sandy Springs", "Midtown, Atlanta", "Chastain Park, Atlanta", "Garden Hills, Atlanta", "Peachtree Hills, Atlanta", "Vinings"]],
}


AREAS = ["Buckhead", "Brookhaven", "Sandy Springs", "Midtown", "Chastain Park", "Garden Hills", "Peachtree Hills", "Vinings"]

HOME_FAQ = [
    {"q": "Who is Alloy Personal Training Buckhead for?", "a": "Adults of all fitness levels, especially ages 40 to 80, who want to get stronger, move better and stay independent. Many members are brand new to strength training or returning after a long break."},
    {"q": "Is this a group fitness class?", "a": "No. You train in a small group with a certified coach, but you follow your own program, adjusted to your level, goals and any injuries."},
    {"q": "What happens at the free first session?", "a": "Goal setting, a health and injury history, a short conversation about your eating habits, an InBody body composition scan with protein goals, a functional movement screen and a short sample workout. It's completely complimentary."},
    {"q": "Can I walk in for an InBody scan?", "a": "No. InBody scans are included with a booked first session and aren't offered to walk-ins."},
    {"q": "I have a bad knee, back or shoulder. Can I still train?", "a": "Yes, in most cases. Every exercise has easier and harder versions, and your coach follows any limits from your doctor or physical therapist."},
    {"q": "How long are sessions and how often should I come?", "a": "Sessions are about 50 minutes. Most members train two to three times a week."},
    {"q": "What happens after the free first session?", "a": "Your coach walks you through what they found and recommends the membership that fits your goals and schedule. There's no pressure and no commitment."},
    {"q": "What are your hours?", "a": "Monday to Friday 6 AM to 8 PM, Saturday 7 AM to 12 PM. Closed Sunday. Sessions are by appointment."},
    {"q": "Where are you located?", "a": "3330 Piedmont Road, Suite 24, Atlanta, GA 30305, in Buckhead. We serve Buckhead, Brookhaven, Sandy Springs, Midtown and nearby neighborhoods."},
]


def home():
    latest = "".join(card(p) for p in POSTS[:3]) or '<p class="empty">First post coming soon.</p>'
    body = f"""<main>
  <section class="hero" style="padding:0">
    <div class="hero-bars" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="wrap">
      <div class="eyebrow">Strength for every decade · Members-only small-group training</div>
      <h1 style="max-width:15ch;font-size:clamp(40px,6.4vw,80px)">Personal training in <span>Buckhead</span> for adults 40 to 80.</h1>
      <p class="lede">One certified coach. A small group. Your own program, about 50 minutes, built around your body, goals and history — whether you're brand new or getting back to it.</p>
      {rating("rating hero-rating")}
      <ul class="hero-bullets"><li>One certified coach</li><li>Small group</li><li>Your own program</li></ul>
      <div class="ctas">{ext(book('home-hero'), 'Book Your Free First Session')}<a class="btn ghost" href="/blog/">Read the Blog</a></div>
    </div>
  </section>
  <div class="stats"><div class="wrap">
    <div class="stat"><b>~50</b><span>Minute sessions</span></div>
    <div class="stat"><b>150</b><span>Member cap</span></div>
    <div class="stat"><b>30+</b><span>Years of Alloy</span></div>
    <div class="stat"><b>100%</b><span>Coach-led</span></div>
  </div></div>
  <section><div class="wrap">
    <div class="sec-head"><div class="kicker">The Alloy difference</div>
      <h2>Personal training, without the personal-training price.</h2>
      <p>Every session is led by a certified coach and scaled to your level — so you get the attention of one-on-one training with the energy of a small group.</p></div>
    <div class="grid3">
      <div class="card"><span class="num">01</span><h3>Small groups</h3><p>Coaches know your name, your goals, and your limits. Nobody gets lost in the crowd.</p></div>
      <div class="card"><span class="num">02</span><h3>Customized</h3><p>Every workout is adjusted for your fitness level, history and goals — not a one-size class.</p></div>
      <div class="card"><span class="num">03</span><h3>Members only</h3><p>Membership is capped at 150, so the studio stays personal and coaching stays hands-on.</p></div>
    </div>
  </div></section>
  <section style="padding:56px 0 0"><div class="wrap">
    <div class="kicker">Built for the body you have today</div>
    <div class="pills">{''.join(f'<a class="pill" href="/{e(x["slug"])}/">{e(x["nav"])}</a>' for x in PAGES if x["slug"]!="free-first-session-inbody-scan-buckhead")}</div>
  </div></section>
  <div class="ticker" aria-hidden="true"><div class="ticker-track">{"".join(f"<span>Stronger at <b>{a}</b></span>" for a in [40,50,60,70,80]*4)}</div></div>
  <section class="tour-sec"><div class="wrap tour-grid">
    {studio_video()}
    <div><div class="kicker">Inside the studio</div>
      <h2 class="display" style="font-size:clamp(32px,4.5vw,52px);font-weight:900;text-transform:uppercase">See what a session looks like.</h2>
      <p style="color:var(--muted);margin:16px 0 28px;font-size:17px">Real members, real coaching, every fitness level. Your first session, with an InBody scan and movement screen, is completely complimentary.</p>
      {ext(book('home-video'), 'Book Your Free First Session')}</div>
  </div></section>
  {reviews_section('home-reviews', 5)}
  <section class="who"><div class="wrap">
    <div class="sec-head"><div class="kicker">Who we train</div><h2>Built for real schedules and real lives.</h2></div>
    <div class="grid3">
      <div class="card"><h3>Busy professionals</h3><p>Efficient 50-minute sessions that fit before work, at lunch, or after the day is done.</p></div>
      <div class="card"><h3>Moms</h3><p>Rebuild strength and energy with coaching that respects where you are right now.</p></div>
      <div class="card"><h3>Active agers</h3><p>Strength, balance and mobility training to keep you doing what you love for decades.</p></div>
    </div>
  </div></section>
  <section class="how"><div class="wrap">
    <div class="sec-head"><div class="kicker">How it works</div><h2>Getting started is simple.</h2>
      <p>No intimidation, no guesswork. Here's what your first steps look like.</p></div>
    <div class="grid3">
      <div class="card"><span class="num">STEP 1</span><h3>Free first session</h3><p>Set goals with a coach, get an <a href="/free-first-session-inbody-scan-buckhead/">InBody scan</a> and movement screen, and try a short sample workout.</p></div>
      <div class="card"><span class="num">STEP 2</span><h3>Get your plan</h3><p>We assess where you're starting and map out the right membership for you.</p></div>
      <div class="card"><span class="num">STEP 3</span><h3>Train &amp; progress</h3><p>Show up, get coached, and watch your strength build week over week.</p></div>
    </div>
  </div></section>
  <section class="compare-sec"><div class="wrap">
    <div class="sec-head"><div class="kicker">Compare</div><h2>Why choose {e(S['name'])}?</h2></div>
    <div class="cmp-wrap"><table class="cmp">
      <thead><tr><th></th><th class="us">Alloy Buckhead</th><th>Big-box gym</th><th>Group class</th><th>Private 1-on-1</th></tr></thead>
      <tbody>
        <tr><th>Certified coach every session</th><td class="us">✓</td><td>✗</td><td>Instructor</td><td>✓</td></tr>
        <tr><th>Program built for you</th><td class="us">✓</td><td>✗</td><td>✗</td><td>✓</td></tr>
        <tr><th>InBody scans included</th><td class="us">✓</td><td>✗</td><td>✗</td><td>Rarely</td></tr>
        <tr><th>Crowd size</th><td class="us">Small group</td><td>Crowd</td><td>Large</td><td>Just you</td></tr>
        <tr><th>Session length</th><td class="us">~50 min</td><td>Open</td><td>Varies</td><td>~60 min</td></tr>
        <tr><th>Relative cost</th><td class="us">$$</td><td>$</td><td>$</td><td>$$$</td></tr>
      </tbody></table></div>
    <div style="margin-top:28px">{ext(book('home-compare'), 'Book Your Free First Session')}</div>
  </div></section>
  <section><div class="wrap">
    <div class="sec-head"><div class="kicker">From the blog</div><h2>Latest from the studio.</h2>
      <p>Practical tips on strength, longevity, nutrition and staying consistent — new posts every day.</p></div>
    <div class="posts">{latest}</div>
    <div style="margin-top:32px"><a class="btn" href="/blog/" style="background:var(--char);color:var(--white)">See All Posts</a></div>
  </div></section>
  <section style="padding:0 0 72px"><div class="wrap">{guide_cta('home-guide')}</div></section>
  <section class="faq-sec"><div class="wrap" style="max-width:820px">
    <div class="sec-head"><div class="kicker">Questions</div><h2>Frequently asked questions</h2></div>
    {''.join(f'<details class="faq"><summary>{e(f["q"])}</summary><p>{e(f["a"])}</p></details>' for f in HOME_FAQ)}
  </div></section>
  <section class="visit" id="visit"><div class="wrap inner">
    <div><div class="kicker">Visit the studio</div>
      <h2 class="display" style="font-size:clamp(32px,4.5vw,52px);font-weight:900;text-transform:uppercase">Your first session starts with a conversation.</h2>
      <p style="color:var(--muted);margin-top:16px;font-size:17px">Stop by, meet the coaches and see if {e(S['name'])} is the right fit. Spots are limited — membership is capped at 150.</p></div>
    <div class="addr"><h3>{e(S['name'])}</h3>
      <p>{e(S['street'])}<br>{e(S['city'])}, {e(S['region'])} {e(S['postal'])}</p>
      <p class="hours">{hours_html()}</p>
      {rating("rating hero-rating")}
      <p style="font:800 22px Archivo,Inter,sans-serif;color:var(--yellow);margin-bottom:24px"><a href="tel:{e(S['phone_e164'])}" style="text-decoration:none">{e(S['phone'])}</a></p>
      <div style="display:flex;gap:12px;flex-wrap:wrap">{ext(book('home-visit'), 'Book Online')}<a class="btn ghost" href="tel:{e(S['phone_e164'])}">Call to Book</a>{ext(S['maps_url'], 'Get Directions', 'btn ghost')}</div>
    </div>
  </div></section>
  <section class="home-book"><div class="wrap">{booking_embed('home-calendar')}</div></section>
  <section class="closing"><div class="wrap">
    <h2>Your first session is free.</h2>
    {rating("rating closing-rating")}
    <p>Private. No commitment. Goal setting, InBody scan, movement screen and a short sample workout.</p>
    <div class="ctas">{ext(book('home-closing'), 'Book My Free First Session')}<a class="btn ghost" href="tel:{e(S['phone_e164'])}">Call {e(S['phone'])}</a></div>
  </div></section>
</main>"""
    faq_ld = {"@context": "https://schema.org", "@type": "FAQPage",
              "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in HOME_FAQ]}
    return page(f"Personal Training in Buckhead for Adults 40 to 80 | {S['name']}", S["description"], "/", body, [BUSINESS, faq_ld])


def blog_index():
    cats = ["All"] + sorted({p["category"] for p in POSTS})
    btns = "".join(f'<button class="{"on" if c == "All" else ""}" data-cat="{e(c)}">{e(c)}</button>' for c in cats)
    cards = "".join(card(p) for p in POSTS) or '<p class="empty">No posts yet.</p>'
    body = f"""<main>
  <div class="blog-hero"><div class="wrap"><div class="eyebrow">The Alloy Blog</div><h1>Stronger every day.</h1>
    <p>Daily, no-fluff advice from {e(S['name'])} on training, longevity, nutrition and habits that stick.</p></div></div>
  <div class="wrap"><div class="filters" id="filters">{btns}</div><div class="posts" id="all-posts">{cards}</div><div style="height:96px"></div></div>
</main>
<script>
document.querySelectorAll('#filters button').forEach(function(b){{b.addEventListener('click',function(){{
  document.querySelectorAll('#filters button').forEach(function(x){{x.classList.toggle('on',x===b)}});
  var c=b.dataset.cat;document.querySelectorAll('#all-posts .post-card').forEach(function(p){{p.style.display=(c==='All'||p.dataset.cat===c)?'':'none'}});
}})}});
</script>"""
    return page(f"Blog | {S['name']}", f"Daily strength, longevity, nutrition and habit tips from {S['name']} in Atlanta.", "/blog/", body)


def post_page(p):
    parts = []
    for b in p["body"]:
        if "h" in b: parts.append(f"<h2>{e(b['h'])}</h2>")
        elif "ul" in b: parts.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in b["ul"]) + "</ul>")
        else: parts.append(f"<p>{e(b['p'])}</p>")
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "description": p.get("dek", ""),
          "datePublished": p["date"], "dateModified": p["date"], "mainEntityOfPage": f"{BASE}/blog/{p['slug']}/",
          "author": {"@type": "Organization", "name": S["name"]},
          "publisher": {"@type": "Organization", "name": S["name"]}}
    body = f"""<main><article class="post">
  <a class="back" href="/blog/">← All posts</a>
  <div class="meta"><span class="tag">{e(p['category'])}</span><span class="tag"><time datetime="{e(p['date'])}">{fmt(p['date'])}</time></span></div>
  <h1>{e(p['title'])}</h1><p class="dek">{e(p.get('dek',''))}</p>
  {''.join(parts)}
  {(bundle_cta('blog-' + p['slug']) if p.get('bundle') and bundle_on() else guide_cta('blog-' + p['slug']))}
  <p class="related">Related: <a href="/{e(related_page(p)['slug'])}/">{e(related_page(p)['title'])}</a></p>
  {booking_embed('blog-' + p['slug'])}
</article></main>"""
    return page(f"{p['title']} | {S['name']}", excerpt(p), f"/blog/{p['slug']}/", body, ld, "article")


def landing(pg):
    parts = []
    for s in pg["sections"]:
        parts.append(f"<h2>{e(s['h'])}</h2>")
        for para in s.get("p", []): parts.append(f"<p>{e(para)}</p>")
        if s.get("ul"): parts.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in s["ul"]) + "</ul>")
    faq = "".join(f"<details class=\"faq\"><summary>{e(f['q'])}</summary><p>{e(f['a'])}</p></details>" for f in pg["faq"])
    latest = "".join(card(p) for p in POSTS[:3])
    ld = [dict(BUSINESS, url=BASE + "/"),
          {"@context": "https://schema.org", "@type": "FAQPage",
           "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in pg["faq"]]}]
    body = f"""<main>
  <section class="hero" style="padding:0">
    <div class="hero-bars" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="wrap">
      <div class="eyebrow">{e(pg['eyebrow'])}</div>
      <h1 style="max-width:16ch">{e(pg['headline'])}</h1>
      <p class="lede">{e(pg['lede'])}</p>
      {rating("rating hero-rating")}
      <div class="ctas">{ext(book('page-' + pg['slug']), 'Book Your Free First Session')}<a class="btn ghost" href="sms:{e(S['phone_e164'])}">Text Us</a></div>
    </div>
  </section>
  <article class="post" style="padding-top:56px">
    <h1 style="font-size:clamp(28px,4vw,40px)">{e(pg['title'])}</h1>
    {''.join(parts)}
    {('<h2>Inside the studio</h2>' + studio_video()) if pg['slug'].startswith('free-first-session') else ''}
    {guide_cta('page-' + pg['slug'])}
    <h2>Frequently asked questions</h2>
    {faq}
    {booking_embed('page-' + pg['slug'])}
  </article>
  {reviews_section('page-reviews-' + pg['slug'], 3)}
  <section class="who" style="padding:64px 0"><div class="wrap">
    <div class="sec-head"><div class="kicker">From the blog</div><h2>Tips from our coaches.</h2></div>
    <div class="posts">{latest}</div>
  </div></section>
</main>"""
    return page(f"{pg['title']} | {S['name']}", pg["meta"], f"/{pg['slug']}/", body, ld)


def form_iframe(fid, name):
    host = S["form_host"]
    return f"""<iframe src="{host}/widget/form/{fid}" style="width:100%;height:924px;border:none;border-radius:8px"
        id="inline-{fid}" data-layout="{{'id':'INLINE'}}" data-trigger-type="alwaysShow" data-trigger-value=""
        data-activation-type="alwaysActivated" data-activation-value="" data-deactivation-type="neverDeactivate"
        data-deactivation-value="" data-form-name="{e(name)}" data-height="924"
        data-layout-iframe-id="inline-{fid}" data-form-id="{fid}" data-cookie-consent="true"
        data-cookie-consent-provider="auto" title="{e(name)}"></iframe>
      <script src="{host}/js/form_embed.js"></script>"""


def bundle_on():
    return bool(S.get("bundle_form_id"))


def bundle_cta(campaign):
    return (f'<div class="post-cta guide-cta"><div><b>Free: two strength guides</b>'
            f'<p>Strong on a GLP-1 and Strong Through Menopause. Simple plans you can start this week.</p></div>'
            f'<a class="btn" href="/strength-guides/?utm_source=alloybuckhead.com&utm_medium=website&utm_campaign={campaign}">Get Both Free Guides</a></div>')


def bundle_page():
    body = f"""<main>
  <section class="hero" style="padding:0">
    <div class="hero-bars" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="wrap">
      <div class="eyebrow">Two free guides · {e(S['name'])}</div>
      <h1 style="max-width:16ch">Two free strength guides.</h1>
      <p class="lede">Two practical guides from our coaches: how to protect your muscle on a GLP-1 medication, and how to use weight training to protect muscle and bone through menopause. Tell us where to send them, free.</p>
    </div>
  </section>
  <section style="padding:56px 0 96px"><div class="wrap guide-grid">
    <div>
      <div class="kicker">Guide 1</div>
      <h2 class="display" style="font:900 clamp(24px,3vw,34px) Archivo;text-transform:uppercase;margin:10px 0 12px">Strong on a GLP-1</h2>
      <ul class="guide-list">
        <li>What happens to muscle during fast weight loss</li>
        <li>A twice-weekly starter strength routine</li>
        <li>Easy protein ideas for a smaller appetite</li>
      </ul>
      <div class="kicker" style="margin-top:32px">Guide 2</div>
      <h2 class="display" style="font:900 clamp(24px,3vw,34px) Archivo;text-transform:uppercase;margin:10px 0 12px">Strong Through Menopause</h2>
      <ul class="guide-list">
        <li>What falling estrogen does to muscle and bone</li>
        <li>The kind of training bone responds to</li>
        <li>A twice-weekly routine and how heavy to go</li>
      </ul>
      <p style="color:var(--muted);margin-top:20px">From the coaches at {e(S['name'])}, {e(S['street'])}, {e(S['city'])}, {e(S['region'])}.</p>
    </div>
    <div class="guide-form">{form_iframe(S["bundle_form_id"], "GLP-1 and Menopause Strength Guides")}</div>
  </div></section>
</main>"""
    return page(f"Free GLP-1 & Menopause Strength Guides | {S['name']}",
                f"Free guides from {S['name']}: protect your muscle on a GLP-1 medication and use weight training through menopause.",
                "/strength-guides/", body)


def guide_page():
    fid, host = S["guide_form_id"], S["form_host"]
    body = f"""<main>
  <section class="hero" style="padding:0">
    <div class="hero-bars" aria-hidden="true"><i></i><i></i><i></i></div>
    <div class="wrap">
      <div class="eyebrow">Free guide · {e(S['name'])}</div>
      <h1 style="max-width:16ch">The Longevity Strength Guide.</h1>
      <p class="lede">Practical strength training for adults who want to stay strong, steady and independent for decades. Tell us where to send it and it's yours, free.</p>
    </div>
  </section>
  <section style="padding:56px 0 96px"><div class="wrap guide-grid">
    <div>
      <div class="kicker">What's inside</div>
      <h2 class="display" style="font:900 clamp(28px,3.5vw,40px) Archivo;text-transform:uppercase;margin:12px 0 16px">Strength for every decade.</h2>
      <ul class="guide-list">
        <li>The 5 everyday movements that keep you independent</li>
        <li>A simple 4-week starter routine you can do at home</li>
        <li>Easy ways to track your progress</li>
      </ul>
      <p style="color:var(--muted);margin-top:20px">From the coaches at {e(S['name'])}, {e(S['street'])}, {e(S['city'])}, {e(S['region'])}.</p>
    </div>
    <div class="guide-form">
      <iframe src="{host}/widget/form/{fid}" style="width:100%;height:924px;border:none;border-radius:8px"
        id="inline-{fid}" data-layout="{{'id':'INLINE'}}" data-trigger-type="alwaysShow" data-trigger-value=""
        data-activation-type="alwaysActivated" data-activation-value="" data-deactivation-type="neverDeactivate"
        data-deactivation-value="" data-form-name="Longevity Strength Guide" data-height="924"
        data-layout-iframe-id="inline-{fid}" data-form-id="{fid}" data-cookie-consent="true"
        data-cookie-consent-provider="auto" title="Longevity Strength Guide"></iframe>
      <script src="{host}/js/form_embed.js"></script>
    </div>
  </div></section>
</main>"""
    return page(f"Free Longevity Strength Guide | {S['name']}",
                f"Get the free Longevity Strength Guide from {S['name']}: practical strength training to stay strong, steady and independent as you age.",
                "/guide/", body)


AREA_NOTES = {
    "Buckhead": "Our home neighborhood. The studio is on Piedmont Road in the heart of Buckhead.",
    "Brookhaven": "A short drive north on Peachtree or Piedmont for members in Brookhaven.",
    "Sandy Springs": "An easy trip down GA-400 or Roswell Road for members in Sandy Springs.",
    "Midtown": "Straight up Piedmont or Peachtree for members who live or work in Midtown.",
    "Chastain Park": "Close by for members in the Chastain Park area.",
    "Garden Hills": "Just around the corner from the studio.",
    "Peachtree Hills": "Minutes from the studio, just off Peachtree Road.",
    "Vinings": "A quick drive across I-75 for members in Vinings.",
}


def areas_page():
    items = "".join(f'<div class="card"><h3>{e(a)}</h3><p>{e(AREA_NOTES[a])}</p></div>' for a in AREAS)
    body = f"""<main>
  <div class="blog-hero"><div class="wrap"><div class="eyebrow">Areas we serve</div><h1>Personal training near you.</h1>
    <p>{e(S['name'])} is at {e(S['street'])}, {e(S['city'])}, {e(S['region'])} {e(S['postal'])}. Members come from across north Atlanta.</p></div></div>
  <section><div class="wrap"><div class="grid3">{items}</div>
    <div style="margin-top:32px;display:flex;gap:12px;flex-wrap:wrap">{ext(book('areas'), 'Book Your Free First Session')}{ext(S['maps_url'], 'Get Directions', 'btn ghost dark')}</div>
    {booking_embed('areas')}
  </div></section>
</main>"""
    return page(f"Areas We Serve: Buckhead, Brookhaven, Sandy Springs & More | {S['name']}",
                f"{S['name']} serves Buckhead, Brookhaven, Sandy Springs, Midtown, Chastain Park, Garden Hills, Peachtree Hills and Vinings.",
                "/areas-we-serve/", body, BUSINESS)


def privacy_page():
    body = f"""<main><article class="post">
  <h1>Privacy policy</h1><p class="dek">How {e(S['name'])} handles the information you share on this site.</p>
  <h2>What we collect</h2><p>When you book a session or request a guide, we collect what you enter: usually your name, phone number and email. We also collect basic, anonymous website usage data (pages viewed, how you found us).</p>
  <h2>How we use it</h2><p>We use your information to schedule your session, send what you requested, and follow up about training at {e(S['name'])}. We do not sell your information.</p>
  <h2>Health information</h2><p>Health, injury and body composition details (including InBody results) are collected in person at the studio, not on this website. They are used only to coach you safely and are not shared outside our team without your permission.</p>
  <h2>Texts and email</h2><p>If you give us your phone number or email, we may contact you about your booking or membership. Reply STOP to any text or use the unsubscribe link in any email to opt out.</p>
  <h2>Service providers</h2><p>Bookings and forms are handled by our scheduling and CRM provider. Website analytics may be provided by Google.</p>
  <h2>Your choices</h2><p>To see, update or delete your information, call or text <a href="tel:{e(S['phone_e164'])}">{e(S['phone'])}</a> or visit us at {e(S['street'])}, {e(S['city'])}, {e(S['region'])} {e(S['postal'])}.</p>
  <p style="color:var(--muted);font-size:14px">Last updated {datetime.date.today().strftime('%B %-d, %Y')}.</p>
</article></main>"""
    return page(f"Privacy Policy | {S['name']}", f"Privacy policy for {S['name']}.", "/privacy/", body)


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


def main():
    slugs = [p["slug"] for p in POSTS]
    assert len(slugs) == len(set(slugs)), "duplicate slug in posts.json"
    blog_dir = os.path.join(ROOT, "blog")
    if os.path.isdir(blog_dir): shutil.rmtree(blog_dir)
    shutil.copy(os.path.join(SRC, "style.css"), os.path.join(ROOT, "style.css"))
    write("index.html", home())
    write("blog/index.html", blog_index())
    for p in POSTS: write(f"blog/{p['slug']}/index.html", post_page(p))
    for pg in PAGES:
        d = os.path.join(ROOT, pg["slug"])
        if os.path.isdir(d): shutil.rmtree(d)
        write(f"{pg['slug']}/index.html", landing(pg))
    write("guide/index.html", guide_page())
    write("areas-we-serve/index.html", areas_page())
    write("privacy/index.html", privacy_page())
    if bundle_on(): write("strength-guides/index.html", bundle_page())
    write("404.html", page(f"Page not found | {S['name']}", S["description"], "/404.html",
          '<main><article class="post"><h1>Page not found.</h1><p>That page doesn\'t exist. <a href="/">Go home</a> or <a href="/blog/">read the blog</a>.</p></article></main>'))
    today = datetime.date.today().isoformat()
    urls = [("/", today), ("/blog/", POSTS[0]["date"] if POSTS else today)] + [("/guide/", today), ("/areas-we-serve/", today), ("/privacy/", today)] + ([("/strength-guides/", today)] if bundle_on() else []) + [(f"/{pg['slug']}/", today) for pg in PAGES] + [(f"/blog/{p['slug']}/", p["date"]) for p in POSTS]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' +
          "".join(f"  <url><loc>{BASE}{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n")
    write("robots.txt", "".join(f"User-agent: {a}\nAllow: /\n\n" for a in ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot", "Google-Extended", "Bingbot", "*"]) + f"Sitemap: {BASE}/sitemap.xml\n")
    fwd = S["booking_url"]
    book_html = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>Book Your Free First Session | ' + e(S["name"]) + '</title><meta name="robots" content="noindex">'
                 '<script>var u=' + json.dumps(fwd) + ';var q=location.search.slice(1);'
                 'if(!/utm_source=/.test(q)){q=(q?q+"&":"")+"utm_source=direct&utm_medium=short-link&utm_campaign=book"}'
                 'location.replace(u+(u.indexOf("?")<0?"?":"&")+q);</script>'
                 '<noscript><meta http-equiv="refresh" content="0; url=' + e(fwd) + '"></noscript></head>'
                 '<body><a href="' + e(fwd) + '">Book your free first session</a></body></html>')
    write("book/index.html", book_html)
    write("free-first-workout-inbody-scan-buckhead/index.html", '<!DOCTYPE html><html><head><meta charset="utf-8"><link rel="canonical" href="' + BASE + '/free-first-session-inbody-scan-buckhead/"><meta http-equiv="refresh" content="0; url=/free-first-session-inbody-scan-buckhead/"></head><body><a href="/free-first-session-inbody-scan-buckhead/">Free first session</a></body></html>')
    llms = [f"# {S['name']}", "", f"> {S['description']}", "",
            f"- Address: {S['street']}, {S['city']}, {S['region']} {S['postal']} (Buckhead, Atlanta)",
            f"- Phone / text: {S['phone']}",
            f"- Complimentary first session (by appointment): goal setting, health and injury history, a short eating-habits conversation, an InBody body composition scan with protein goals, a functional movement screen and a short sample workout. InBody scans are not offered to walk-ins: {BASE}/free-first-session-inbody-scan-buckhead/",
            f"- Book: {BASE}/book",
            *([f"- Current offer: {S['offer']['text']} Ends {S['offer']['ends']}."] if offer_active() else []),
            "- Sessions: about 50 minutes, coach-led, small groups, customized to each member's fitness level",
            "- Members-only studio, capped at 150 members", "- Serves busy professionals, moms and active adults of all ages, especially 35-80", "",
            "## Key pages", f"- [Home]({BASE}/)"] + [f"- [{x['title']}]({BASE}/{x['slug']}/): {x['meta']}" for x in PAGES] + [
            f"- [Free Longevity Strength Guide]({BASE}/guide/)", f"- [Blog]({BASE}/blog/)", "", "## Recent blog posts"] + [
            f"- [{p['title']}]({BASE}/blog/{p['slug']}/): {excerpt(p)}" for p in POSTS[:20]]
    write("llms.txt", "\n".join(llms) + "\n")
    from email.utils import format_datetime
    def rfc(d): return format_datetime(datetime.datetime.combine(datetime.date.fromisoformat(d), datetime.time(5, 23), tzinfo=datetime.timezone(datetime.timedelta(hours=-5))))
    items = "".join(
        f"<item><title>{e(p['title'])}</title><link>{BASE}/blog/{p['slug']}/</link><guid isPermaLink=\"true\">{BASE}/blog/{p['slug']}/</guid>"
        f"<pubDate>{rfc(p['date'])}</pubDate><category>{e(p['category'])}</category><description>{e(excerpt(p))}</description></item>"
        for p in POSTS[:30])
    write("feed.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>'
          f"<title>{e(S['name'])} Blog</title><link>{BASE}/blog/</link><description>{e(S['description'])}</description><language>en-us</language>"
          f'<atom:link href="{BASE}/feed.xml" rel="self" type="application/rss+xml"/>{items}</channel></rss>\n')
    write(".nojekyll", "")
    cname = os.path.join(ROOT, "CNAME")
    if S.get("custom_domain"): write("CNAME", S["custom_domain"] + "\n")
    elif os.path.exists(cname): os.remove(cname)
    print(f"Built {len(POSTS)} posts → {BASE}")


if __name__ == "__main__":
    main()
