#!/usr/bin/env node
// Writes the site pages that come from elsewhere in the repository, before every build, so the site keeps
// no second copy of them (all are ignored by git):
// - one page per plugin, from its README: at setup for eng-skills, at <plugin>/ for the others;
// - method and story, from pages/;
// - principles, from the principles every plugin carries, and tools, from relations.json: what each skill and agent
//   reads and writes;
// - one page per skill and per agent of every plugin under plugins/: at skills/<name> and agents/<name> for
//   eng-skills, whose addresses predate the other plugins, and at <plugin>/skills/<name> and
//   <plugin>/agents/<name> for the others. The source of each, in order of preference: the skill's own
//   README.md; a hand-written page in pages/ (pages/<page>.mdx, with its Italian twin under pages/it/); a short
//   page from the front matter.
// Pages from a plugin's README, a skill's README or the front matter are translated by committed files under
// i18n/<lang>/ (see scripts/i18n.mjs): a translation is used while the English text it was made from is
// unchanged; otherwise, or with none, the Italian site shows the English page as untranslated, and the run
// warns. In every page, the first citation of a skill or an agent in each section links to its page. A new skill or agent therefore gets its page, and its sidebar entry, with no change to the site.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { TRANSLATED_LANGS, translate, translationPath } from "./i18n.mjs";
import { linkNames, MAIN_PLUGIN, MAIN_PLUGIN_DIR, parseFrontmatter, pluginPage, principlesPage, readmePage, stubPage, writtenPage } from "./pages.mjs";
import { RELATIONS, relationsPage } from "./relations.mjs";
import { en } from "../src/components/home/text.en.ts";
import { it } from "../src/components/home/text.it.ts";

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const LANGS = ["en", "it"];
const KINDS = { skill: "skills", agent: "agents" };
/** The pages written at the root of the site, besides the components' (ignored by git). */
export const ROOT_PAGES = ["setup", "principles", "tools"];
/** The hand-written pages of pages/ that present no component: the method and a worked example. */
export const GUIDES = ["method", "story"];

const list = (dir) => (existsSync(dir) ? readdirSync(dir, { withFileTypes: true }) : []);

/** The plugins the repository hosts, eng-skills first: the folders of plugins/ with a manifest. */
export function plugins(root) {
  return list(join(root, "plugins"))
    .filter((d) => d.isDirectory() && existsSync(join(root, "plugins", d.name, ".claude-plugin/plugin.json")))
    .map((d) => d.name)
    .sort((a, b) => Number(b === MAIN_PLUGIN) - Number(a === MAIN_PLUGIN) || a.localeCompare(b));
}

/** Where the pages of a plugin's components live, under the site's root: "" for eng-skills. */
export const pagePrefix = (plugin) => (plugin === MAIN_PLUGIN ? "" : `${plugin}/`);

/** The page of a plugin: "setup" for eng-skills. */
export const pluginPageId = (plugin) => (plugin === MAIN_PLUGIN ? "setup" : `${plugin}/index`);

/** The skills and agents the repository ships, plugin by plugin: { plugin, kind, name, page, dir, source, readme }. */
export function components(root) {
  return plugins(root).flatMap((plugin) => {
    const home = `plugins/${plugin}`;
    const page = (kind, name) => `${pagePrefix(plugin)}${KINDS[kind]}/${name}`;
    const skills = list(join(root, home, "skills"))
      .filter((d) => d.isDirectory() && existsSync(join(root, home, "skills", d.name, "SKILL.md")))
      .map((d) => ({ plugin, kind: "skill", name: d.name, page: page("skill", d.name), dir: `${home}/skills/${d.name}`, source: `${home}/skills/${d.name}/SKILL.md`, readme: `${home}/skills/${d.name}/README.md` }));
    const agents = list(join(root, home, "agents"))
      .filter((f) => f.isFile() && f.name.endsWith(".md") && f.name !== "README.md")
      .map((f) => f.name.slice(0, -3))
      .map((name) => ({ plugin, kind: "agent", name, page: page("agent", name), dir: `${home}/agents`, source: `${home}/agents/${name}.md` }));
    return [...skills, ...agents].sort((a, b) => a.kind.localeCompare(b.kind) || a.name.localeCompare(b.name));
  });
}

