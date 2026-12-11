"""Shared page chrome (analytics, header/nav, footer) for generated pages.
Edit NAV_ITEMS here to change the menu on newly generated pages."""
GA = '''<!-- Google tag (gtag.js) -->
<script async src="https://www.googletagmanager.com/gtag/js?id=G-NYPLF5D96B"></script>
<script>
  window.dataLayer = window.dataLayer || [];
  function gtag(){dataLayer.push(arguments);}
  gtag('js', new Date());

  gtag('config', 'G-NYPLF5D96B');
</script>'''

NAV_ITEMS = [
    ("/news.html", "news"),
    ("/the-long-run.html", "the long run"),
    ("/reviews.html", "reviews"),
    ("/food.html", "food"),
    ("/training-plans.html", "training plans"),
    ("/races.html", "SC races"),
    ("/tools/race-fueling-calculator.html", "fuel calculator"),
]

def nav(active=None):
    links = "\n".join(
        f'    <a href="{h}"{" aria-current=\"page\"" if h == active else ""}>{t}</a>' for h, t in NAV_ITEMS)
    return f'<nav class="main-nav" aria-label="Main">\n{links}\n  </nav>'

FOOTER = '''<footer class="site-footer">
  <span class="footer-brand">ORIGIN<span class="runner">RUNNER</span></span>
  <div class="footer-links">
    <a href="/about.html">about</a>
    <a href="/privacy.html">privacy</a>
    <a href="/terms.html">terms</a>
    <a href="/contact.html">contact</a>
  </div>
</footer>'''

def header(active=None):
    return f'''<header class="site-header">
  <a href="/" class="brand">
    <img src="/assets/logo-icon.png" alt="OriginRunner logo" width="46" height="46">
    <div class="brand-text">
      <span class="wordmark"><span class="origin">ORIGIN</span><span class="runner">RUNNER</span></span>
      <span class="tagline">Every mile has a start</span>
    </div>
  </a>
  {nav(active)}
</header>'''

def page(path, title, description, body, active=None, og_image="https://originrunner.com/assets/social-previewOR.png",
         og_type="website", extra_head="", robots=None):
    url = "https://originrunner.com/" + path
    robots_tag = f'\n<meta name="robots" content="{robots}">' if robots else ""
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
{GA}
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="{description}">
<link rel="canonical" href="{url}">{robots_tag}
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="OriginRunner">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" href="/assets/logo-icon-color.png">
<link rel="stylesheet" href="/css/styles.css">{extra_head}
</head>
<body>
{header(active)}
{body}
{FOOTER}
</body>
</html>
'''
