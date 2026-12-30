#!/usr/bin/env node
// Checks the site's sources with Node alone, before anything is installed; the harness gates (build,
// browser, previews) run in the Pages workflow. Fails (exit 1) on: AI attribution or AI-service links in a
// source; a README with no install commands for the home page; a hand-written page in one language only; a
// hand-written page for a skill or agent the repository does not ship, or that the skill's own README has
// replaced; a link between pages that leaves the page's language; a link to a page that will not exist or to
// an anchor the target page does not declare; a translation in i18n/ with incomplete front matter, a title or
// description out of range, or no generated page to translate; a skill or agent that relations.json leaves out, or a file
// or relation in it that the plugins' own files never name. Prints one line per problem.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { TRANSLATED_LANGS, translationProblems } from "./scripts/i18n.mjs";
import { MAIN_PLUGIN_DIR, parseFrontmatter, readmeInstall } from "./scripts/pages.mjs";
import { components, GUIDES, pagePrefix, pluginPageId, plugins, ROOT_PAGES } from "./scripts/prepare.mjs";
import { checkRelations } from "./scripts/relations.mjs";

/** AI attribution and AI-service links: never in the site, the commits or the pull request. */
export const FORBIDDEN = [
  /claude\.ai\/(code|chat|artifact)/i,
  /anthropic\.com/i,
  /co-authored-by/i,
  /generated (with|by) (claude|ai|chatgpt|codex|gemini)/i,
  /claude-session/i,
  /🤖/u,
];

const BASE = "/eng-skills/";
const KINDS = { skill: "skills", agent: "agents" };

function walk(dir) {
  if (!existsSync(dir)) return [];
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f);
    return statSync(p).isDirectory() ? walk(p) : [p];
  });
}

