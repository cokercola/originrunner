# OriginRunner: notes for Claude

Static site on GitHub Pages (originrunner.com). No build step for visitors:
pages are plain HTML, `css/styles.css`, and small JSON files in `data/`.

## Weekly content (scheduled tasks)
Three weekly posts are made with `scripts/new_post.py` from a JSON spec saved in `posts/`:
- **Monday: The Weekly Mile** (`kind: roundup`) → `weekly/<date>.html`, listed on /weekly.html
- **Wednesday: recipe** (`kind: recipe`) → `food/<slug>.html`, listed on /food.html
  **Paused (Dec 2026)** until Michael picks a photo source; don't publish recipes unless he asks.
- **Friday: Life outside the splits** (`kind: article`) → `the-long-run/<slug>.html`
  Topic: the first unchecked item in `posts/long-run-topics.md` (Michael edits that list),
  unless something timely fits better that week. Check it off with the post link after publishing.

Workflow: write `posts/YYYY-MM-DD-<slug>.json` (see the docstring in `scripts/new_post.py`
and the existing specs in `posts/` for the shape), run
`python scripts/new_post.py posts/<file>.json`, check the page, commit, push.

## Rules for generated content
- **Honesty.** Never invent personal experiences, quotes, test results, or claims that
  Michael made, ran, tested or ate something. new_post.py marks recipes "On the to-cook list"
  and adds a short AI-help note to every generated post; don't remove either. Articles are
  bylined "OriginRunner". Michael removes the to-cook label himself once he's made a recipe.
- **Accuracy.** Nutrition should be computed from the ingredient list, not guessed. Include
  safe cooking temperatures for meat/poultry/fish. Training and health advice stays general
  ("talk to a doctor" for anything medical). No supplement or dosing advice.
- **No repeats.** Check data/recipes.json and data/articles.json before picking a topic.
- **Roundups** link every news item to its original source, summarize in your own words
  (no copied paragraphs), and only report results/records you found in a source.
  The South Carolina race list is added automatically from data/sc-races.json.
- Recipes: runner-friendly, ~8-14 ingredients, realistic weeknight time, about 25-45g protein
  per serving. Vary proteins, cuisines and meal types (breakfast, pre-run, recovery, meal prep).
- Plain, friendly voice. Short paragraphs. No em-dash-heavy prose, no hype words.

## Data that refreshes itself (GitHub Actions)
- `data/news.json`: daily (scripts/fetch_news.py)
- `data/sc-races.json` + the list in `races.html`: Sun & Wed (scripts/fetch_sc_races.py)
- On every push, "Build site" runs `scripts/optimize_images.py` (WebP copies of photos)
  and `scripts/build_site.py` (listing pages + sitemap).

## Gotchas
- Listing pages (food.html, reviews.html, the-long-run.html, weekly.html) are generated
  between `<!--LIST:START-->`/`<!--LIST:END-->`; edit the JSON, not the HTML.
- World records: `data/records.json`.
- Nav/footer for generated pages: `scripts/site_common.py`.