/**
 * First and last commit dates of a file (YYYY-MM-DD); today for a file git does not know yet. A plugin's history
 * may come from a repository of its own, where the plugin was the root: `git log --follow` stops at the import,
 * so the commits of the file's path in that repository are read too.
 */
function history(repo, path, { imported = false } = {}) {
  const today = new Date().toISOString().slice(0, 10);
  const log = (...args) => execFileSync("git", ["log", "--format=%cs", ...args], { cwd: repo, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).split("\n").filter(Boolean);
  try {
    const before = imported ? log("--full-history", "--no-merges", "--", path.replace(/^plugins\/[^/]+\//, "")) : [];
    const out = [...log("--follow", "--", path), ...before].sort();
    return out.length ? { published: out[0], updated: out.at(-1) } : { published: today };
  } catch {
    return { published: today };
  }
}

function write(path, text) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, text);
}

/**
 * The pages to write for the site in `site/`: `{ pages: Map<path, text>, made: string[], english, translations }`.
 * `made` says how each component page was made; `english` holds the generated English pages that translations
 * follow (page id → { text, source }); `translations` the state of each one's translation. Reads only; throws
 * on the first source or translation it cannot turn into a page.
 */
export function plan(site = SITE) {
  const repo = resolve(site, "..");
  const docs = join(site, "src/content/docs");
  const read = (path) => readFileSync(join(repo, path), "utf8");
  const dated = (path, options) => history(repo, path, options);
  const all = components(repo);
  /** The site's page for a file of the repository: a skill's README, an agent's file, a plugin's README. */
  const targets = new Map([
    ...all.map((c) => [c.readme ?? c.source, c.page]),
    ...plugins(repo).map((plugin) => [`plugins/${plugin}/README.md`, pluginPageId(plugin)]),
  ]);
  const english = new Map();
  const pages = new Map();
  const add = (id, text, source) => {
    english.set(id, { text, source });
    pages.set(join(docs, `${id}.md`), text);
  };
  for (const plugin of plugins(repo)) {
    const source = `plugins/${plugin}/README.md`;
    add(pluginPageId(plugin), pluginPage({ plugin, readme: read(source), history: dated(source, { imported: plugin !== MAIN_PLUGIN }), pages: targets }), source);
  }
  const principles = `${MAIN_PLUGIN_DIR}/PRINCIPLES.md`;
  if (existsSync(join(repo, principles))) add("principles", principlesPage({ text: read(principles), source: principles, history: dated(principles) }), principles);
  const made = [];
  for (const c of all) {
    const imported = c.plugin !== MAIN_PLUGIN;
    const label = `${imported ? `${c.plugin} ` : ""}${c.kind} ${c.name}`;
    const out = (lang, ext) => join(docs, lang === "en" ? "" : lang, `${c.page}.${ext}`);
    const written = writtenSources(relative(repo, site), c);
    if (c.readme && existsSync(join(repo, c.readme))) {
      const text = readmePage({ name: c.name, kind: c.kind, readme: read(c.readme), dir: c.dir, history: dated(c.readme, { imported }), pages: targets });
      add(c.page, text, c.readme);
      const superseded = written.filter((p) => existsSync(join(repo, p)));
      made.push(`${label}: README${superseded.length ? ` (no longer used, can be deleted: ${superseded.join(", ")})` : ""}`);
    } else if (existsSync(join(repo, written[0]))) {
      LANGS.forEach((lang, i) => {
        if (existsSync(join(repo, written[i]))) pages.set(out(lang, "mdx"), writtenPage(read(written[i]), { source: written[i], history: dated(written[i]) }));
      });
      made.push(`${label}: written page`);
    } else {
      const { data } = parseFrontmatter(read(c.source));
      const text = stubPage({ name: c.name, kind: c.kind, plugin: c.plugin, description: data.description, source: c.source, history: dated(c.source, { imported }) });
      add(c.page, text, c.source);
      made.push(`${label}: front matter`);
    }
  }
  const translations = [];
  for (const lang of TRANSLATED_LANGS) {
    for (const [id, page] of english) {
      const file = `${relative(repo, site)}/${translationPath(lang, id)}`;
      const path = join(repo, file);
      const translation = existsSync(path) ? readFileSync(path, "utf8") : undefined;
      const result = translate({ english: page.text, translation, lang, file, history: dated(file) });
      if (result.page) pages.set(join(docs, lang, `${id}.md`), result.page);
      translations.push({ lang, id, file, state: result.state, reason: result.reason });
    }
  }
  const relations = join(site, RELATIONS);
  if (existsSync(relations)) {
    const { tools } = JSON.parse(readFileSync(relations, "utf8"));
    const history = dated(`${relative(repo, site)}/${RELATIONS}`);
    for (const lang of LANGS) pages.set(join(docs, lang === "en" ? "" : lang, "tools.md"), relationsPage({ tools, components: all, plugins: plugins(repo), questions: { en, it }[lang].areas.questions, lang, history }));
  }
  for (const id of GUIDES) {
    for (const lang of LANGS) {
      const file = `${relative(repo, site)}/pages/${lang === "en" ? "" : `${lang}/`}${id}.mdx`;
      if (existsSync(join(repo, file))) pages.set(join(docs, lang === "en" ? "" : lang, `${id}.mdx`), writtenPage(read(file), { source: file, history: dated(file) }));
    }
  }
  // Last, so that a translation follows the English text as its author wrote it.
  const names = new Map([...plugins(repo).map((plugin) => [plugin, pluginPageId(plugin)]), ...all.map((c) => [c.name, c.page])]);
  for (const [path, text] of pages) {
    const id = relative(docs, path).replace(/\.mdx?$/, "");
    const lang = LANGS.find((l) => l !== "en" && id.startsWith(`${l}/`)) ?? "en";
    pages.set(path, linkNames(text, names, { self: lang === "en" ? id : id.slice(lang.length + 1), lang }));
  }
  return { pages, made, english, translations };
}

/** The hand-written pages of a component, English then Italian, as repository paths. */
export function writtenSources(siteDir, c) {
  return LANGS.map((lang) => `${siteDir}/pages/${lang === "en" ? "" : `${lang}/`}${c.page}.mdx`);
}

/**
 * Writes every generated page of the site in `site/`, replacing the previous ones only once all of them were
 * made, so a failure leaves the last good set in place. Returns how each component page was made.
 */
export function prepare(site = SITE) {
  const { pages, made, translations } = plan(site);
  const docs = join(site, "src/content/docs");
  const generated = [...Object.values(KINDS), ...plugins(resolve(site, "..")).map(pagePrefix).filter(Boolean)];
  for (const lang of LANGS) for (const dir of generated) rmSync(join(docs, lang === "en" ? "" : lang, dir), { recursive: true, force: true });
  for (const lang of LANGS) for (const page of ROOT_PAGES) rmSync(join(docs, lang === "en" ? "" : lang, `${page}.md`), { force: true });
  for (const lang of LANGS) for (const page of GUIDES) rmSync(join(docs, lang === "en" ? "" : lang, `${page}.mdx`), { force: true });
  for (const [path, text] of pages) write(path, text);
  return { made, translations };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const { made, translations } = prepare();
    console.log(`prepare: ${made.length} component pages written, with the plugins' own`);
    for (const line of made) console.log(`  ${line}`);
    const fresh = translations.filter((t) => t.state === "fresh");
    console.log(`prepare: ${fresh.length} of ${translations.length} generated pages translated`);
    for (const t of translations.filter((t) => t.state !== "fresh")) {
      const why = t.state === "stale" ? `stale, ${t.reason}` : `missing, no ${t.file}`;
      console.warn(`prepare: warning: ${t.lang}/${t.id} shows the English page untranslated (${why}); see pnpm i18n:status`);
    }
  } catch (err) {
    console.error(`prepare: ${err.message}`);
    process.exit(1);
  }
}
