# AI hero-image generator script

Detail for `blog-technical-requirements.md` §20. Open only when AI hero images are in scope (§1.J1 = yes) and the style guide intake in `blog-image-style-guide.md` is done. Re-verify the Gemini model name, endpoint, sizes, response schema, and Sanity `apiVersion` against current docs before running.

### 20.3 Generator script

Place this at `scripts/generate-hero-images.ts`. Before running: populate the `TOPICS` array with one entry per article (one slug per locale + crafted prompt + localized alt). Assumes the post document `_id` pattern `post.<locale>.<slug>` (adjust if §1 uses a different document ID scheme). Idempotent: re-runs skip posts already carrying `heroImage.asset` unless `--force` is passed. Set the `ASSET_MODE` constant at the top of the file to `repo-copy` (default) to also save a local copy under `public/images/blog/<primary-locale-slug>.<ext>` for git asset history, or `sanity-only` to skip the local copy and upload only to Sanity (§1.J3). The patch loop checks each locale's post document exists before patching, so topics that only have posts in a subset of locales (§1.B4 = independent) are handled safely.

```typescript
/**
 * Blog hero image generator + uploader.
 *
 * For each TOPIC:
 *   1. Calls Gemini 3 Pro Image (Nano Banana Pro) with a crafted prompt
 *   2. Optionally saves a local copy under public/images/blog/<slug>.<ext>
 *   3. Uploads to Sanity as an image asset
 *   4. Patches every locale's post doc with heroImage + localized alt
 *
 * Usage:
 *   pnpm tsx scripts/generate-hero-images.ts                       # all topics
 *   pnpm tsx scripts/generate-hero-images.ts slug-1 slug-2         # subset by primary-locale slug
 *   pnpm tsx scripts/generate-hero-images.ts --force               # regenerate
 *
 * Env required: GEMINI_API_KEY, NEXT_PUBLIC_SANITY_PROJECT_ID,
 * SANITY_API_WRITE_TOKEN. Idempotent: posts with an existing
 * heroImage.asset are skipped unless --force is passed.
 */
import { mkdir, writeFile } from "node:fs/promises";
import { existsSync } from "node:fs";
import { resolve } from "node:path";

import { createClient } from "next-sanity";

const GEMINI_MODEL = "gemini-3-pro-image-preview";
const ASPECT_RATIO = "16:9";

// §1.J3 — `repo-copy` also writes the image under public/images/blog/<primary-slug>.<ext>
// for git asset history; `sanity-only` skips the local copy and relies on Sanity CDN.
const ASSET_MODE: "repo-copy" | "sanity-only" = "repo-copy";

// Locales list — match the order in §1.B1. The first entry is the primary locale.
const LOCALES = ["en"] as const; // e.g. ["en", "fr", "de"]

type Topic = {
  /** Per-locale slugs, keyed by locale code. Primary locale's slug is used for the local file copy. */
  slugs: Record<(typeof LOCALES)[number], string>;
  prompt: string;
  /** Per-locale alt text, keyed by locale code. */
  alt: Record<(typeof LOCALES)[number], string>;
};

// Replace per project. One entry per article. Craft prompts using the
// style guide; keep alt descriptive (what's in frame), not a headline restatement.
const TOPICS: Topic[] = [
  // Example shape:
  // {
  //   slugs: { en: "example-slug", fr: "exemple-slug" },
  //   prompt: "Editorial documentary photograph, 50mm lens, magazine-quality. 16:9 landscape. ...",
  //   alt: { en: "...", fr: "..." },
  // },
];

const projectId = process.env.NEXT_PUBLIC_SANITY_PROJECT_ID;
const dataset = process.env.NEXT_PUBLIC_SANITY_DATASET ?? "production";
const sanityToken = process.env.SANITY_API_WRITE_TOKEN;
const geminiKey = process.env.GEMINI_API_KEY;

if (!projectId) throw new Error("Missing NEXT_PUBLIC_SANITY_PROJECT_ID");
if (!sanityToken) throw new Error("Missing SANITY_API_WRITE_TOKEN");
if (!geminiKey) throw new Error("Missing GEMINI_API_KEY");

const client = createClient({
  projectId,
  dataset,
  apiVersion: "2025-03-04",
  token: sanityToken,
  useCdn: false,
});

const BLOG_IMAGES_DIR = resolve(process.cwd(), "public/images/blog");

async function generateImage(prompt: string): Promise<{ buffer: Buffer; mime: string }> {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${GEMINI_MODEL}:generateContent?key=${geminiKey}`;
  const body = {
    contents: [{ parts: [{ text: prompt }] }],
    generationConfig: { imageConfig: { aspectRatio: ASPECT_RATIO } },
  };

  const response = await fetch(url, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`Gemini API error ${response.status}: ${text.slice(0, 500)}`);
  }

  const data = (await response.json()) as {
    candidates?: Array<{
      content?: {
        parts?: Array<{ inlineData?: { data: string; mimeType: string }; text?: string }>;
      };
    }>;
  };

  const parts = data.candidates?.[0]?.content?.parts ?? [];
  const img = parts.find((part) => part.inlineData);
  if (!img?.inlineData) {
    throw new Error(`No image in Gemini response: ${JSON.stringify(data).slice(0, 500)}`);
  }

  return { buffer: Buffer.from(img.inlineData.data, "base64"), mime: img.inlineData.mimeType };
}

