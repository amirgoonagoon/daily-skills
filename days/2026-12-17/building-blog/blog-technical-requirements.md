# Building a Blog: Technical & SEO Requirements

Spec for adding a blog to a Next.js + Sanity site: corporate, organic-search-first, optional AI authoring with human review. Walk §0 with the user first; the answers populate §1 (Project Profile). §2–§20 read from §1 and never need editing per project. §19 is the pass/fail checklist.

**Library specifics are guidance, not gospel.** Next.js, Sanity, next-intl, `@sanity/image-url`, `@portabletext/react`, and the Gemini image API change faster than this file. Before implementing a section that touches one, pull the latest docs (`context7` if available, else the official site) and let upstream win — especially Sanity schema (`defineType`/`defineField`/`defineQuery`)/`next-sanity`/`stega` (§3, §6), `generateMetadata`/`params`/`alternates.languages` (§7), Google Article/FAQPage fields (§7, §13), portable-text overrides (§9), CWV thresholds (§14), analytics/consent (§17), Gemini model/endpoint/response (§20). Record contradictions in §1 "Approved overrides".

## §0. Intake

Before implementation (`AskUserQuestion`, numbered text, or headless defaults per `SKILL.md`). Scan the host project and pre-fill; ask the 40 questions in 12 groups (A identity … L entry points/launch order), skipping scan-answered ones; write §1; produce the one-page plan; wait for explicit approval before coding. Questionnaire, plan template, profile table: `blog-intake-and-profile.md`.

Carrying defaults: locale prefix always present; locales independent; name-only author entity; 5–10 editable categories; no tags; flat locale-specific slugs, lowercase, no trailing slash; 12 posts/page; automatic featured card; numbered pagination; ToC ≥4 H2 + ≥1000 words; automatic related posts; OG reuses hero crop; Atom 1.0 per locale; single sitemap to ~50k URLs; §14 CWV targets; hosted Studio; Presentation preview; AI heroes on the Pro model with repo copy.

## §1. Project Profile

Project values from §0 (identity, locales, stack, author/categories, URLs, listing, SEO/feed/analytics, heroes, AVIF approval, exclusions, entry points, overrides, deferrals). "Per §1" refers to this table; fill it in a project-local copy (template in `blog-intake-and-profile.md`), not here. A missing publisher logo blocks BlogPosting.

## §2. Scope and deliberate non-features

In scope: authoring, publishing, rendering, SEO, i18n (if §1 has >1 locale), performance, accessibility, analytics at the scale in §1.

Excluded unless §0.K explicitly adds them (then they need their own section): comments; search; share buttons; author bio pages; in-article newsletter (footer fine); consent banner (site-wide); accounts; subscriptions; tags/tag pages; category landing pages; progress bar; blog dark-mode toggle; video/code/pull-quote/download/custom-HTML blocks; Presentation (default on) and scheduled publishing unless §1 enables them; translation linkage and post hreflang unless cross-linked; multiple JSON-LD image crops (one hero URL suffices).

## §3. Content model

**Post** (Sanity): `title` (string, required); `slug` (required, auto from title, editable; unique per `(slug, locale)` when multilingual, else globally); `locale` (string enum, required only if multilingual; plain radio, not `@sanity/document-internationalization` unless cross-linked); `category` (reference, required, exactly one); `author` (required; string / reference to name-only author / reference to full author, per §1.C1); `heroImage` (image with hotspot, required, 16:9 ~1600×900 source, required `alt`); `excerpt` (optional 3-line text, falls back to first ~160 chars of body); `publishedAt` (datetime, required, auto-set on first publish); `body` (portable text, required). Do not store reading time (computed at render, §12) or `dateModified` (use `_updatedAt`).

**Body blocks:** H2/H3/H4 (no H1), normal, blockquote, lists, strong/emphasis/inline-code/link, custom `image` (alt), `faqBlock` (§13), `table` (`@sanity/table`). Link validator must allow internal paths (`/contact`), not only `http/https/mailto/tel` — otherwise AI-authored posts with internal links cannot save.

