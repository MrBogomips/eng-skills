#!/usr/bin/env node
// Translations of the pages scripts/prepare.mjs writes from the repository's English files (the setup page,
// and the skill and agent pages made from a README or from the front matter). A translation is a committed
// file, site/i18n/<lang>/<page>.md, whose front matter records the file the English page comes from and the
// hash of the English text it was translated from:
//
//   ---
//   title: "Installa e configura eng-skills"
//   description: "…"
//   source: "README.md"
//   sourceHash: "sha256:…"
//   ---
//
// prepare.mjs writes the translated page only while the hash matches the English page it makes today; once
// the English text changes, the page goes back to Starlight's untranslated fallback and the build warns.
//
//   node scripts/i18n.mjs status            translations that are fresh, stale or missing (--check: exit 1 unless all fresh)
//   node scripts/i18n.mjs source <page>     the English text to translate, as hashed (page: setup, skills/<name>, agents/<name>)
//   node scripts/i18n.mjs stamp <page>      records the current source and hash in the Italian translation
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { blocks, frontmatter, githubSlug, parseFrontmatter, REPO_URL, SITE_NAME, urlPath } from "./pages.mjs";

export const TRANSLATED_LANGS = ["it"];
const TITLE_RANGE = [30, 60];
const DESCRIPTION_RANGE = [70, 160];
const BASE = `/${SITE_NAME}/`;

/** The body of a generated page, without its front matter, as translations hash and translate it. */
export function englishText(page) {
  return parseFrontmatter(page).body.trim();
}

/** The hash a translation records: of the English text, with line ends made `\n`. */
export function sourceHash(text) {
  return `sha256:${createHash("sha256").update(text.replace(/\r\n?/g, "\n").trim()).digest("hex")}`;
}

/** Where the translation of a page lives, relative to `site/`. */
export const translationPath = (lang, id) => `i18n/${lang}/${id}.md`;

