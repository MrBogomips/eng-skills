// Unit tests of the translations of generated pages: the pure functions of i18n.mjs, and prepare() on a small
// repository with a fresh, a stale and a missing translation.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { englishText, localizeBody, sourceHash, stamp, translate, translationProblems } from "./i18n.mjs";
import { prepare } from "./prepare.mjs";

const HISTORY = { published: "2026-11-20", updated: "2026-11-28" };
const ENGLISH = `---
title: "demo skill"
description: "x"
sidebar:
  label: "demo"
editUrl: "https://github.com/MrBogomips/eng-skills/edit/main/skills/demo/README.md"
---

The demo skill.

## Usage

See [Configuration](#project-configuration) and [the setup](/eng-skills/setup/).

\`\`\`text
## not a heading /eng-skills/setup/
\`\`\`

## Project configuration

Keys.
`;

const translation = (fields, body) =>
  `---\n${Object.entries(fields).map(([k, v]) => `${k}: ${JSON.stringify(v)}`).join("\n")}\n---\n\n${body}`;
const FIELDS = {
  title: "Skill demo per Claude Code",
  description: "La skill demo trasforma le dimostrazioni in report che anche i lettori esterni al team seguono.",
  source: "skills/demo/README.md",
};
const BODY = "La skill demo.\n\n## Uso\n\nVedi [Configurazione](#project-configuration) e [la configurazione](/eng-skills/setup/).\n\n```text\n## not a heading /eng-skills/setup/\n```\n\n## Configurazione del progetto\n\nChiavi.\n";

test("the hash covers the English text only, not its front matter or line ends", () => {
  const text = englishText(ENGLISH);
  assert.doesNotMatch(text, /^---/);
  assert.equal(sourceHash(text), sourceHash(text.replace(/\n/g, "\r\n")));
  assert.equal(sourceHash(englishText(ENGLISH.replace('title: "demo skill"', 'title: "other"'))), sourceHash(text));
  assert.notEqual(sourceHash(`${text} More.`), sourceHash(text));
});