**Category** (separate document): localized `title` (if multilingual), `slug` (query params, not URL paths), optional `order` for filter pills. Count and editability from §1.

**Author** (only when §1.C1 ≠ string): `name` (required, shared across locales), plus `bio`, `photo`, `links` (`{label, url}`) only for full-entity. Seed at least one author; posts reference by id so name changes flow everywhere.

## §4. Taxonomy

Categories only, one per post, no tags or category routes; filtering client-side via `?category=` (no new SEO surface). Categories serve pills, breadcrumb/card labels, related posts, organization. Tags at this scale mean thin archives, governance overhead, and AI-invented labels; clusters come from in-body links. Adding tags later needs landing-page-style governance planned up front.

## §5. URLs

Flat shape (per §1.D1): post `/[locale]/blog/[slug]`, index `/[locale]/blog`, paginated `/[locale]/blog/page/[n]` from page 2, filtered `/[locale]/blog?category=[slug]`, feed `/[locale]/blog/feed.xml`, Studio per §1.I1. Monolingual projects drop the `[locale]` segment everywhere and hreflang does not apply.

Always-present prefix: every URL `/[locale]/...`; `/` redirects to the primary locale or renders a shell, never unprefixed content (symmetric hreflang, no duplicates). Flat URLs avoid recategorization redirects. No trailing slash, lowercase, no query in canonicals; locale-specific slugs, reuse across locales fine via `(slug, locale)` queries.

## §6. i18n

Skip entirely when monolingual. Posts exist in any subset of locales independently; no forced translation pairs.

**Smart 404:** a slug missing in the requested locale returns a real HTTP 404 (not soft) with a message in that locale ("This article isn't available in [locale name]."), one prominent "Browse the blog" link to `/[locale]/blog`, localized chrome, and no hreflang or JSON-LD for the missing post. When locales are independent, do not deep-link "the same post in another language" — there is no deterministic equivalent.

**Locale switcher:** on a blog post it targets `/[target-locale]/blog`, not the same post, for the same reason. Non-blog routes keep normal next-intl switching. Only when cross-linked does the switcher resolve via the `translationOf` graph, with post-level hreflang and sitemap alternates.

**UI strings** (read time, "More from", ToC heading, dates, 404 state) live in the i18n message files (typically `src/messages/<locale>.json`); never hardcode in components. Date formatting delegates to the i18n library.

## §7. SEO metadata

Examples (JSON-LD, hreflang, robots, article skeleton): `blog-seo-examples.md`.

**Structured data:** `BlogPosting` per post — headline ≤110 chars, absolute hero URL, `datePublished`/`dateModified` (`publishedAt`/`_updatedAt`), author `Person` (`url` only for full-entity with a real profile), publisher `Organization` + §1 logo, `mainEntityOfPage`, `inLanguage`. Separate `BreadcrumbList` Home → Blog → Title (category is a label, not an entry); `FAQPage` only with an `faqBlock`, mirroring it. §0.F1 extras scoped per post type.

**Canonicals:** self-referencing, absolute, locale-prefixed, lowercase, no trailing slash or query. Never cross-canonicalize locales. Paginated pages canonical to themselves. A post in one locale only 404s in the other (§6).

**Hreflang** (skip if monolingual): none at post level when independent. Listings emit all locales + `x-default` (primary index) on every locale index; page N links to page N where it exists, via `generateMetadata` `alternates.languages`. Cross-linked: post-level hreflang to siblings + sitemap alternates.

**Meta description:** manual `excerpt`, fallback first ~160 chars of body; 140–160 chars, one sentence, primary keyword in first 100 chars, no stuffing.

**OG/Twitter:** `og:title/description/url`, `og:type=article`, `og:image` 1200×630 + width/height/alt, `og:locale`, `article:published_time/modified_time/section`; Twitter `summary_large_image` + title/description/image/alt. Never `article:author` (profile URLs only; full-entity exception), `article:tag`, or `og:locale:alternate` (cross-linked only). OG image per §1.F2, default hero crop ≤200 KB, alt from Sanity.

