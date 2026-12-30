// Pure functions that turn the repository's files into site pages; scripts/prepare.mjs does the reading
// and writing. Every page gets a title that fits the harness's title rule (30 to 60 characters once the
// template adds " · eng-skills"), a description of 70 to 160 characters, a date (the pages are not
// committed, so Starlight cannot read one from git) and an edit link to the file it comes from.

export const SITE_NAME = "eng-skills";
export const REPO_URL = "https://github.com/MrBogomips/eng-skills";
/** The plugin whose pages have no plugin in their address: it predates the others. */
export const MAIN_PLUGIN = "eng-skills";
export const MAIN_PLUGIN_DIR = `plugins/${MAIN_PLUGIN}`;
const TITLE_SUFFIX = ` · ${SITE_NAME}`;
const TITLE_MIN = 30;
const TITLE_MAX = 60;
const DESCRIPTION_MIN = 70;
const DESCRIPTION_MAX = 160;

export const INSTALL_HEADING = /^install(ation)?\b/i;
/** The README sections a plugin's page leaves out: they are for whoever works on the repository. */
export const REPOSITORY_HEADING = /^(development|license|trial project|(suite )?conformance)\b/i;

/** Text with its byte-order mark dropped and its line ends made `\n`. */
export const normalize = (text) => text.replace(/^﻿/, "").replace(/\r\n?/g, "\n");

/**
 * Splits `---` front matter from the body. Reads `key: value` lines and folded or literal block scalars
 * (`key: >-` followed by indented lines); lists and nested maps are skipped.
 */
export function parseFrontmatter(text) {
  const normalized = normalize(text);
  const match = /^---\n([\s\S]*?)\n---(?:\n|$)/.exec(normalized);
  if (!match) return { data: {}, body: normalized, raw: "" };
  const data = {};
  const lines = match[1].split("\n");
  for (let i = 0; i < lines.length; i++) {
    const kv = /^([A-Za-z][\w-]*):\s*(.*)$/.exec(lines[i]);
    if (!kv || kv[2] === "") continue;
    if (/^[>|][-+]?$/.test(kv[2].trim())) {
      const block = [];
      while (i + 1 < lines.length && /^(\s+\S|\s*$)/.test(lines[i + 1])) block.push(lines[++i].trim());
      data[kv[1]] = block.join(kv[2].startsWith(">") ? " " : "\n").trim();
    } else data[kv[1]] = unquote(kv[2].trim());
  }
  return { data, body: normalized.slice(match[0].length), raw: match[1] };
}

function unquote(value) {
  if (/^".*"$/.test(value)) {
    try {
      return JSON.parse(value);
    } catch {
      return value.slice(1, -1);
    }
  }
  if (/^'.*'$/.test(value)) return value.slice(1, -1).replace(/''/g, "'");
  return value;
}

/**
 * Markdown cut into prose and fenced code blocks, in order: `{ code, lang, text }`. Joining the texts with
 * `\n` gives the input back. A fence closes only on a bare fence of the same character, at least as long.
 */
export function blocks(markdown) {
  const out = [];
  let lines = [];
  let fence = null;
  let lang = "";
  const flush = (code) => {
    if (lines.length) out.push({ code, lang: code ? lang : "", text: lines.join("\n") });
    lines = [];
  };
  for (const line of normalize(markdown).split("\n")) {
    if (!fence) {
      const open = /^ {0,3}(`{3,}|~{3,})(.*)$/.exec(line);
      if (open && !(open[1][0] === "`" && open[2].includes("`"))) {
        flush(false);
        fence = open[1];
        lang = open[2].trim().split(/\s+/)[0];
      }
      lines.push(line);
    } else {
      lines.push(line);
      const close = /^ {0,3}(`{3,}|~{3,})\s*$/.exec(line);
      if (close && close[1][0] === fence[0] && close[1].length >= fence.length) {
        flush(true);
        fence = null;
      }
    }
  }
  flush(Boolean(fence));
  return out;
}

/**
 * Splits Markdown into a preamble and its `## ` sections, ignoring headings inside code fences. A `# `
 * heading after the first section starts a section with no heading, so it never extends the one before.
 */