test("a fresh translation becomes the Italian page, with the English anchors, Italian links and an English edit link", () => {
  const t = translation({ ...FIELDS, sourceHash: sourceHash(englishText(ENGLISH)) }, BODY);
  const result = translate({ english: ENGLISH, translation: t, lang: "it", file: "site/i18n/it/skills/demo.md", history: HISTORY });
  assert.equal(result.state, "fresh");
  assert.match(result.page, /^---\ntitle: "Skill demo per Claude Code"\n/);
  assert.match(result.page, /sidebar:\n {2}label: "demo"\n/);
  assert.match(result.page, /editUrl: "https:\/\/github\.com\/MrBogomips\/eng-skills\/edit\/main\/skills\/demo\/README\.md"/);
  assert.match(result.page, /published: 2026-11-20\nlastUpdated: 2026-11-28\n/);
  assert.doesNotMatch(result.page, /sourceHash|source:/);
  assert.match(result.page, /## <a id="usage" \/>Uso/);
  assert.match(result.page, /## <a id="project-configuration" \/>Configurazione del progetto/);
  assert.match(result.page, /\[la configurazione\]\(\/eng-skills\/it\/setup\/\)/);
  assert.match(result.page, /```text\n## not a heading \/eng-skills\/setup\/\n```/, "code blocks stay as written");
});

test("a translation of an older English text is stale, and none is missing", () => {
  const t = translation({ ...FIELDS, sourceHash: sourceHash("older text") }, BODY);
  assert.deepEqual(translate({ english: ENGLISH, translation: t, lang: "it", file: "f", history: HISTORY }), {
    state: "stale",
    reason: "skills/demo/README.md changed since it was translated",
  });
  assert.deepEqual(translate({ english: ENGLISH, translation: undefined, lang: "it", file: "f", history: HISTORY }), { state: "missing" });
  assert.equal(translate({ english: ENGLISH, translation: translation(FIELDS, BODY), lang: "it", file: "f", history: HISTORY }).state, "stale", "not stamped yet");
});

test("a translation with headings unlike the English page, or front matter out of range, is refused", () => {
  const hash = sourceHash(englishText(ENGLISH));
  const fewer = translation({ ...FIELDS, sourceHash: hash }, "Testo.\n\n## Uso\n\nAltro.\n");
  assert.throws(() => translate({ english: ENGLISH, translation: fewer, lang: "it", file: "f.md", history: HISTORY }), /f\.md: its headings \(1\) do not match the English page's \(2\)/);
  assert.deepEqual(translationProblems({ title: "Corto", description: "Breve.", source: "README.md" }), [
    "no sourceHash",
    'title is 18 characters with " · eng-skills", not 30 to 60',
    "description is 6 characters, not 70 to 160",
  ]);
});

test("localizeBody keeps an anchor the translation already gives", () => {
  assert.equal(localizeBody("## <a id=\"x\" />Uso\n", "## Usage\n", "it"), "## <a id=\"x\" />Uso\n");
});

test("stamp records the English source and hash and keeps the rest", () => {
  const stamped = stamp(translation({ ...FIELDS, sourceHash: "sha256:old" }, BODY), ENGLISH, "skills/demo/README.md");
  const hash = sourceHash(englishText(ENGLISH));
  assert.match(stamped, new RegExp(`title: "Skill demo per Claude Code"[\\s\\S]*source: "skills/demo/README\\.md"\\nsourceHash: "${hash}"\\n---\\n\\nLa skill demo\\.`));
  assert.equal((stamped.match(/sourceHash/g) ?? []).length, 1);
});

const README = "# demo\n\nA plugin.\n\n## Installation\n\n```text\n/plugin install demo@market\n```\n\n## Configuration\n\nKeys.\n";
const SKILL = (name) => `---\nname: ${name}\ndescription: Use when a demo needs doing - it does the demo and reports what it did, every time, for every project.\n---\n`;

function repo(files) {
  const root = mkdtempSync(join(tmpdir(), "eng-skills-i18n-"));
  for (const [path, text] of Object.entries(files)) {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  }
  return root;
}

test("prepare writes fresh translations, falls back on stale and missing ones, and reports each", () => {
  const root = repo({ "plugins/eng-skills/.claude-plugin/plugin.json": "{}", "plugins/eng-skills/README.md": README, "plugins/eng-skills/skills/fresh/SKILL.md": SKILL("fresh"), "plugins/eng-skills/skills/stale/SKILL.md": SKILL("stale"), "plugins/eng-skills/skills/missing/SKILL.md": SKILL("missing") });
  const site = join(root, "site");
  const docs = join(site, "src/content/docs");
  try {
    prepare(site);
    const english = (id) => readFileSync(join(docs, `${id}.md`), "utf8");
    const write = (id, fields, body) => {
      mkdirSync(dirname(join(site, "i18n/it", `${id}.md`)), { recursive: true });
      writeFileSync(join(site, "i18n/it", `${id}.md`), translation(fields, body));
    };
    const stub = (name) => ({
      title: `Skill ${name} per Claude Code`,
      description: `La skill ${name} di eng-skills: a che cosa serve e dove si trovano le sue istruzioni complete.`,
      source: `skills/${name}/SKILL.md`,
    });
    write("setup", { title: "Installa e configura eng-skills", description: "Come installare il plugin eng-skills e configurarlo per un progetto, dal README del repository.", source: "README.md", sourceHash: sourceHash(englishText(english("setup"))) },
      "## Installazione\n\n```text\n/plugin install demo@market\n```\n\n## Configurazione\n\nChiavi.\n\nQuesta pagina mostra le sezioni del README.\n");
    write("skills/fresh", { ...stub("fresh"), sourceHash: sourceHash(englishText(english("skills/fresh"))) }, "La skill `fresh` non ha ancora una pagina.\n");
    write("skills/stale", { ...stub("stale"), sourceHash: sourceHash("an older description") }, "La skill `stale` non ha ancora una pagina.\n");

    const { translations } = prepare(site);
    assert.deepEqual(translations.map((t) => `${t.id}:${t.state}`), ["setup:fresh", "skills/fresh:fresh", "skills/missing:missing", "skills/stale:stale"]);
    assert.match(readFileSync(join(docs, "it/setup.md"), "utf8"), /title: "Installa e configura eng-skills"[\s\S]*## <a id="installation" \/>Installazione/);
    assert.match(readFileSync(join(docs, "it/skills/fresh.md"), "utf8"), /sidebar:\n {2}label: "fresh"/);
    assert.ok(!existsSync(join(docs, "it/skills/stale.md")), "a stale translation leaves the English fallback");
    assert.ok(!existsSync(join(docs, "it/skills/missing.md")));

    writeFileSync(join(root, "plugins/eng-skills/README.md"), README.replace("Keys.", "Keys and values."));
    const again = prepare(site);
    assert.equal(again.translations.find((t) => t.id === "setup").state, "stale");
    assert.ok(!existsSync(join(docs, "it/setup.md")), "a README change removes the Italian setup page instead of failing");
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
});

test("only link targets on the English site move to the Italian one: GitHub URLs, code and prose stay", () => {
  const body = [
    "## Uso",
    "",
    "[pagina](/eng-skills/skills/demo/#limits), [già italiana](/eng-skills/it/setup/), [altro](/eng-skills/italia/)",
    "[sorgente](https://github.com/MrBogomips/eng-skills/blob/main/skills/a/README.md) e `/eng-skills/setup/`, anche /eng-skills/setup/ nel testo.",
    "",
  ].join("\n");
  assert.equal(
    localizeBody(body, "## Usage\n", "it"),
    [
      '## <a id="usage" />Uso',
      "",
      "[pagina](/eng-skills/it/skills/demo/#limits), [già italiana](/eng-skills/it/setup/), [altro](/eng-skills/it/italia/)",
      "[sorgente](https://github.com/MrBogomips/eng-skills/blob/main/skills/a/README.md) e `/eng-skills/setup/`, anche /eng-skills/setup/ nel testo.",
      "",
    ].join("\n"),
  );
});

test("a sidebar label with a quote in it is kept", () => {
  const english = ENGLISH.replace('label: "demo"', 'label: "de\\"mo"');
  const t = translation({ ...FIELDS, sourceHash: sourceHash(englishText(english)) }, BODY);
  const { page } = translate({ english, translation: t, lang: "it", file: "f", history: HISTORY });
  assert.match(page, /sidebar:\n {2}label: "de\\"mo"\n/);
});
