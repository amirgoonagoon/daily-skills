# Blog pass/fail checklist

Detail for `blog-technical-requirements.md` §19 and §20.5. Open at verification; a blog is done only when every applicable item is true. Skip items whose §1 condition does not apply.

## §19. Pass/Fail Checklist

### Content model

- [ ] Post schema matches §3, including `locale` (if multilingual), single `category`, required hero + alt
- [ ] Category schema separate; count matches §1.C2; editability matches §1.C4
- [ ] Author schema matches §1.C1 (string / entity-light / full entity)
- [ ] Portable text supports H2/H3/H4, lists, tables, images, FAQ block — nothing else (unless §0.C6 added items)
- [ ] No tags field anywhere (unless §1.C5 explicitly added)

### Routing

- [ ] Posts at `/[locale]/blog/[slug]` (or unprefixed `/blog/[slug]` if monolingual); no category in URL
- [ ] Pagination at `/[locale]/blog/page/[n]` (page 1 at `/blog`)
- [ ] Category filter via `?category=` query param only
- [ ] (Multilingual) Missing-locale requests return HTTP 404 with a smart empty state per §6
- [ ] (Multilingual) Locale switcher on blog post routes targets `/[target-locale]/blog`, not the same post in another language (when §1.B4 = independent)
- [ ] Unpublished / deleted post URLs return HTTP 404 via `notFound()`; deletion webhook from Sanity invalidates the cache tag

### SEO

- [ ] `BlogPosting` JSON-LD on every post with all required fields
- [ ] `BreadcrumbList` JSON-LD on every post
- [ ] `FAQPage` JSON-LD emitted when post contains an FAQ block
- [ ] (Multilingual) Hreflang and sitemap alternates emitted per §7
- [ ] Self-referencing absolute canonical, locale-prefixed (if multilingual), on every page
- [ ] `app/sitemap.ts` with real `lastmod` reflecting `_updatedAt`
- [ ] Full OG metadata including `og:image:alt`; Twitter Card including `twitter:image:alt`; 1200×630 OG image via Sanity image URL
- [ ] No `article:author` in OG (unless §1.C1 = full-entity with public profile URL)
- [ ] Feeds (Atom 1.0 default, per §1.F3) at one URL per locale, linked from `/blog` `<head>` in each locale
- [ ] Numbered pagination, every page indexable and self-canonical (no noindex on page 3+)
- [ ] Manual excerpt field used as meta description (140–160 chars)
- [ ] Visible "Updated on" shown only when `_updatedAt` differs from `publishedAt` by > 24 hours
- [ ] `robots.txt` allows all, disallows `/api/`, references sitemap

### Article page

- [ ] Exactly one `<h1>`; no skipped heading levels; all H2/H3 have stable `id`s
- [ ] `<article>` with `<time datetime>`, author, `<nav aria-label="Table of contents">`, `<aside>` for related posts
- [ ] ToC renders conditionally per §1.E4 thresholds, sticky desktop, collapsible mobile
- [ ] Reading time auto-calculated at 238 wpm, min 1 min
- [ ] Related posts: 3 same-category siblings newest first, with latest-fallback when < 3 siblings (or manual override if §1.E5 = manual)
- [ ] Breadcrumb: Home → Blog → [Category label] → Post (category as label, not link)

### Listing page

- [ ] Posts per page matches §1.E1; featured card behavior matches §1.E2
- [ ] Cards show hero, category label, title, excerpt, date, reading time (and author only when §1.C1 = full-entity)
- [ ] Category filter pills via query param
- [ ] `prefetch={false}` on all article card links on the blog listing page

### Performance

- [ ] LCP < 2.0s, INP < 150ms, CLS < 0.05 (mobile 4G) — or §1.G1 baseline
- [ ] Lighthouse mobile ≥ 90 on all four categories
- [ ] First-load JS < 170 KB gzipped; third-party JS < 50 KB gzipped
- [ ] (If §1.G3 approved) `next.config.ts` sets `images.formats = ['image/avif', 'image/webp']`
- [ ] Hero image < 150 KB, `fetchPriority="high"`, LQIP blur placeholder, descriptive alt
- [ ] Every `<Image>` has explicit dimensions or `fill` + sized parent
- [ ] OG image 1200×630, < 200 KB, generated via Sanity image URL, with `og:image:alt` populated
- [ ] ≤2 font families, ≤3 weights (variable preferred), latin + latin-ext subset where needed, `display: swap`

### Accessibility

- [ ] All text contrast ≥ 4.5:1; focus ring ≥ 2 px and ≥ 3:1
- [ ] All interactive targets ≥ 24×24 px
- [ ] Skip-to-content link present and visible on focus
- [ ] Body prose max-width 65ch, 18px base, line-height 1.65, 17px on mobile
- [ ] All animations honor `prefers-reduced-motion`; hero is static under reduced motion
- [ ] FAQ uses `<details>`/`<summary>`
- [ ] Tables have `<caption>` and `<th scope>`
- [ ] Keyboard-only traversal verified; focus always visible
- [ ] Screen reader verified: `<article>` and `<aside>` landmarks announced, ToC nav landmark labeled
- [ ] `axe-core` / Lighthouse a11y audit: zero critical violations

### i18n (skip if monolingual)

- [ ] All UI labels via the i18n library's translation keys, in message files for every locale in §1
- [ ] Date/time formatting via the i18n library, not hardcoded
- [ ] Missing-locale 404 empty state translated in all locales (offers only "Browse the blog"; no cross-locale deep link when §1.B4 = independent)

### Build & quality

- [ ] `pnpm build` passes with zero errors or warnings (or the project's package manager equivalent)
- [ ] `pnpm tsc --noEmit` passes with zero errors
- [ ] No hardcoded strings in components (all via translation keys)
- [ ] No image files imported in components (all via `/public/images/` or Sanity)

---

### 20.5 Checklist

- [ ] `GEMINI_API_KEY`, `SANITY_API_WRITE_TOKEN`, `NEXT_PUBLIC_SANITY_PROJECT_ID` set in `.env.local`
- [ ] Key has access to the model selected in §1.J2 (verify via `models.list`)
- [ ] `blog-image-style-guide.md` intake completed and tailored to this project
- [ ] `TOPICS` array in the generator populated with one entry per article
- [ ] One smoke-test image generated and reviewed for on-brand adherence before batching the full set
- [ ] Generated images render correctly in the article hero layout (parallax + LQIP blur)
- [ ] Hero images referenced in `BlogPosting` JSON-LD (see §7) resolve to the expected Sanity CDN URL
- [ ] Alt text descriptive (what is in frame) rather than a headline restatement (accessibility + SEO)
