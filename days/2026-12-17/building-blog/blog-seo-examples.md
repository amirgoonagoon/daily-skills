# Blog SEO and markup examples

Detail for `blog-technical-requirements.md` §7 and §9. Open when implementing structured data, hreflang, robots, or the article markup. Re-verify required fields against Google's current [Article](https://developers.google.com/search/docs/appearance/structured-data/article) and [FAQPage](https://developers.google.com/search/docs/appearance/structured-data/faqpage) docs; upstream wins.

## BlogPosting JSON-LD (§7)

```json
{
  "@context": "https://schema.org",
  "@type": "BlogPosting",
  "headline": "<title, ≤110 chars>",
  "image": ["<hero image absolute URL>"],
  "datePublished": "<publishedAt ISO>",
  "dateModified": "<_updatedAt ISO>",
  "author": { "@type": "Person", "name": "<author name>" },
  "publisher": {
    "@type": "Organization",
    "name": "<project name from §1>",
    "logo": { "@type": "ImageObject", "url": "<publisher logo absolute URL from §1>" }
  },
  "mainEntityOfPage": "<absolute canonical URL>",
  "inLanguage": "<locale>"
}
```

## Hreflang on listing pages (§7)

```html
<link rel="alternate" hreflang="en" href="https://example.com/en/blog" />
<link rel="alternate" hreflang="fr" href="https://example.com/fr/blog" />
<link rel="alternate" hreflang="de" href="https://example.com/de/blog" />
<link rel="alternate" hreflang="x-default" href="https://example.com/en/blog" />
```

## Robots.txt (§7)

```
User-agent: *
Allow: /
Disallow: /api/
Disallow: /studio
Sitemap: https://<domain from §1>/sitemap.xml
```

## Article semantic skeleton (§9)

```html
<article>
  <header>
    <nav aria-label="Breadcrumb">...</nav>
    <h1>...</h1>
    <p>
      <time dateTime="2026-04-13">April 13, 2026</time>
      · <span class="byline">By Author Name</span>
      · <span>5 min read</span>
    </p>
  </header>
  <nav aria-label="Table of contents"><ol>...</ol></nav>
  <section>... body with h2/h3 ...</section>
  <footer>category label</footer>
</article>
<aside aria-labelledby="more-from-heading">
  <h2 id="more-from-heading">More from [Category]</h2>
  ...
</aside>
```