/** The `## `/`### ` headings of some Markdown, outside code fences, in order. */
function headings(markdown) {
  return blocks(markdown)
    .filter((b) => !b.code)
    .flatMap((b) => b.text.split("\n"))
    .map((line) => /^ {0,3}(#{2,6}) +(.+?)(?: +#+)? *$/.exec(line))
    .filter(Boolean)
    .map((m) => ({ level: m[1].length, text: m[2] }));
}

/**
 * The translated body with each heading given the anchor of its English twin (`## <a id="usage" />Uso`), so
 * links to `#usage` keep working, and links to the English site moved to the language's own pages.
 * Throws when the headings differ in number or level from the English text.
 */
export function localizeBody(body, english, lang) {
  const theirs = headings(english);
  const ours = headings(body);
  const same = theirs.length === ours.length && theirs.every((h, i) => h.level === ours[i].level);
  if (!same) throw new Error(`its headings (${ours.length}) do not match the English page's (${theirs.length}) in number and level`);
  let n = 0;
  // Only link targets: GitHub URLs (…/eng-skills/blob/…), code and prose that name a path stay as written.
  const englishLink = new RegExp(`\\]\\(${BASE}(?!${lang}/)`, "g");
  return blocks(body)
    .map((b) => {
      if (b.code) return b.text;
      return b.text
        .split("\n")
        .map((line) => {
          const m = /^( {0,3}#{2,6} +)(.+)$/.exec(line);
          if (!m) return line;
          const slug = githubSlug(theirs[n++].text);
          return m[2].startsWith("<a id=") ? line : `${m[1]}<a id="${slug}" />${m[2]}`;
        })
        .join("\n")
        .replace(englishLink, `](${BASE}${lang}/`);
    })
    .join("\n");
}

/** Problems with a translation's front matter: missing fields, or a title or description out of range. */
export function translationProblems(data) {
  const problems = [];
  for (const key of ["title", "description", "source", "sourceHash"]) if (!data[key]) problems.push(`no ${key}`);
  const titled = (data.title ?? "").length + ` · ${SITE_NAME}`.length;
  if (data.title && (titled < TITLE_RANGE[0] || titled > TITLE_RANGE[1])) problems.push(`title is ${titled} characters with " · ${SITE_NAME}", not ${TITLE_RANGE.join(" to ")}`);
  const d = (data.description ?? "").length;
  if (data.description && (d < DESCRIPTION_RANGE[0] || d > DESCRIPTION_RANGE[1])) problems.push(`description is ${d} characters, not ${DESCRIPTION_RANGE.join(" to ")}`);
  return problems;
}

/**
 * The state of a page's translation: `{ state: "fresh" | "stale" | "missing", page?, reason? }`. A fresh one
 * carries the page to write: its title and description, the English page's sidebar label, an edit link to
 * the English source (translations follow it), and its own dates. One with no hash yet is stale. Throws on a
 * translation it cannot use.
 */
export function translate({ english, translation, lang, file, history }) {
  if (translation === undefined) return { state: "missing" };
  const { data, body } = parseFrontmatter(translation);
  const problems = translationProblems(data).filter((p) => !/^no source(Hash)?$/.test(p));
  if (problems.length) throw new Error(`${file}: ${problems.join("; ")}`);
  const text = englishText(english);
  if (!data.sourceHash) return { state: "stale", reason: "not stamped yet: run node scripts/i18n.mjs stamp" };
  if (data.sourceHash !== sourceHash(text)) return { state: "stale", reason: `${data.source} changed since it was translated` };
  const label = /\nsidebar:\n {2}label: (.+)\n/.exec(english)?.[1];
  let localized;
  try {
    localized = localizeBody(body.trim(), text, lang);
  } catch (err) {
    throw new Error(`${file}: ${err.message}`);
  }
  const page =
    frontmatter({
      title: data.title,
      description: data.description,
      sidebar: label ? { label: parseLabel(label) } : undefined,
      editUrl: `${REPO_URL}/edit/main/${urlPath(data.source)}`,
      published: history.published,
      lastUpdated: history.updated ?? history.published,
    }) + `\n${localized}\n`;
  return { state: "fresh", page };
}

/** A front matter value as frontmatter() writes it (JSON-quoted), or bare as a hand-written page may have it. */
function parseLabel(value) {
  try {
    return JSON.parse(value);
  } catch {
    return value.trim();
  }
}

/** A translation with its `source` and `sourceHash` set to those of the English page it translates. */
export function stamp(translation, english, source) {
  const { raw, body } = parseFrontmatter(translation);
  const kept = raw.split("\n").filter((l) => l && !/^(source|sourceHash)\s*:/.test(l));
  const extra = frontmatter({ source, sourceHash: sourceHash(englishText(english)) }).split("\n").slice(1, -2);
  return `---\n${[...kept, ...extra].join("\n")}\n---\n${body}`;
}

async function main(argv) {
  const site = resolve(dirname(fileURLToPath(import.meta.url)), "..");
  const { plan } = await import("./prepare.mjs");
  const { translations, english } = plan(site);
  const [command, id] = argv;
  if (command === "status") {
    for (const t of translations) console.log(`${t.state.padEnd(7)} ${t.lang}/${t.id}  ${t.file}${t.reason ? `  (${t.reason})` : ""}`);
    const open = translations.filter((t) => t.state !== "fresh");
    console.log(`${translations.length - open.length} of ${translations.length} translations fresh`);
    return argv.includes("--check") && open.length ? 1 : 0;
  }
  const page = english.get(id);
  if ((command === "source" || command === "stamp") && !page) {
    console.error(`i18n: no generated page "${id}"; pages: ${[...english.keys()].join(", ")}`);
    return 2;
  }
  if (command === "source") {
    process.stdout.write(`${englishText(page.text)}\n`);
    return 0;
  }
  if (command === "stamp") {
    const lang = argv[2] ?? TRANSLATED_LANGS[0];
    const file = join(site, translationPath(lang, id));
    if (!existsSync(file)) {
      console.error(`i18n: ${relative(site, file)} does not exist`);
      return 2;
    }
    writeFileSync(file, stamp(readFileSync(file, "utf8"), page.text, page.source));
    console.log(`i18n: ${relative(site, file)} stamped from ${page.source}`);
    return 0;
  }
  console.error("usage: node scripts/i18n.mjs status [--check] | source <page> | stamp <page> [lang]");
  return 2;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv.slice(2)).then(
    (code) => process.exit(code),
    (err) => {
      console.error(`i18n: ${err.message}`);
      process.exit(1);
    },
  );
}
