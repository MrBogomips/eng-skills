// Unit tests of the pages written before the build: the pure functions of pages.mjs, and prepare() on small
// repositories written to a temporary folder (one per source: README, hand-written page, front matter).
import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { absoluteLinks, componentTitle, describe, githubSlug, parseFrontmatter, readmeInstall, linkNames, pluginPage, principlesPage, siteUrl, splitSections, stubPage, writtenPage } from "./pages.mjs";
import { components, plugins, prepare } from "./prepare.mjs";

const HISTORY = { published: "2026-11-18", updated: "2026-11-24" };

const README = `# demo

A plugin.

## Contents

Things.

## Installation

\`\`\`text
/plugin install demo@market
\`\`\`

To try it from a checkout, see [Development](#development); options are under [Configuration](#configuration).

## Configuration

Projects describe themselves in a section of their instructions:

\`\`\`markdown
## Documentation
- Reference ID patterns: \`FR-\\d+\`
\`\`\`

## Development

Run the tests.
`;

test("splitSections ignores headings inside code fences", () => {
  const { preamble, sections } = splitSections(README);
  assert.match(preamble, /^# demo/);
  assert.deepEqual(sections.map((s) => s.heading), ["Contents", "Installation", "Configuration", "Development"]);
  assert.match(sections[2].text, /## Documentation/);
});

test("a fence closes only on a bare fence, and a top-level heading ends the section before it", () => {
  const md = "## Usage\n\n````markdown\n```text\n## Not a heading\n```\n````\n\n## Configuration\n\nKeys.\n\n# Maintainers\n\nPeople.\n";
  const { sections } = splitSections(md);
  assert.deepEqual(sections.map((s) => s.heading), ["Usage", "Configuration", null]);
  assert.doesNotMatch(sections[1].text, /Maintainers/);
  assert.doesNotMatch(pluginPage({ plugin: "x", readme: md.replace("Usage", "Installation"), history: HISTORY }), /Maintainers|People/);
});

test("the README's install commands: the first code block of its Installation section", () => {
  assert.deepEqual(readmeInstall("\uFEFF## Install\r\n\r\n```text\r\n/plugin install a@b\r\n````\r\n"), { lang: "text", code: "/plugin install a@b" });
  assert.equal(readmeInstall("## Usage\n\n```sh\nx\n```\n"), undefined);
});

test("front matter: BOM, folded block scalars and YAML escapes JSON cannot read", () => {
  assert.equal(parseFrontmatter("\uFEFF---\nname: a\n---\nBody").data.name, "a");
  const folded = parseFrontmatter("---\ndescription: >-\n  Use when a demo\n  needs doing.\ntools: Read\n---\n").data;
  assert.deepEqual(folded, { description: "Use when a demo needs doing.", tools: "Read" });
  assert.equal(parseFrontmatter('---\ndescription: "A \\x41"\n---\n').data.description, "A \\x41");
});

test("a stub page keeps a description in range even when the skill's own is short", () => {
  const { data } = parseFrontmatter(stubPage({ name: "demo", kind: "skill", description: "Use for demos.", source: "skills/demo/SKILL.md", history: HISTORY }));
  assert.ok(data.description.length >= 70 && data.description.length <= 160, data.description);
});

test("a plugin's page is its README without the sections for the repository, whose anchors point to GitHub", () => {
  const page = pluginPage({ plugin: "eng-skills", readme: `---\nsummary: Not for the page.\n---\n\n${README}`, history: HISTORY });
  assert.match(page, /^---\ntitle: "eng-skills: what it does and how to install it"\n/);
  assert.doesNotMatch(page, /Not for the page/);
  assert.match(page, /published: 2026-11-18\nlastUpdated: 2026-11-24\n---/);
  assert.match(page, /A plugin\.[\s\S]*## Contents[\s\S]*## Installation[\s\S]*## Configuration/);
  assert.doesNotMatch(page, /## Development/);
  assert.match(page, /\[Development\]\(https:\/\/github\.com\/MrBogomips\/eng-skills\/blob\/main\/plugins\/eng-skills\/README\.md#development\)/);
  assert.match(page, /\[Configuration\]\(#configuration\)/);
  const { data } = parseFrontmatter(page);
  assert.ok(data.description.length >= 70 && data.description.length <= 160, data.description);
});

test("a plugin's page refuses a README with no installation section", () => {
  assert.throws(() => pluginPage({ plugin: "x", readme: "# x\n\n## Contents\n\nThings.\n", history: HISTORY }), /plugins\/x\/README\.md: no Installation section/);
});

test("the page of the principles drops the comment, the version line and the title", () => {
  const page = principlesPage({ text: "<!-- Generated. -->\nPrinciples version: 0.5\n\n# Plugin principles\n\nText.\n\n## Quality\n\n1. One.\n", source: "plugins/a/PRINCIPLES.md", history: HISTORY });
  assert.match(page, /editUrl: false\n/);
  assert.match(page, /---\n\nText\.\n\n## Quality/);
  assert.doesNotMatch(page, /Generated|version: 0\.5|# Plugin principles/);
});

test("a relative link to a file with a page of its own leads to that page", () => {
  const pages = new Map([["plugins/a/skills/x/README.md", "a/skills/x"], ["plugins/b/README.md", "b/index"]]);
  const md = "[x](../x/README.md#limits) [b](../../../b/README.md) [y](../y/README.md)";
  assert.equal(
    absoluteLinks(md, "plugins/a/skills/z", undefined, pages),
    "[x](/eng-skills/a/skills/x/#limits) [b](/eng-skills/b/) [y](https://github.com/MrBogomips/eng-skills/blob/main/plugins/a/skills/y/README.md)",
  );
  assert.equal(siteUrl("index", "it"), "/eng-skills/it/");
});

test("the first citation of a name in each section is linked, and only that one", () => {
  const names = new Map([["one", "skills/one"], ["two", "b/skills/two"], ["me", "skills/me"]]);
  const page = [
    "---\ntitle: \"`one`\"\n---", "", "`one` then `one`, `me` and `other`.", "", "## About `two`", "", "[`two`](/x/) then `two` and `one`.",
    "", "```sh", "`one`", "```", "", "### Deeper", "", "- `two`: text ``one``", "",
  ].join("\n");
  assert.equal(linkNames(page, names, { self: "skills/me", lang: "it" }), [
    "---\ntitle: \"`one`\"\n---", "", "[`one`](/eng-skills/it/skills/one/) then `one`, `me` and `other`.", "", "## About `two`", "", "[`two`](/x/) then `two` and [`one`](/eng-skills/it/skills/one/).",
    "", "```sh", "`one`", "```", "", "### Deeper", "", "- [`two`](/eng-skills/it/b/skills/two/): text ``one``", "",
  ].join("\n"));
});

test("descriptions are 70 to 160 characters, whole sentences when they fit", () => {
  assert.equal(describe("Short."), "");
  const two = "The first sentence is about forty characters. The second one brings it past seventy characters.";
  assert.equal(describe(two), two);
  const long = `${"word ".repeat(60)}end.`;
  const cut = describe(long);
  assert.ok(cut.length <= 160 && cut.endsWith("…"), cut);
  assert.equal(describe("The skills read an optional `## Documentation` section in the project's CLAUDE.md or AGENTS.md:"),
    "The skills read an optional Documentation section in the project's CLAUDE.md or AGENTS.md.");
});

test("titles fit 30 to 60 characters once the site name is added", () => {
  assert.deepEqual(componentTitle("docs-impact", "skill"), { title: "docs-impact skill" });
  assert.deepEqual(componentTitle("erd", "skill"), { title: "erd skill for Claude Code" });
  assert.deepEqual(componentTitle("a-very-long-skill-name-that-goes-on-and-on", "skill"), { title: "a-very-long-skill-name-that-goes-on-and-on" });
  assert.throws(() => componentTitle("x".repeat(60), "skill"), /no page title/);
});

test("relative links become GitHub links, images raw ones, and code blocks stay as written", () => {
  const md = "[ref](references/a.md) ![shot](img/s.png#top) [web](https://x.org/) [top](#usage)\n\n```md\n[ref](references/a.md)\n```";
  assert.equal(
    absoluteLinks(md, "skills/demo #1"),
    "[ref](https://github.com/MrBogomips/eng-skills/blob/main/skills/demo%20%231/references/a.md) " +
      "![shot](https://github.com/MrBogomips/eng-skills/blob/main/skills/demo%20%231/img/s.png?raw=true#top) [web](https://x.org/) [top](#usage)" +
      "\n\n```md\n[ref](references/a.md)\n```",
  );
  assert.equal(githubSlug("Project configuration"), "project-configuration");
});

test("a hand-written page gets its edit link and dates, replacing any it had", () => {
  const page = writtenPage('---\ntitle: "demo skill"\npublished: 2020-01-01\n---\n\nBody.\n', { source: "site/pages/skills/demo.mdx", history: HISTORY });
  assert.equal(
    page,
    '---\ntitle: "demo skill"\neditUrl: "https://github.com/MrBogomips/eng-skills/edit/main/site/pages/skills/demo.mdx"\npublished: 2026-11-18\nlastUpdated: 2026-11-24\n---\n\nBody.\n',
  );
});

function repo(files) {
  const root = mkdtempSync(join(tmpdir(), "eng-skills-site-"));
  for (const [path, text] of Object.entries({ "plugins/eng-skills/README.md": README, "plugins/eng-skills/.claude-plugin/plugin.json": "{}", ...files })) {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  }
  return root;
}

const SKILL = (name) => `---\nname: ${name}\ndescription: Use when a demo needs doing - it does the demo and reports what it did, every time, for every project.\n---\n\n# ${name}\n`;
const WRITTEN = '---\ntitle: "written skill"\ndescription: "x"\n---\n\nWritten.\n';
const SKILL_README = "# with-readme\n\nThe with-readme skill turns demos into reports that readers outside the team can follow.\n\n## Usage\n\nSee [the reference](references/r.md).\n";

test("prepare prefers a skill's README, then a hand-written page, then the front matter", () => {
  const root = repo({
    "plugins/eng-skills/skills/with-readme/SKILL.md": SKILL("with-readme"),
    "plugins/eng-skills/skills/with-readme/README.md": SKILL_README,
    "site/pages/skills/with-readme.mdx": WRITTEN,
    "plugins/eng-skills/skills/written/SKILL.md": SKILL("written"),
    "site/pages/skills/written.mdx": WRITTEN,
    "site/pages/it/skills/written.mdx": WRITTEN,
    "plugins/eng-skills/skills/bare/SKILL.md": SKILL("bare"),
    "plugins/eng-skills/agents/helper.md": "---\nname: helper\ndescription: Use to help with demos that need a second pair of hands and a context of their own.\ntools: Read\n---\n\nYou help.\n",
    "site/src/content/docs/skills/removed.md": "stale",
  });
  try {
    const { made } = prepare(join(root, "site"));
    assert.deepEqual(made, [
      "agent helper: front matter",
      "skill bare: front matter",
      "skill with-readme: README (no longer used, can be deleted: site/pages/skills/with-readme.mdx)",
      "skill written: written page",
    ]);
    const docs = join(root, "site/src/content/docs");
    const fromReadme = readFileSync(join(docs, "skills/with-readme.md"), "utf8");
    assert.match(fromReadme, /editUrl: "https:\/\/github\.com\/MrBogomips\/eng-skills\/edit\/main\/plugins\/eng-skills\/skills\/with-readme\/README\.md"/);
    assert.match(fromReadme, /blob\/main\/plugins\/eng-skills\/skills\/with-readme\/references\/r\.md/);
    assert.doesNotMatch(fromReadme, /^# with-readme/m);
    assert.ok(!existsSync(join(docs, "skills/with-readme.mdx")));
    assert.ok(existsSync(join(docs, "skills/written.mdx")) && existsSync(join(docs, "it/skills/written.mdx")));
    assert.match(readFileSync(join(docs, "skills/bare.md"), "utf8"), /has no page of its own yet[\s\S]*blob\/main\/plugins\/eng-skills\/skills\/bare\/SKILL\.md/);
    assert.match(readFileSync(join(docs, "agents/helper.md"), "utf8"), /title: "helper agent for Claude Code"/);
    assert.ok(!existsSync(join(docs, "skills/removed.md")), "a page of a removed skill is deleted");
    assert.ok(existsSync(join(docs, "setup.md")));

    writeFileSync(join(root, "plugins/eng-skills/README.md"), "# demo\n\nNo sections.\n");
    assert.throws(() => prepare(join(root, "site")), /no Installation section/);
    assert.ok(existsSync(join(docs, "skills/bare.md")), "a failed run leaves the last pages in place");
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("components lists skills with a SKILL.md and agents, skills' folders without one are skipped", () => {
  const root = repo({ "plugins/eng-skills/skills/a/SKILL.md": SKILL("a"), "plugins/eng-skills/skills/notes/x.md": "x", "plugins/eng-skills/agents/b.md": "---\nname: b\n---\n" });
  try {
    assert.deepEqual(components(root).map((c) => `${c.kind}:${c.name}`), ["agent:b", "skill:a"]);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("the other plugins get pages of their own, under the plugin's name", () => {
  const root = repo({
    "plugins/eng-skills/skills/a/SKILL.md": SKILL("a"),
    "plugins/ops-skills/.claude-plugin/plugin.json": "{}",
    "plugins/ops-skills/README.md": README,
    "plugins/ops-skills/skills/b/SKILL.md": SKILL("b"),
    "plugins/ops-skills/agents/c.md": "---\nname: c\ndescription: Use to review.\n---\n",
    "plugins/notes/skills/x/SKILL.md": SKILL("x"),
    "site/src/content/docs/ops-skills/skills/removed.md": "stale",
  });
  try {
    assert.deepEqual(plugins(root), ["eng-skills", "ops-skills"], "a folder with no manifest is not a plugin");
    assert.deepEqual(components(root).map((c) => c.page), ["skills/a", "ops-skills/agents/c", "ops-skills/skills/b"]);
    const { made } = prepare(join(root, "site"));
    assert.deepEqual(made, ["skill a: front matter", "ops-skills agent c: front matter", "ops-skills skill b: front matter"]);
    const docs = join(root, "site/src/content/docs");
    assert.match(readFileSync(join(docs, "ops-skills/index.md"), "utf8"), /title: "ops-skills: what it does/);
    assert.match(readFileSync(join(docs, "ops-skills/skills/b.md"), "utf8"), /blob\/main\/plugins\/ops-skills\/skills\/b\/SKILL\.md/);
    assert.match(readFileSync(join(docs, "ops-skills/agents/c.md"), "utf8"), /The c agent of ops-skills/);
    assert.ok(!existsSync(join(docs, "ops-skills/skills/removed.md")), "a page of a removed skill is deleted");
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("a component of an imported plugin keeps the dates it had in its own repository", () => {
  const root = mkdtempSync(join(tmpdir(), "eng-skills-site-"));
  const git = (date, ...args) =>
    execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@example.com", ...args], { cwd: root, env: { ...process.env, GIT_AUTHOR_DATE: `${date}T12:00:00Z`, GIT_COMMITTER_DATE: `${date}T12:00:00Z` }, stdio: "pipe" });
  const put = (path, text) => {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  };
  const page = () => readFileSync(join(root, "site/src/content/docs/ops-skills/skills/b.md"), "utf8");
  try {
    git("2026-01-10", "init", "-q", "-b", "ops");
    put(".claude-plugin/plugin.json", "{}");
    put("README.md", README);
    put("skills/b/SKILL.md", SKILL("b"));
    git("2026-01-10", "add", "-A");
    git("2026-01-10", "commit", "-qm", "ops");
    git("2026-02-10", "checkout", "-q", "--orphan", "main");
    git("2026-02-10", "rm", "-rqf", ".");
    put("plugins/eng-skills/README.md", README);
    put("plugins/eng-skills/.claude-plugin/plugin.json", "{}");
    git("2026-02-10", "add", "-A");
    git("2026-02-10", "commit", "-qm", "eng");
    git("2026-03-10", "merge", "-q", "-s", "ours", "--no-commit", "--allow-unrelated-histories", "ops");
    git("2026-03-10", "read-tree", "--prefix=plugins/ops-skills/", "-u", "ops");
    git("2026-03-10", "commit", "-qm", "import");
    prepare(join(root, "site"));
    assert.match(page(), /published: 2026-01-10\nlastUpdated: 2026-01-10\n/);
    put("plugins/ops-skills/skills/b/SKILL.md", `${SKILL("b")}More.\n`);
    git("2026-04-10", "commit", "-qam", "edit");
    prepare(join(root, "site"));
    assert.match(page(), /published: 2026-01-10\nlastUpdated: 2026-04-10\n/);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