**Sitemap:** single `app/sitemap.ts` (`MetadataRoute.Sitemap`) until ~50k URLs; every post, listing, and paginated page its own entry; `lastmod` is real `_updatedAt` — Google penalizes lying sitemaps. Listing/paginated entries carry `alternates.languages`; post entries do not when independent.

**Robots:** allow all, disallow `/api/` (and `/studio`, relevant only if embedded), reference the sitemap. Do not block AI crawlers. Draft previews noindexed per-route, not via robots.

**Feeds:** per §1.F3, default Atom 1.0 per locale at `/[locale]/blog/feed.xml` (that locale only); entries: `id`, `title`, `updated`, `author`, `link`, `summary`, `content`, `category`; linked from `/blog` head as `application/atom+xml`.

**"Updated on":** shown only when `_updatedAt` differs from `publishedAt` by >24 hours, as `Published <date> · Updated <date>`; JSON-LD `dateModified` must match the visible date.

**Unpublish/delete:** HTTP 404 via `notFound()` (deletion webhook + `revalidateTag`); never redirect to `/blog` or serve stale copies. `301` only for slug changes on published posts, same locale. `410` is faster but needs extra plumbing; 404 suffices here.

## §8. Listing page

Posts per page from §1.E1 (default 12), category filter pills (`?category=`), no search box or author filter. Cards: hero (16:9), category label (not a link), title, excerpt (1–2 lines), date, reading time; author only for full-entity multi-author blogs, otherwise low signal (author still on the article). Featured per §1.E2, default automatic newest as a larger hero card on page 1 only, no CMS flag. Numbered pagination (`/blog`, `/blog/page/2`, …), every page indexable and self-canonical — do not `noindex` pagination; `rel=prev/next` is deprecated. No infinite scroll (Googlebot does not trigger it); "Load more" only if it updates the URL. `prefetch={false}` on all article card links (12 cards waste bandwidth/cache otherwise); lazy-load card images except above-the-fold.

## §9. Article page

Order: breadcrumb Home → Blog → [Category label] → Title; H1 title; metadata row (author · published/updated date · reading time); hero 16:9; body; related posts (§11); footer. Desktop ≥1024px sticky ToC left rail; mobile collapsible ToC below metadata. Exactly one `<h1>`; h1→h2→h3 with no skipped levels; stable slugified `id`s on h2/h3; `<time datetime>` on every date; author as plain byline text, not `rel="author"`. Skeleton in `blog-seo-examples.md`.

Typography: body 18px desktop / 17px mobile (1.125/1.0625rem), line-height 1.65 body and 1.1–1.3 headings, ~65ch measure (`max-w-[65ch]`), paragraph spacing ~0.75–1× line height (never `<br>`), one committed sans or screen-optimized serif.

## §10. Homepage feed

If in §1.L1: latest 3 posts as cards in the listing design language — fresh internal links and crawler signal, no duplicate-content risk at excerpt level while the body lives on one canonical URL. Build last (per §1.L2) to avoid empty-state rework.

## §11. Related posts

"More from [Category]" (localized), in an `<aside>` below the article. Automatic (default): same category and locale, `publishedAt` DESC, excluding current, take 3; fill shortfalls with latest from any category in the same locale. Never random, never manually curated. Manual variant: `relatedPosts` reference array, falling back to automatic when empty.

## §12. ToC and reading time

ToC only when ≥N H2 and ≥M words per §1.E4 (default ≥4 and ≥1000); H2-only by default. Sticky left rail ≥1024px, collapsible `<details>` on mobile, `IntersectionObserver` active highlighting, click moves focus to the heading (`tabindex="-1"` + `.focus()`), headings get `scroll-margin-top` under sticky headers, markup `<nav aria-label="Table of contents"><ol>…`.