const anchorsOf = (text) => new Set([...text.matchAll(/<a id="([^"]+)"\s*\/?>/g)].map((m) => m[1]));

/** Links to the site's own pages in a page's text: { lang, page, anchor }. */
export function siteLinks(text) {
  const re = /\/eng-skills\/(it\/)?((?:[a-z0-9-]+\/)*)(#[a-z0-9-]+)?(?=[)"'\s])/g;
  return [...text.matchAll(re)].map((m) => ({
    lang: m[1] ? "it" : "en",
    page: m[2].replace(/\/$/, "") || "index",
    anchor: m[3]?.slice(1),
  }));
}

/** The committed pages, by language: page id → { file, text }. */
function writtenPages(siteDir, repoDir) {
  const pages = { en: new Map(), it: new Map() };
  const add = (lang, id, file) => pages[lang].set(id, { file, text: readFileSync(file, "utf8") });
  const docs = join(siteDir, "src/content/docs");
  const folders = plugins(repoDir).flatMap((plugin) => Object.values(KINDS).map((kind) => `${pagePrefix(plugin)}${kind}`));
  for (const lang of ["en", "it"]) {
    const dir = lang === "en" ? docs : join(docs, lang);
    if (!existsSync(dir)) continue;
    for (const f of readdirSync(dir).filter((f) => /\.mdx?$/.test(f))) {
      const id = f.replace(/\.mdx?$/, "");
      if (![...ROOT_PAGES, ...GUIDES].includes(id)) add(lang, id, join(dir, f));
    }
    for (const id of GUIDES) {
      const file = join(siteDir, "pages", lang === "en" ? "" : lang, `${id}.mdx`);
      if (existsSync(file)) add(lang, id, file);
    }
    for (const folder of folders) {
      const src = join(siteDir, "pages", lang === "en" ? "" : lang, folder);
      if (!existsSync(src)) continue;
      for (const f of readdirSync(src).filter((f) => f.endsWith(".mdx"))) add(lang, `${folder}/${f.slice(0, -4)}`, join(src, f));
    }
  }
  return pages;
}

export function checkSources(siteDir, repoDir = resolve(siteDir, "..")) {
  const problems = [];
  const sources = ["src", "pages", "i18n", "scripts", "astro.config.mjs", "README.md"]
    .flatMap((p) => (statSync(join(siteDir, p), { throwIfNoEntry: false })?.isDirectory() ? walk(join(siteDir, p)) : [join(siteDir, p)]))
    .filter((f) => existsSync(f) && /\.(mdx?|astro|mjs|ts|css|json)$/.test(f));
  for (const file of sources) {
    const text = readFileSync(file, "utf8");
    for (const re of FORBIDDEN) if (re.test(text)) problems.push(`${relative(siteDir, file)}: forbidden text ${re}`);
  }

  const readme = join(repoDir, MAIN_PLUGIN_DIR, "README.md");
  if (!existsSync(readme) || !readmeInstall(readFileSync(readme, "utf8"))) problems.push(`${MAIN_PLUGIN_DIR}/README.md: no code block in an Installation section, which the home page shows`);

  const pages = writtenPages(siteDir, repoDir);
  const all = components(repoDir);
  const shipped = new Set(all.map((c) => c.page));
  const withReadme = new Set(all.filter((c) => c.readme && existsSync(join(repoDir, c.readme))).map((c) => c.page));
  // Pages written before the build, in English only: the Italian site shows them untranslated.
  const generated = new Set(["404", ...ROOT_PAGES, ...plugins(repoDir).map((p) => pluginPageId(p).replace(/\/index$/, "")), ...[...shipped].filter((id) => !pages.en.has(id))]);

  for (const [lang, other] of [["en", "it"], ["it", "en"]]) {
    for (const [id, page] of pages[lang]) {
      if (id !== "404" && !pages[other].has(id)) problems.push(`${relative(siteDir, page.file)}: no ${other === "it" ? "Italian" : "English"} page`);
      if (/(^|\/)(skills|agents)\//.test(id) && !shipped.has(id)) problems.push(`${relative(siteDir, page.file)}: the repository ships no ${id.replace(/(^|\/)(skill|agent)s\//, "$1$2 ")}`);
      if (withReadme.has(id)) problems.push(`${relative(siteDir, page.file)}: the page now comes from the skill's README; delete this file`);
    }
  }

  // Translations of the generated pages: usable front matter, and a generated page to translate.
  const translatable = new Set(["principles", ...plugins(repoDir).map(pluginPageId), ...[...shipped].filter((id) => !pages.en.has(id))]);
  for (const lang of TRANSLATED_LANGS) {
    const dir = join(siteDir, "i18n", lang);
    for (const file of walk(dir).filter((f) => f.endsWith(".md"))) {
      const id = relative(dir, file).slice(0, -3);
      const where = relative(siteDir, file);
      if (!translatable.has(id)) problems.push(`${where}: no generated page ${id} to translate (it has a hand-written page, or the repository ships no such component)`);
      for (const p of translationProblems(parseFrontmatter(readFileSync(file, "utf8")).data)) problems.push(`${where}: ${p}`);
    }
  }

  for (const lang of ["en", "it"]) {
    for (const [, page] of pages[lang]) {
      const where = relative(siteDir, page.file);
      for (const link of siteLinks(page.text)) {
        if (link.lang !== lang) problems.push(`${where}: links to the ${link.lang} page ${link.page}`);
        const target = pages[link.lang].get(link.page) ?? (link.lang === "en" ? undefined : pages.en.get(link.page));
        if (!target && !generated.has(link.page)) {
          problems.push(`${where}: links to a missing page ${link.lang}/${link.page}`);
          continue;
        }
        if (link.anchor && target && !anchorsOf(target.text).has(link.anchor)) {
          problems.push(`${where}: links to #${link.anchor}, which ${link.lang}/${link.page} does not declare`);
        }
      }
    }
  }
  return [...problems, ...checkRelations(siteDir, repoDir, all)];
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const problems = checkSources(dirname(fileURLToPath(import.meta.url)));
  for (const p of problems) console.error(p);
  if (problems.length) process.exit(1);
  console.log("site: sources checked");
}
