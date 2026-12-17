# Blog intake questionnaire, plan template, and Project Profile

Detail for `blog-technical-requirements.md` §0–§1. Open when running intake or filling the profile. Answers go into a project-local copy, not the universal source.

### Questionnaire — 40 questions in 12 groups

#### A. Project identity (5)

A1. **Project / brand name** — used in JSON-LD `publisher`, OG `site_name`, and copy.
A2. **Primary domain** — canonical host, no protocol (e.g. `example.com`). Used for absolute canonical URLs, sitemap entries, and OG tags.
A3. **Site purpose in one sentence** — drives editorial voice and hero image direction.
A4. **Publisher logo asset** — file path or "deferred to designer". JSON-LD `publisher.logo` requires a URL; missing logos block the BlogPosting schema.
A5. **Site type confirmation** — corporate / promo blog (this spec), news publisher (use a different spec), docs site (use a different spec).

#### B. Internationalization (4)

B1. **Locale set** — single locale or multiple? If multiple, list them as BCP-47 codes (`en`, `fr`, `de`, `es`, etc.).
B2. **Primary locale** — used as `x-default` in hreflang, used as fallback when the root path needs a redirect target.
B3. **Locale prefix rule** — always present (`/en/...`, `/fr/...`) recommended, or root-default (English at `/...`, others at `/fr/...`)? *Strong default: always present.* Root-default creates duplicate-content risk between `/` and `/en/`.
B4. **Translation linkage** — should the same article in different locales be cross-linked (translation graph with `translationOf` references) or treated as fully independent documents? *Strong default: independent.* Cross-linking pulls in `@sanity/document-internationalization` and post-level hreflang complexity.

#### C. Content model & taxonomy (6)

C1. **Author model** — single fixed string per post (lowest effort) / author entity with `name` only (recommended baseline) / full author entity with bio + photo + social links (heavier; only if you actually publish per-author pages).
C2. **Number of categories** — 5 to 10 is the sweet spot. Below 5 makes filtering pointless; above 10 fragments thin archives.
C3. **Category list** — provide names now, or defer to implementation? If deferred, hold a placeholder in §1.
C4. **Category editability** — locked at launch, or editable later via Studio? *Recommended: editable.*
C5. **Tags** — include or exclude? *Strong default: exclude.* Tags create thin archive pages and governance overhead at this scale.
C6. **Body block types** — confirm the allowed list. Defaults: H2/H3/H4, lists, blockquote, inline marks, links, images with alt, FAQ block, tables. Off by default: code blocks, video embeds, pull quotes, downloadable files, custom HTML.

#### D. Routing & URLs (3)

D1. **URL shape** — flat `/[locale]/blog/[slug]` (recommended) vs. dated `/blog/YYYY/MM/[slug]` vs. categorized `/blog/[category]/[slug]`. Flat avoids future recategorization redirect debt.
D2. **Slug strategy** — locale-specific slugs (recommended for multilingual) or shared slug across locales (simpler but worse for FR/DE/ES SEO).
D3. **Trailing slash and case rule** — default: no trailing slashes, lowercase only. Confirm or override.

#### E. Listing & article page (5)

E1. **Posts per listing page** — default 12. Mobile-first layouts often look better at 9.
E2. **Featured post** — automatic newest-first hero card on page 1 only (recommended) or editorial "featured" flag in CMS?
E3. **Pagination style** — numbered pages (recommended) vs. "Load more" with URL update vs. infinite scroll. Infinite scroll harms SEO.
E4. **ToC threshold** — show table of contents only when post has ≥N H2 headings AND ≥M words. Defaults: ≥4 H2 and ≥1000 words.
E5. **Related-posts logic** — same-category newest-first with latest-from-anywhere fallback (recommended) or manual curation in CMS?

#### F. SEO surface (4)