Reading time computed server-side at render from portable-text word count, cached with the page via tag revalidation (once per publish/edit, never per user or in the browser), not stored in Sanity: 238 wpm, rounded up, minimum "1 min read", label via translation keys.

## §13. FAQ block

Inline portable-text block (skip if §0.C6 excluded it): `faqBlock` with optional `heading` and `{question, answer (portable text)}` items, rendered as native `<details>`/`<summary>` (not `<dl>`), summary focusable with visible focus ring. Any FAQ block triggers the `FAQPage` JSON-LD in §7.

## §14. Performance budget

Targets tighter than Google "good" (a pass threshold, not quality); relax only per §1.G1: LCP <2.0s (good <2.5s), INP <150ms (<200ms), CLS <0.05 (<0.1), TTFB <600ms (<800ms); Lighthouse mobile ≥90 ×4. Article first-load JS <170 KB gzipped, third-party <50 KB, zero render-blocking third-party scripts; avoid/lazy-load chat widgets, gtag.js, newsletter iframes, scroll-linked effects.

**Images:** URLs via `@sanity/image-url`, rendered with Next.js `<Image>` (never `next-sanity/image`). Hero: `sizes="(max-width: 768px) 100vw, 1200px"`, eager, `fetchPriority="high"`, preloaded once, 1600×900, <150 KB on mobile, LQIP (`heroImage.asset->metadata{lqip}`, auto-generated on upload) as `placeholder="blur" blurDataURL={lqip}`. AVIF opt-in (`images.formats = ['image/avif','image/webp']`, §1.G3 approval; ~20–30% under WebP). Body images lazy + explicit dimensions; OG via URL builder in `generateMetadata`. Every `<Image>`: dimensions or `fill` + sized parent.

**Alt text:** required in Sanity, publish blocked without it. Hero alt describes the image content, never restates the headline; informative body images descriptive, purely ornamental `alt=""` (never for heroes).

**Fonts:** `next/font`, `display: "swap"`, max 2 families and 3 weights (prefer one variable file), `latin` plus `latin-ext` for FR/DE/ES/IT/PT/PL locales; preload body font only.

**Motion:** Framer Motion transform/opacity only, `<MotionConfig reducedMotion="user">` at root, article-body `whileInView` with `once: true`. Subtle article-hero parallax (±8–10% vertical) is allowed if it disables under `useReducedMotion`, keeps `priority`/eager loading, and clips inside the aspect-locked container so CLS stays zero; no Ken Burns, body-image parallax, or zoom.

**Prefetch:** `prefetch={false}` on listing card links (§8); keep defaults on primary nav, hero CTAs, in-article next/prev.

## §15. Accessibility (WCAG 2.2 AA)

Contrast ≥4.5:1 body text, ≥3:1 large text and non-text/UI; focus indicator ≥2 CSS px and ≥3:1, never `outline: none` without replacement; targets ≥24×24 CSS px; `prefers-reduced-motion` honored globally. Required: skip-to-content link (first focusable, visible on focus); alt text per §14; tables with `<caption>` and `<th scope="col|row">`, no layout tables; FAQ `<details>`/`<summary>`; keyboard-operable ToC with focus management; unskipped heading hierarchy; `rem` font sizes, never lock `html` below 100%. Test keyboard-only traversal with always-visible focus, screen-reader landmarks (`<article>`, `<aside>`, labeled ToC nav), and axe-core/Lighthouse a11y with zero critical violations.

## §16. Authoring workflow

AI drafts via API, humans review/publish in Studio; built-in draft status only. Scheduled publishing per §1.I3 (community plugin). Presentation per §1.I2 gates preview behind Sanity login (no shared secret; click-to-edit a side benefit); if off, keep it installable without rewrite. First publish sets `publishedAt`. Author, hero, alt, category schema-required at publish.

## §17. Analytics

Tool per §1. Cookieless tools load directly; consent-gated tools load only after site-wide consent, with no script or beacons before it — blog routes inherit the gate, never reimplement it. `next/script strategy="afterInteractive"`, never `beforeInteractive`; no extra analytics (GA4, Pixel, Hotjar) unless in §1.H1; ideally ≤5 KB gzipped, heavier counts against §14's third-party budget.

