// Pure functions that turn the repository's files into site pages; scripts/prepare.mjs does the reading
// and writing. Every page gets a title that fits the harness's title rule (30 to 60 characters once the
// template adds " · eng-skills"), a description of 70 to 160 characters, a date (the pages are not
// committed, so Starlight cannot read one from git) and an edit link to the file it comes from.

export const SITE_NAME = "eng-skills";
export const REPO_URL = "https://github.com/MrBogomips/eng-skills";
/** The folder of the plugin the home and the setup page present, in a repository that hosts several. */
export const MAIN_PLUGIN = "eng-skills";
export const MAIN_PLUGIN_DIR = `plugins/${MAIN_PLUGIN}`;
const TITLE_SUFFIX = ` · ${SITE_NAME}`;
const TITLE_MIN = 30;
const TITLE_MAX = 60;
const DESCRIPTION_MIN = 70;
const DESCRIPTION_MAX = 160;

/** The README sections the setup page carries, matched on their `## ` heading. */
export const INSTALL_HEADING = /^install(ation)?\b/i;
export const SETUP_HEADING = /^(install|installation|usage|using|setup|getting started|quick ?start|requirements|(project )?configuration)\b/i;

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
  if (out.length >= DESCRIPTION_MIN) return out;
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
 * Relative links and images of a file at `dir` in the repository, made absolute on GitHub. When `anchors`
 * is given (the sections the page keeps), a link to any other anchor goes to the file on GitHub.
 */
export function absoluteLinks(markdown, dir, anchors) {
  const base = `${REPO_URL}/blob/main/${dir ? `${urlPath(dir)}/` : ""}`;
  const file = dir ? `${base}README.md` : REPO_URL;
  const rewrite = (text) =>
    text.replace(/(!?)\[([^\]]*)\]\((?!https?:|mailto:|\/)([^)\s]+)([^)]*)\)/g, (all, bang, label, target, rest) => {
      if (target.startsWith("#")) return anchors && !anchors.has(target.slice(1)) ? `[${label}](${file}${target}${rest})` : all;
      const url = new URL(target, base);
      if (bang) url.searchParams.set("raw", "true");
      return `${bang}[${label}](${url.href}${rest})`;
    });
  return blocks(markdown)
    .map((b) => (b.code ? b.text : rewrite(b.text)))
    .join("\n");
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
export function readmePage({ name, kind, readme, dir, history }) {
  const { preamble, sections } = splitSections(readme.replace(/^﻿/, ""));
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
    }) + `\n${absoluteLinks(body, dir)}\n`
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

/** The setup page: the install, usage and configuration sections of the README in `dir`, in README order. */
export function setupPage(readme, history, dir = MAIN_PLUGIN_DIR) {
  const url = `${REPO_URL}/blob/main/${urlPath(dir)}/README.md`;
  const { sections } = splitSections(readme);
  const picked = sections.filter((s) => s.heading && SETUP_HEADING.test(s.heading));
  if (!picked.length) throw new Error(`${dir}/README.md: no Installation, Usage or Configuration section for the setup page`);
  const installs = picked.some((s) => INSTALL_HEADING.test(s.heading));
  const description =
    describe(firstParagraph(picked[0].text.replace(/^## .*$/m, ""))) ||
    `How to ${installs ? "install the eng-skills plugin and configure it" : "configure the eng-skills plugin"} for a project, as its README describes it.`;
  const body = picked.map((s) => s.text).join("\n\n");
  return (
    frontmatter({
      title: installs ? "Install and configure eng-skills" : "Configure eng-skills",
      description,
      editUrl: `${REPO_URL}/edit/main/${urlPath(dir)}/README.md`,
      ...dates(history),
    }) +
    `\n${absoluteLinks(body, dir, new Set(picked.map((s) => githubSlug(s.heading))))}\n\nThis page shows the ${installs ? "installation and configuration sections" : "configuration section"} of the plugin's [README](${url}).\n`
  );
}

/** A hand-written page from `site/pages/`, given the edit link and dates it cannot get from its copy. */
export function writtenPage(text, { source, history }) {
  const { raw, body } = parseFrontmatter(text);
  if (!raw) throw new Error(`${source}: no front matter`);
  const kept = raw.split("\n").filter((l) => !/^["']?(editUrl|published|lastUpdated)["']?\s*:/.test(l));
  const extra = frontmatter({ editUrl: `${REPO_URL}/edit/main/${urlPath(source)}`, ...dates(history) }).split("\n").slice(1, -2);
  return `---\n${[...kept, ...extra].join("\n")}\n---\n${body}`;
}