F1. **Structured-data scope** — emit `BlogPosting` + `BreadcrumbList` on every post + `FAQPage` when an FAQ block exists. Confirm. Any other schemas needed (`HowTo`, `Recipe`, `VideoObject`)?
F2. **OG image strategy** — reuse hero image cropped to 1200×630 via Sanity image URL (recommended) or a separate `ogImage` field per post.
F3. **RSS / Atom feed format** — Atom 1.0 per locale (recommended, stricter spec, better i18n) or RSS 2.0.
F4. **Sitemap structure** — single `sitemap.ts` route until ~50k URLs (recommended), or sitemap index from day one.

#### G. Performance & assets (4)

G1. **Core Web Vitals targets** — accept defaults (LCP <2.0s, INP <150ms, CLS <0.05, TTFB <600ms) or relax to the Google "good" baseline?
G2. **Hero image source** — AI-generated via Gemini 3 Pro Image / Nano Banana Pro (use `blog-image-style-guide.md`) / stock photography / designer-supplied / mixed.
G3. **Image format opt-in** — confirm an approved override to set `images.formats = ['image/avif', 'image/webp']` in `next.config.ts`. AVIF saves 20–30% on hero LCP. If CLAUDE.md forbids `next.config.ts` edits, this needs explicit approval.
G4. **Body font and display font** — reuse the site's existing `next/font` configuration (recommended) or add new fonts? Confirm subsets — `latin` is required, `latin-ext` is required for FR/DE/ES.

#### H. Analytics & consent (2)

H1. **Analytics tool** — Matomo / Plausible / Fathom / GA4 / Posthog / Umami / none. Self-hosted vs. SaaS.
H2. **Consent model** — cookieless tool (no banner required) / consent-gated (load only after the visitor accepts cookies via the existing site-wide gate) / no consent gate (only legal in jurisdictions where the tool is genuinely cookieless and exempt). The blog inherits the site-wide consent gate — do not re-implement it in blog routes.

#### I. Content authoring & workflow (3)

I1. **Studio hosting** — Sanity Studio deployed to `*.sanity.studio` (recommended; clean separation) vs. embedded under `/studio` in the Next.js app.
I2. **Draft preview** — `@sanity/presentation` with Sanity-login auth (recommended for human review workflows; required if editors want to preview unpublished drafts) vs. none (drafts only visible inside Studio).
I3. **Scheduled publishing** — required at launch, deferred to later, or never? Sanity has community plugins for it.

#### J. AI-generated hero images (3)

J1. **In scope at launch?** — yes / no / phase 2. If "no", skip §20.
J2. **Model preference** — `gemini-3-pro-image-preview` (best instruction following, ~$0.24/image) / `gemini-2.5-flash-image` (~$0.04, lower adherence) / `imagen-4.0-ultra-generate-001` (best photoreal, weaker instruction following). Default: Pro.
J3. **Repo asset copy** — also commit a copy under `public/images/blog/<slug>.jpg` for git history (recommended) or rely solely on Sanity CDN.

#### K. Explicit non-features (1, multi-select)

K1. **Confirm exclusions.** Default exclusions, override only if specifically needed:
- Comments
- Site-wide search / blog search
- Social sharing buttons
- Author bio pages (separate from author entity)
- Newsletter signup *inside* article body (footer-wide is fine)
- Reading progress bar
- Dark mode toggle specific to blog (inherits site-wide if any)
- Embedded video, code blocks, pull quotes, downloadable files
- Tag pages
- Category landing pages (`/blog/category/[slug]`)

Anything ticked on this list moves into scope and needs its own spec section.

#### L. Entry points & launch order (2)

L1. **Entry points to the blog** — header nav link / footer link / homepage "latest posts" feed / dedicated landing page. Pick any combination.
L2. **Launch order** — does the homepage feed ship at launch, or after the core blog pages are finalized? *Recommended: blog pages first, homepage feed last, to avoid empty-state rework.*

---

### High-level plan template

After §0 is answered, produce the plan from this skeleton. One page maximum. Wait for explicit approval before any code change.