## §18. Stack and Next.js gotchas

Latest stable majors, verified on npm; pin major, Renovate/Dependabot for minors, never copy pins from here: `next-sanity`, `@sanity/image-url`, `@portabletext/react`, `sanity` (Studio folder), `@sanity/table`; `@sanity/presentation` / `@sanity/document-internationalization` only if those features are on. Not required: `reading-time`, `rss` (hand-write both).

Gotchas: `await` `params`/`searchParams` (Promises); `fetch` uncached since Next 15 — use `sanityFetch` (`next-sanity/live`) for tag caching; Turbopack default — keep Sanity packages on latest minors; disable `stega` outside draft mode (leaks into JSON-LD/OG); prefer `revalidateTag` over `revalidatePath` on `[locale]` routes; no `cacheComponents`/`"use cache"` (stable in Next 16) for blog pages without specific reason (poor fit with live draft mode, no gain over tags).

## §19. Pass/fail checklist

Done means every applicable item in `blog-pass-fail-checklist.md` is true (content model, routing, SEO, article, listing, performance, accessibility, i18n, build quality), skipping items whose §1 condition does not apply. Build gates include `pnpm build` and `pnpm tsc --noEmit` clean (or package-manager equivalent), no hardcoded component strings, no image files imported in components (all via `/public/images/` or Sanity).

## §20. AI-generated hero images

Skip when §1.G2 ≠ AI. Model per §1.J2, default `gemini-3-pro-image-preview` (Nano Banana Pro): ~$0.24/image, ~15–20s, 16:9 ~1376×768, follows strict brand rules first try. Alternatives: `gemini-2.5-flash-image` (~$0.04, lower adherence), `gemini-3.1-flash-image-preview`, `imagen-4.0-ultra-generate-001` (~$0.08, best photoreal, weaker following) — Flash only if adherence is not load-bearing. Aspect via `generationConfig.imageConfig.aspectRatio`; `GEMINI_API_KEY` (aistudio.google.com/apikey) in `.env.local`/deploy env, never committed; confirm model + billing via `GET …/v1beta/models?key=$GEMINI_API_KEY` before batching.

Tailor `blog-image-style-guide.md` via its intake first. Script/env/idempotency/frontend: `blog-hero-image-generator.md`. One image per topic across locales, per-locale alt (split only for locale-specific imagery); optional repo copy `public/images/blog/<primary-slug>.<ext>` per §1.J3, frontend always reads Sanity CDN; render per §14; `--force <slug>` regenerates one; smoke-test before batching; alt descriptive, not headline.

## Appendix A. Deferred to implementation

ToC highlight tracking H3 if H3 support is added later; exact sticky-ToC breakpoint if site layout disagrees with ≥1024px; deletion webhook via `revalidateTag` vs full rebuild (hosting-dependent); body-image `<figure>`/`<figcaption>` if captions are common. Project-specific deferrals live in §1.

## Detail Files

- `blog-intake-and-profile.md` — §0's 40 questions in 12 groups with defaults and rationale, the one-page plan template, and the §1 Project Profile table. Open with `muse.read` when running intake or filling the profile.
- `blog-seo-examples.md` — BlogPosting JSON-LD, hreflang, robots.txt, and article semantic skeleton examples for §7/§9. Open with `muse.read` when implementing structured data, hreflang, robots, or article markup.
- `blog-pass-fail-checklist.md` — §19 pass/fail checklist plus §20.5 hero-image checklist. Open with `muse.read` at verification; it defines done.
- `blog-hero-image-generator.md` — §20.3 generator script (`scripts/generate-hero-images.ts`) and §20.4 frontend integration. Open with `muse.read` only when AI hero images are in scope and the style guide is tailored.
- `blog-image-style-guide.md` — AI hero-image style template with its own intake. Open with `muse.read` when §20 is in scope, before generating.
