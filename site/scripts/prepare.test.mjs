// Unit tests of the pages written before the build: the pure functions of pages.mjs, and prepare() on small
// repositories written to a temporary folder (one per source: README, hand-written page, front matter).
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { absoluteLinks, componentTitle, describe, githubSlug, parseFrontmatter, readmeInstall, setupPage, splitSections, stubPage, writtenPage } from "./pages.mjs";
import { components, prepare } from "./prepare.mjs";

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
  assert.doesNotMatch(setupPage(md, HISTORY), /Maintainers|People/);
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

test("the setup page keeps the install and configuration sections and points other anchors to the README", () => {
  const page = setupPage(README, HISTORY);
  assert.match(page, /^---\ntitle: "Install and configure eng-skills"\n/);
  assert.match(page, /published: 2026-11-18\nlastUpdated: 2026-11-24\n---/);
  assert.match(page, /## Installation[\s\S]*## Configuration/);
  assert.doesNotMatch(page, /## Contents|## Development/);
  assert.match(page, /\[Development\]\(https:\/\/github\.com\/MrBogomips\/eng-skills#development\)/);
  assert.match(page, /\[Configuration\]\(#configuration\)/);
  const { data } = parseFrontmatter(page);
  assert.ok(data.description.length >= 70 && data.description.length <= 160, data.description);
});

test("the setup page refuses a README with no install, usage or configuration section", () => {
  assert.throws(() => setupPage("# x\n\n## Contents\n\nThings.\n", HISTORY), /no Installation, Usage or Configuration section/);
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
  for (const [path, text] of Object.entries({ "README.md": README, ...files })) {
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
    "skills/with-readme/SKILL.md": SKILL("with-readme"),
    "skills/with-readme/README.md": SKILL_README,
    "site/pages/skills/with-readme.mdx": WRITTEN,
    "skills/written/SKILL.md": SKILL("written"),
    "site/pages/skills/written.mdx": WRITTEN,
    "site/pages/it/skills/written.mdx": WRITTEN,
    "skills/bare/SKILL.md": SKILL("bare"),
    "agents/helper.md": "---\nname: helper\ndescription: Use to help with demos that need a second pair of hands and a context of their own.\ntools: Read\n---\n\nYou help.\n",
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
    assert.match(fromReadme, /editUrl: "https:\/\/github\.com\/MrBogomips\/eng-skills\/edit\/main\/skills\/with-readme\/README\.md"/);
    assert.match(fromReadme, /blob\/main\/skills\/with-readme\/references\/r\.md/);
    assert.doesNotMatch(fromReadme, /^# with-readme/m);
    assert.ok(!existsSync(join(docs, "skills/with-readme.mdx")));
    assert.ok(existsSync(join(docs, "skills/written.mdx")) && existsSync(join(docs, "it/skills/written.mdx")));
    assert.match(readFileSync(join(docs, "skills/bare.md"), "utf8"), /has no page of its own yet[\s\S]*blob\/main\/skills\/bare\/SKILL\.md/);
    assert.match(readFileSync(join(docs, "agents/helper.md"), "utf8"), /title: "helper agent for Claude Code"/);
    assert.ok(!existsSync(join(docs, "skills/removed.md")), "a page of a removed skill is deleted");
    assert.ok(existsSync(join(docs, "setup.md")));

    writeFileSync(join(root, "README.md"), "# demo\n\nNo sections.\n");
    assert.throws(() => prepare(join(root, "site")), /no Installation, Usage or Configuration section/);
    assert.ok(existsSync(join(docs, "skills/bare.md")), "a failed run leaves the last pages in place");
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("components lists skills with a SKILL.md and agents, skills' folders without one are skipped", () => {
  const root = repo({ "skills/a/SKILL.md": SKILL("a"), "skills/notes/x.md": "x", "agents/b.md": "---\nname: b\n---\n" });
  try {
    assert.deepEqual(components(root).map((c) => `${c.kind}:${c.name}`), ["agent:b", "skill:a"]);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});
