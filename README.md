# originrunner
## Adding content

- **New recipe or review:** add the page, add an entry to `data/recipes.json` or
  `data/reviews.json` (the homepage shows the two newest by `date`), and drop the
  photos in `assets/` as PNG or JPG. On push, the "Optimize images" action makes
  web-sized copies and points the pages at them; nothing else to do.
  Locally: `pip install pillow && python scripts/optimize_images.py`.
- **World records:** edit `data/records.json` and bump `verified`.
- **Sitemap:** add new pages to `sitemap.xml` (`<loc>` + `<lastmod>`).