export function splitSections(markdown) {
  const preamble = [];
  const sections = [];
  let current = null;
  const push = (text) => (current ? current.lines : preamble).push(text);
  for (const block of blocks(markdown)) {
    if (block.code) {
      push(block.text);
      continue;
    }
    for (const line of block.text.split("\n")) {
      const heading = /^ {0,3}(#{1,2}) +(.+?)(?: +#+)? *$/.exec(line);
      if (heading && (heading[1] === "##" || sections.length)) {
        current = { heading: heading[1] === "##" ? heading[2] : null, lines: [line] };
        sections.push(current);
      } else push(line);
    }
  }
  return { preamble: preamble.join("\n"), sections: sections.map((s) => ({ heading: s.heading, text: s.lines.join("\n").trim() })) };
}

/** The first fenced code block of some Markdown: `{ lang, code }`, or undefined. */
export function firstCodeBlock(markdown) {
  const block = blocks(markdown).find((b) => b.code);
  if (!block) return undefined;
  const lines = block.text.split("\n");
  const closed = /^ {0,3}(`{3,}|~{3,})\s*$/.test(lines.at(-1)) && lines.length > 1;
  return { lang: block.lang || "text", code: lines.slice(1, closed ? -1 : undefined).join("\n") };
}

/** The first code block of the Installation (or Install) section of a README: `{ lang, code }`, or undefined. */
export function readmeInstall(readme) {
  const section = splitSections(readme).sections.find((s) => s.heading && INSTALL_HEADING.test(s.heading));
  return section && firstCodeBlock(section.text);
}

/** Plain text of the first paragraph of some Markdown, skipping headings, fences, tables and lists. */
export function firstParagraph(markdown) {
  const paragraphs = markdown.replace(/\r\n/g, "\n").split(/\n\s*\n/);
  const prose = paragraphs.find((p) => /^\s*[A-Za-z`*_[]/.test(p) && !/^\s*(#|```|~~~|\||[-*+] |\d+\. |<)/.test(p));
  return prose ? plain(prose) : "";
}

/** Markdown inline syntax removed: links keep their text, code and emphasis their content. */
export function plain(markdown) {
  return markdown
    .replace(/!\[[^\]]*\]\([^)]*\)/g, "")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/[`*_]/g, "")
    .replace(/\s+/g, " ")
    .trim();
}

/**
 * A description of 70 to 160 characters: whole sentences while they fit, else the first sentence cut at a
 * word. Returns "" when the text is shorter than 70 characters.
 */
export function describe(text) {
  const clean = plain(text).replace(/(^|\s)#+\s/g, "$1").replace(/:$/, ".");
  if (clean.length < DESCRIPTION_MIN) return "";
  const sentences = clean.split(/(?<=[.!?:])\s+/);
  let out = "";
  for (const s of sentences) {
    const next = out ? `${out} ${s}` : s;
    if (next.length > DESCRIPTION_MAX) break;
    out = next;
    if (out.length >= DESCRIPTION_MIN) break;
  }
  if (out.length >= DESCRIPTION_MIN) return out.replace(/:$/, ".");
  const cut = clean.slice(0, DESCRIPTION_MAX - 1);
  return `${cut.slice(0, cut.lastIndexOf(" "))}…`;
}

/**
 * The page title for a component, `<name> <kind>`, lengthened or shortened when the templated title
 * (`<title> · eng-skills`) would fall outside 30 to 60 characters. Starlight pages take no `seoTitle`.
 */
export function componentTitle(name, kind) {
  const fits = (title) => title.length + TITLE_SUFFIX.length >= TITLE_MIN && title.length + TITLE_SUFFIX.length <= TITLE_MAX;
  const title = [`${name} ${kind}`, `${name} ${kind} for Claude Code`, name].find(fits);
  if (!title) throw new Error(`${kind} "${name}": no page title of ${TITLE_MIN} to ${TITLE_MAX} characters fits this name`);
  return { title };
}

/** The anchor GitHub gives a heading: lowercase, punctuation dropped, spaces to hyphens. */
export function githubSlug(heading) {
  return plain(heading).toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, "").replace(/\s/g, "-");
}

/**
 * Relative links and images of a file at `dir` in the repository, made absolute: to the site's page when `pages`
 * (repository path to page id) has one for the target, else to GitHub. When `anchors` is given (the sections the
 * page keeps), a link to any other anchor goes to the file on GitHub.
 */
export function absoluteLinks(markdown, dir, anchors, pages = new Map()) {
  const root = `${REPO_URL}/blob/main/`;
  const base = `${root}${dir ? `${urlPath(dir)}/` : ""}`;
  const file = dir ? `${base}README.md` : REPO_URL;
  const rewrite = (text) =>
    text.replace(/(!?)\[([^\]]*)\]\((?!https?:|mailto:|\/)([^)\s]+)([^)]*)\)/g, (all, bang, label, target, rest) => {
      if (target.startsWith("#")) return anchors && !anchors.has(target.slice(1)) ? `[${label}](${file}${target}${rest})` : all;
      const url = new URL(target, base);
      const page = url.href.startsWith(root) && pages.get(decodeURIComponent(url.href.slice(root.length).split("#")[0]));
      if (page && !bang) return `[${label}](${siteUrl(page)}${url.hash}${rest})`;
      if (bang) url.searchParams.set("raw", "true");
      return `${bang}[${label}](${url.href}${rest})`;
    });
  return blocks(markdown)
    .map((b) => (b.code ? b.text : rewrite(b.text)))
    .join("\n");
}

/** The address of a page of the site, by its id; `ui-skills/index` is the page of `ui-skills/`. */
export const siteUrl = (id, lang = "en") => `/${SITE_NAME}/${lang === "en" ? "" : `${lang}/`}${id.replace(/(^|\/)index$/, "$1").replace(/([^/])$/, "$1/")}`;

/**
 * A finished page with the first citation, in each section, of every skill or agent of the repository linked to its page:
 * a name written as code, not in a heading, not in a link already. `names` maps a name to its page id.
 */
export function linkNames(page, names, { self, lang = "en" } = {}) {
  const head = /^---\n[\s\S]*?\n---\n/.exec(page)?.[0] ?? "";
  let seen = new Set();
  const cite = (all, label, code) => {
    if (label !== undefined) {
      const cited = /^`([^`]+)`$/.exec(label)?.[1] ?? label;
      if (names.has(cited)) seen.add(cited);
      return all;
    }
    if (!names.has(code) || names.get(code) === self || seen.has(code)) return all;
    seen.add(code);
    return `[${all}](${siteUrl(names.get(code), lang)})`;
  };
  const line = (text) => {
    if (/^ {0,3}#{1,6} /.test(text)) {
      if (/^ {0,3}#{2,3} /.test(text)) seen = new Set();
      return text;
    }
    return text.replace(/\[((?:[^\[\]`]|`[^`]*`)*)\]\([^)]*\)|(?<!`)`([^`\n]+)`(?!`)/g, cite);
  };
  const body = blocks(page.slice(head.length)).map((b) => (b.code ? b.text : b.text.split("\n").map(line).join("\n")));
  return head + body.join("\n");
}

/** A repository path as a URL path: each segment percent-encoded, so `#` or a space stays in the path. */
export const urlPath = (path) => path.split("/").map(encodeURIComponent).join("/");

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

/** YAML front matter from an ordered object; strings are JSON-quoted (YAML reads them as-is), dates stay bare. */
export function frontmatter(fields) {
  const lines = ["---"];
  for (const [key, value] of Object.entries(fields)) {
    if (value === undefined) continue;
    if (value && typeof value === "object") {
      lines.push(`${key}:`);
      for (const [k, v] of Object.entries(value)) lines.push(`  ${k}: ${JSON.stringify(v)}`);
    } else lines.push(`${key}: ${typeof value === "string" && !ISO_DATE.test(value) ? JSON.stringify(value) : value}`);
  }
  return `${lines.join("\n")}\n---\n`;
}

/** The dates of a page from its source's git history: first commit, last commit. */
function dates({ published, updated }) {
  return { published, lastUpdated: updated ?? published };
}

/** A component page from its README: the README's body under a title and description of its own. */
export function readmePage({ name, kind, readme, dir, history, pages }) {
  const { preamble, sections } = splitSections(parseFrontmatter(readme).body);
  const intro = preamble.replace(/^\s*# .*$/m, "").trim();
  const description = describe(firstParagraph(intro || sections[0]?.text || ""));
  if (!description) throw new Error(`${dir}/README.md: no paragraph of at least ${DESCRIPTION_MIN} characters to describe the page`);
  const body = [intro, ...sections.map((s) => s.text)].filter(Boolean).join("\n\n");
  return (
    frontmatter({
      ...componentTitle(name, kind),
      description,
      sidebar: { label: name },
      editUrl: `${REPO_URL}/edit/main/${urlPath(dir)}/README.md`,
      ...dates(history),
    }) + `\n${absoluteLinks(body, dir, undefined, pages)}\n`
  );
}

/** A component page from its front matter only, for a skill or agent with no README and no written page. */
export function stubPage({ name, kind, plugin = MAIN_PLUGIN, description, source, history }) {
  const summary = plain(description ?? "");
  if (!summary) throw new Error(`${source}: no description in its front matter`);
  const pageDescription =
    describe(`The ${name} ${kind} of ${plugin}. ${summary}`) ||
    `The ${name} ${kind} of ${plugin}, a Claude Code plugin: what it is for, and where its instructions are.`;
  const body = [
    `The \`${name}\` ${kind} has no page of its own yet. This is how it describes itself, and when Claude Code uses it:`,
    `> ${summary}`,
    `Its full instructions are in [\`${source}\`](${REPO_URL}/blob/main/${urlPath(source)}).`,
  ].join("\n\n");
  return (
    frontmatter({
      ...componentTitle(name, kind),
      description: pageDescription,
      sidebar: { label: name },
      editUrl: `${REPO_URL}/edit/main/${urlPath(source)}`,
      ...dates(history),
    }) + `\n${body}\n`
  );
}

/** A plugin's page: its README, without the sections for whoever works on the repository. */
export function pluginPage({ plugin, readme, history, pages, dir = `plugins/${plugin}` }) {
  const url = `${REPO_URL}/blob/main/${urlPath(dir)}/README.md`;
  const { preamble, sections } = splitSections(parseFrontmatter(readme).body);
  const picked = sections.filter((s) => s.heading && !REPOSITORY_HEADING.test(s.heading));
  if (!picked.some((s) => INSTALL_HEADING.test(s.heading))) throw new Error(`${dir}/README.md: no Installation section for the plugin's page`);
  const intro = preamble.replace(/^\s*# .*$/m, "").trim();
  const description = describe(firstParagraph(intro)) || `The ${plugin} plugin for Claude Code: what it is for, how it works, how to install it and how to configure it.`;
  const body = [intro, ...picked.map((s) => s.text)].filter(Boolean).join("\n\n");
  const anchors = new Set(headings(body).map((h) => githubSlug(h.text)));
  return (
    frontmatter({
      title: `${plugin}: what it does and how to install it`,
      description,
      editUrl: `${REPO_URL}/edit/main/${urlPath(dir)}/README.md`,
      ...dates(history),
    }) + `\n${absoluteLinks(body, dir, anchors, pages)}\n\nThe plugin follows [the method the four plugins share](${siteUrl("method")}); [one API, start to finish](${siteUrl("story")}) shows it at work. This page comes from the plugin's [README](${url}).\n`
  );
}

/** The page of the principles every plugin carries a copy of. */
export function principlesPage({ text, source, history }) {
  const body = normalize(text).replace(/^<!--.*-->\n/, "").replace(/^Principles version:.*\n/m, "").replace(/^\s*# .*$/m, "").trim();
  return (
    frontmatter({
      title: "The principles the plugins share",
      description: "The principles every plugin of the collection carries: the person decides, reviews are independent, and a check that did not run never counts as passed.",
      editUrl: `${REPO_URL}/edit/main/${urlPath(source)}`,
      ...dates(history),
    }) + `\n${body}\n\nEvery plugin carries [the same text](${REPO_URL}/blob/main/${urlPath(source)}).\n`
  );
}

/** The `## ` to `###### ` headings of some Markdown, outside code fences, in order: { level, text }. */
export function headings(markdown) {
  return blocks(markdown)
    .filter((b) => !b.code)
    .flatMap((b) => b.text.split("\n"))
    .map((line) => /^ {0,3}(#{2,6}) +(.+?)(?: +#+)? *$/.exec(line))
    .filter(Boolean)
    .map((m) => ({ level: m[1].length, text: m[2] }));
}

/** A hand-written page from `site/pages/`, given the edit link and dates it cannot get from its copy. */
export function writtenPage(text, { source, history }) {
  const { raw, body } = parseFrontmatter(text);
  if (!raw) throw new Error(`${source}: no front matter`);
  const kept = raw.split("\n").filter((l) => !/^["']?(editUrl|published|lastUpdated)["']?\s*:/.test(l));
  const extra = frontmatter({ editUrl: `${REPO_URL}/edit/main/${urlPath(source)}`, ...dates(history) }).split("\n").slice(1, -2);
  return `---\n${[...kept, ...extra].join("\n")}\n---\n${body}`;
}