async function postHasHeroImage(id: string): Promise<boolean> {
  const doc = await client.fetch<{ heroImage?: { asset?: unknown } } | null>(
    `*[_id == $id][0]{ heroImage }`,
    { id },
  );
  return Boolean(doc?.heroImage?.asset);
}

async function postExists(id: string): Promise<boolean> {
  const doc = await client.fetch<{ _id: string } | null>(
    `*[_id == $id][0]{ _id }`,
    { id },
  );
  return Boolean(doc);
}

async function processTopic(topic: Topic, force: boolean): Promise<"skipped" | "done"> {
  const ids = LOCALES.map((loc) => ({ loc, id: `post.${loc}.${topic.slugs[loc]}` }));

  if (!force) {
    const checks = await Promise.all(ids.map(({ id }) => postHasHeroImage(id)));
    if (checks.every(Boolean)) {
      console.log(`  ↷ already has hero image on every locale — skipping (pass --force to override)`);
      return "skipped";
    }
  }

  console.log(`  • generating via ${GEMINI_MODEL}…`);
  const { buffer, mime } = await generateImage(topic.prompt);
  const ext = mime === "image/png" ? "png" : "jpg";
  const primarySlug = topic.slugs[LOCALES[0]];

  if (ASSET_MODE === "repo-copy") {
    const localPath = resolve(BLOG_IMAGES_DIR, `${primarySlug}.${ext}`);
    await writeFile(localPath, buffer);
    console.log(`  • wrote ${localPath} (${(buffer.length / 1024).toFixed(0)} KB, ${mime})`);
  } else {
    console.log(`  • skipping local copy (ASSET_MODE = sanity-only)`);
  }

  console.log(`  • uploading to Sanity…`);
  const asset = await client.assets.upload("image", buffer, {
    filename: `blog-hero-${primarySlug}.${ext}`,
    contentType: mime,
  });
  console.log(`  • asset ${asset._id}`);

  // §1.B4 default = independent: posts can exist in any subset of locales.
  // Check each locale doc and skip the ones that don't have a post for this topic.
  const existence = await Promise.all(ids.map(({ id }) => postExists(id)));
  const present = ids.filter((_, i) => existence[i]);
  const missing = ids.filter((_, i) => !existence[i]);
  for (const { loc, id } of missing) {
    console.log(`  ↷ no post for ${loc} (${id}) — skipping that locale`);
  }

  for (const { loc, id } of present) {
    await client
      .patch(id)
      .set({
        heroImage: {
          _type: "image",
          asset: { _type: "reference", _ref: asset._id },
          alt: topic.alt[loc],
        },
      })
      .commit();
    console.log(`  ✓ patched ${id}`);
  }

  return "done";
}

async function main() {
  if (!existsSync(BLOG_IMAGES_DIR)) await mkdir(BLOG_IMAGES_DIR, { recursive: true });

  const rawArgs = process.argv.slice(2);
  const force = rawArgs.includes("--force");
  const slugArgs = rawArgs.filter((arg) => !arg.startsWith("--"));
  const selected = slugArgs.length
    ? TOPICS.filter((t) => slugArgs.includes(t.slugs[LOCALES[0]]))
    : TOPICS;

  if (slugArgs.length && selected.length !== slugArgs.length) {
    const known = new Set(TOPICS.map((t) => t.slugs[LOCALES[0]]));
    const unknown = slugArgs.filter((a) => !known.has(a));
    throw new Error(`Unknown slug(s): ${unknown.join(", ")}`);
  }

  console.log(`Processing ${selected.length} topic(s) with ${GEMINI_MODEL}…`);
  for (const topic of selected) {
    console.log(`\n[${topic.slugs[LOCALES[0]]}]`);
    await processTopic(topic, force);
  }

  console.log("\nDone.");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
```

### 20.4 Frontend integration

- Hero image rendered via Next/Image with `priority`, `fill`, `sizes` (see §14), and `placeholder="blur"` + `blurDataURL={post.heroImage.lqip}` from the Sanity metadata.
- Per §1.J3 keep (or skip) the repo copy under `public/images/blog/<primary-slug>.<ext>` alongside the Sanity upload. The frontend always reads from Sanity CDN; the repo copy exists only for git history, design review, and disaster recovery.
- Subtle scroll parallax allowed on the article hero per §14 — must preserve `priority` and wrap the parallax transform inside the aspect-locked container so CLS stays zero.
- Re-run the generator with `--force <slug>` to regenerate a single article's hero without affecting the others.
- Single image per topic is shared across all locales by default (one asset, per-locale alt text). If a project needs locale-specific imagery (e.g. text-bearing imagery that differs per language), split each topic into one `TOPICS` entry per locale.