```
# Blog Implementation Plan — <Project Name>

## Scope (locked from §1)
- Locales: ...
- Author model: ...
- Categories: <N> fixed / editable / TBD
- AI hero images: yes / no
- Entry points: ...

## Phases
1. Sanity Studio — schema files (post, category, author?), seed data
2. Routes & rendering — listing, pagination, article page, smart 404
3. SEO surface — canonicals, hreflang, sitemap, JSON-LD, OG, Atom feeds, robots
4. Performance & a11y — CWV budget, font loading, ToC, reading time, focus order
5. Hero images (if J1=yes) — style guide tailoring, generator script, smoke test, batch
6. Homepage feed (if L2=last) — latest-3 cards on home
7. Verification — pnpm build, tsc, Lighthouse, axe-core, manual smoke

## Out of scope (deferred)
- <list from §K>

## Open decisions
- <items from Appendix A>

## Estimated effort
- Sanity Studio + schema: <X hours>
- Routes + listing + article: <Y hours>
- SEO surface: <Z hours>
- Performance + a11y polish: <W hours>
- AI hero images (if in scope): <V hours>
- Verification + fixes: <U hours>
```

---

## §1. Project Profile

Project-specific values, populated from §0 answers. "Per §1" in the main spec refers to this table.

| Field | Value |
|---|---|
| Project name | `[FILL from A1]` |
| Primary domain | `[FILL from A2]` |
| Site purpose | `[FILL from A3]` |
| Publisher logo path | `[FILL from A4 — or "deferred"]` |
| Locales | `[FILL from B1 — e.g. en / en, fr / en, fr, de]` |
| Primary locale (x-default) | `[FILL from B2]` |
| Locale prefix rule | `[FILL from B3 — "always present" recommended]` |
| Translation linkage | `[FILL from B4 — "independent" recommended]` |
| Framework | Next.js (App Router) — confirm major version from `package.json` |
| i18n library | `[FILL — typically next-intl]` |
| Styling | `[FILL — e.g. Tailwind + shadcn/ui]` |
| Motion | `[FILL — typically Framer Motion]` |
| CMS | Sanity (latest stable) — Studio at `[FILL from I1 — hosted *.sanity.studio / embedded /studio]` |
| Draft preview | `[FILL from I2 — Sanity Presentation auth / none]` |
| Author model | `[FILL from C1]` |
| Category count target | `[FILL from C2 — N fixed]` |
| Category list (at launch) | `[FILL from C3 — list or "deferred"]` |
| Category editability | `[FILL from C4 — editable / locked]` |
| Tags | `[FILL from C5 — recommended: excluded]` |
| URL shape | `[FILL from D1 — recommended: flat /[locale]/blog/[slug]]` |
| Slug strategy | `[FILL from D2 — locale-specific recommended]` |
| Posts per listing page | `[FILL from E1 — default 12]` |
| Featured post strategy | `[FILL from E2 — auto-newest recommended]` |
| Pagination style | `[FILL from E3 — numbered recommended]` |
| ToC threshold | `[FILL from E4 — default ≥4 H2 AND ≥1000 words]` |
| Related-posts logic | `[FILL from E5 — auto same-category recommended]` |
| OG image strategy | `[FILL from F2 — reuse hero crop recommended]` |
| Feed format | `[FILL from F3 — Atom 1.0 recommended]` |
| Analytics | `[FILL from H1+H2]` |
| Hero image source | `[FILL from G2]` |
| `next.config.ts` AVIF override approved | `[FILL from G3 — yes/no]` |
| Excluded non-features | `[FILL from K1 — defaults excluded unless overridden]` |
| Entry points | `[FILL from L1]` |
| Launch order | `[FILL from L2]` |
| Approved CLAUDE.md overrides | `[FILL — list explicitly]` |
| Deferred to implementation | `[FILL — anything answered "later"]` |
