// Unit tests of relations.json: its comparison with the plugins' own files, and the page written from it.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { components } from "./prepare.mjs";
import { checkRelations, relationsPage } from "./relations.mjs";

const ENTRY = { reads: [], creates: [], updates: [], readsAlso: [], writesAlso: [], worksWith: [] };
const TOOLS = {
  one: { ...ENTRY, reads: ["AGENTS.md"], creates: [".p/one.md"], readsAlso: ["code"], worksWith: ["reader"] },
  reader: { ...ENTRY, reads: [".p/one.md"], worksWith: ["one"] },
};

function repository(t, tools) {
  const root = mkdtempSync(join(tmpdir(), "relations-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const write = (path, text) => {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  };
  write("plugins/p/.claude-plugin/plugin.json", "{}");
  write("plugins/p/skills/one/SKILL.md", "Reads AGENTS.md, writes .p/one.md, asks reader.");
  write("plugins/p/skills/one/README.md", "Names README-ONLY.md.");
  write("plugins/p/agents/reader.md", "Reads .p/one.md.");
  write("site/relations.json", JSON.stringify({ tools }));
  return root;
}

const problems = (t, tools) => {
  const root = repository(t, tools);
  return checkRelations(join(root, "site"), root, components(root));
};

test("entries that say what the product says have no problem", (t) => {
  assert.deepEqual(problems(t, TOOLS), []);
});

test("reports what is missing, unknown, or said by the README alone", (t) => {
  assert.deepEqual(problems(t, { one: { ...TOOLS.one, reads: ["README-ONLY.md"], readsAlso: ["clouds"], updates: undefined }, gone: ENTRY }), [
    "relations.json: reader is in the repository and has no entry",
    'relations.json: one: no list "updates"',
    "relations.json: one: its files never name README-ONLY.md",
    'relations.json: one: "clouds" is not among the words of scripts/relations.mjs',
    "relations.json: one: works with reader, which has no entry",
    "relations.json: gone has an entry and is not in the repository",
  ]);
});

test("a relation is said by both sides", (t) => {
  assert.deepEqual(problems(t, { ...TOOLS, reader: { ...TOOLS.reader, worksWith: [] } }), ["relations.json: one: works with reader, whose entry does not say so"]);
});

test("the page has a row for each tool, with names that lead to their pages in the page's language", (t) => {
  const root = repository(t, TOOLS);
  const page = relationsPage({ tools: TOOLS, components: components(root), plugins: ["p"], lang: "it", history: { published: "2026-12-30" } });
  assert.match(page, /\| <a id="one"><\/a>\[`one`\]\(\/eng-skills\/it\/p\/skills\/one\/\) \| \*\*Legge\*\*: `AGENTS\.md`, codice<br \/>\*\*Crea\*\*: `\.p\/one\.md` \| \[`reader`\]\(\/eng-skills\/it\/p\/agents\/reader\/\) \|/);
});

test("the page opens with the question each skill answers, when there are questions", (t) => {
  const root = repository(t, TOOLS);
  const made = (questions) => relationsPage({ tools: TOOLS, components: components(root), plugins: ["p"], questions, lang: "en", history: { published: "2026-12-30" } });
  assert.match(made({ one: "Who reads it?" }), /\| Who reads it\? \| \[`one`\]\(\/eng-skills\/p\/skills\/one\/\) \| `p` \|/);
  assert.doesNotMatch(made({}), /id="which"/);
});
