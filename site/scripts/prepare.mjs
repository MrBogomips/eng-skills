#!/usr/bin/env node
// Writes the site pages that come from elsewhere in the repository, before every build, so the site keeps
// no second copy of them (all are ignored by git):
// - src/content/docs/setup.md, from the install, usage and configuration sections of README.md;
// - one page per skill (skills/<name>/) and per agent (agents/<name>.md), under skills/ and agents/. The
//   source of each, in order of preference: the skill's own README.md; a hand-written page in pages/
//   (pages/<kind>/<name>.mdx, with its Italian twin under pages/it/); a short page from the front matter.
// Pages from a README or the front matter exist in English only: the Italian site shows them as
// untranslated pages. A new skill or agent therefore gets its page, and its sidebar entry, with no change
// to the site.
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { parseFrontmatter, readmePage, setupPage, stubPage, writtenPage } from "./pages.mjs";

const SITE = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const LANGS = ["en", "it"];
const KINDS = { skill: "skills", agent: "agents" };

/** The skills and agents the repository ships: { kind, name, source, readme }. */
export function components(root) {
  const list = (dir) => (existsSync(dir) ? readdirSync(dir, { withFileTypes: true }) : []);
  const skills = list(join(root, "skills"))
    .filter((d) => d.isDirectory() && existsSync(join(root, "skills", d.name, "SKILL.md")))
    .map((d) => ({ kind: "skill", name: d.name, dir: `skills/${d.name}`, source: `skills/${d.name}/SKILL.md`, readme: `skills/${d.name}/README.md` }));
  const agents = list(join(root, "agents"))
    .filter((f) => f.isFile() && f.name.endsWith(".md") && f.name !== "README.md")
    .map((f) => ({ kind: "agent", name: f.name.slice(0, -3), dir: "agents", source: `agents/${f.name}` }));
  return [...skills, ...agents].sort((a, b) => a.kind.localeCompare(b.kind) || a.name.localeCompare(b.name));
}

/** First and last commit dates of a file (YYYY-MM-DD); today for a file git does not know yet. */
function history(repo, path) {
  const today = new Date().toISOString().slice(0, 10);
  try {
    const out = execFileSync("git", ["log", "--follow", "--format=%cs", "--", path], { cwd: repo, encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim().split("\n").filter(Boolean);
    return out.length ? { published: out.at(-1), updated: out[0] } : { published: today };
  } catch {
    return { published: today };
  }
}

function write(path, text) {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, text);
}

/**
 * The pages to write for the site in `site/`: `{ pages: Map<path, text>, made: string[] }`, where `made`
 * says how each component page was made. Reads only; throws on the first source it cannot turn into a page.
 */
export function plan(site = SITE) {
  const repo = resolve(site, "..");
  const docs = join(site, "src/content/docs");
  const read = (path) => readFileSync(join(repo, path), "utf8");
  const dated = (path) => history(repo, path);
  const pages = new Map([[join(docs, "setup.md"), setupPage(read("README.md"), dated("README.md"))]]);
  const made = [];
  for (const c of components(repo)) {
    const out = (lang, ext) => join(docs, lang === "en" ? "" : lang, KINDS[c.kind], `${c.name}.${ext}`);
    const written = writtenSources(relative(repo, site), c);
    if (c.readme && existsSync(join(repo, c.readme))) {
      pages.set(out("en", "md"), readmePage({ name: c.name, kind: c.kind, readme: read(c.readme), dir: c.dir, history: dated(c.readme) }));
      const superseded = written.filter((p) => existsSync(join(repo, p)));
      made.push(`${c.kind} ${c.name}: README${superseded.length ? ` (no longer used, can be deleted: ${superseded.join(", ")})` : ""}`);
    } else if (existsSync(join(repo, written[0]))) {
      LANGS.forEach((lang, i) => {
        if (existsSync(join(repo, written[i]))) pages.set(out(lang, "mdx"), writtenPage(read(written[i]), { source: written[i], history: dated(written[i]) }));
      });
      made.push(`${c.kind} ${c.name}: written page`);
    } else {
      const { data } = parseFrontmatter(read(c.source));
      pages.set(out("en", "md"), stubPage({ name: c.name, kind: c.kind, description: data.description, source: c.source, history: dated(c.source) }));
      made.push(`${c.kind} ${c.name}: front matter`);
    }
  }
  return { pages, made };
}

/** The hand-written pages of a component, English then Italian, as repository paths. */
export function writtenSources(siteDir, c) {
  return LANGS.map((lang) => `${siteDir}/pages/${lang === "en" ? "" : `${lang}/`}${KINDS[c.kind]}/${c.name}.mdx`);
}

/**
 * Writes every generated page of the site in `site/`, replacing the previous ones only once all of them were
 * made, so a failure leaves the last good set in place. Returns how each component page was made.
 */
export function prepare(site = SITE) {
  const { pages, made } = plan(site);
  const docs = join(site, "src/content/docs");
  for (const lang of LANGS) for (const dir of Object.values(KINDS)) rmSync(join(docs, lang === "en" ? "" : lang, dir), { recursive: true, force: true });
  for (const [path, text] of pages) write(path, text);
  return made;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  try {
    const made = prepare();
    console.log(`prepare: setup page and ${made.length} component pages written`);
    for (const line of made) console.log(`  ${line}`);
  } catch (err) {
    console.error(`prepare: ${err.message}`);
    process.exit(1);
  }
}
