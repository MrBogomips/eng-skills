// Unit tests of the site's source check (check.mjs) on small repositories written to a temporary folder.
import { test } from "node:test";
import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { checkSources, siteLinks } from "./check.mjs";

const SKILL = "---\nname: demo\ndescription: Use for demos.\n---\n";

function problemsOf(files) {
  const root = mkdtempSync(join(tmpdir(), "site-check-"));
  const all = {
    "plugins/eng-skills/.claude-plugin/plugin.json": "{}",
    "plugins/eng-skills/README.md": "# demo\n\n## Installation\n\n```text\n/plugin install demo@market\n```\n",
    "plugins/eng-skills/skills/demo/SKILL.md": SKILL,
    "plugins/eng-skills/skills/other/SKILL.md": SKILL,
    "site/src/content/docs/index.mdx": "See [demo](/eng-skills/skills/demo/#limits) and [setup](/eng-skills/setup/).\n",
    "site/src/content/docs/it/index.mdx": "Vedi [demo](/eng-skills/it/skills/demo/#limits), [other](/eng-skills/it/skills/other/) e [setup](/eng-skills/it/setup/).\n",
    "site/src/content/docs/404.md": "Not found.\n",
    "site/pages/skills/demo.mdx": "## <a id=\"limits\" />Limits\n",
    "site/pages/it/skills/demo.mdx": "## <a id=\"limits\" />Limiti\n",
    ...files,
  };
  for (const [path, text] of Object.entries(all)) {
    if (text === null) continue;
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  }
  try {
    return checkSources(join(root, "site"), root);
  } finally {
    rmSync(root, { recursive: true, force: true });
  }
}

test("a site with twin pages, kept anchors and links to generated pages passes", () => {
  assert.deepEqual(problemsOf({}), []);
});

test("reads the language, page and anchor of the links to the site", () => {
  assert.deepEqual(siteLinks("[a](/eng-skills/it/skills/demo/#limits) [b](/eng-skills/) [c](/eng-skills/setup/)"), [
    { lang: "it", page: "skills/demo", anchor: "limits" },
    { lang: "en", page: "index", anchor: undefined },
    { lang: "en", page: "setup", anchor: undefined },
  ]);
});

test("reports a hand-written page with no Italian twin, and one for a skill the repository does not ship", () => {
  const problems = problemsOf({ "site/pages/it/skills/demo.mdx": null, "site/src/content/docs/it/index.mdx": "Ciao.\n", "site/pages/skills/gone.mdx": "x", "site/pages/it/skills/gone.mdx": "x" });
  assert.deepEqual(problems.sort(), [
    "pages/it/skills/gone.mdx: the repository ships no skill gone",
    "pages/skills/demo.mdx: no Italian page",
    "pages/skills/gone.mdx: the repository ships no skill gone",
  ]);
});

test("a hand-written page of another plugin is checked under the plugin's name", () => {
  const problems = problemsOf({ "plugins/ops-skills/.claude-plugin/plugin.json": "{}", "site/pages/ops-skills/skills/gone.mdx": "x", "site/pages/it/ops-skills/skills/gone.mdx": "x" });
  assert.deepEqual(problems.sort(), [
    "pages/it/ops-skills/skills/gone.mdx: the repository ships no ops-skills/skill gone",
    "pages/ops-skills/skills/gone.mdx: the repository ships no ops-skills/skill gone",
  ]);
});

test("reports a link that leaves the page's language, a missing page and a missing anchor", () => {
  const problems = problemsOf({ "site/src/content/docs/it/index.mdx": "[a](/eng-skills/skills/demo/#scope) [b](/eng-skills/it/nowhere/)\n" });
  assert.deepEqual(problems, [
    "src/content/docs/it/index.mdx: links to the en page skills/demo",
    "src/content/docs/it/index.mdx: links to #scope, which en/skills/demo does not declare",
    "src/content/docs/it/index.mdx: links to a missing page it/nowhere",
  ]);
});

test("reports a README without install commands, and hand-written pages a skill's README replaced", () => {
  const problems = problemsOf({ "plugins/eng-skills/README.md": "# demo\n\n## Installation\n\nAsk around.\n", "plugins/eng-skills/skills/demo/README.md": "# demo\n" });
  assert.deepEqual(problems, [
    "plugins/eng-skills/README.md: no code block in an Installation section, which the home page shows",
    "pages/skills/demo.mdx: the page now comes from the skill's README; delete this file",
    "pages/it/skills/demo.mdx: the page now comes from the skill's README; delete this file",
  ]);
});

test("reports AI attribution in a source", () => {
  const problems = problemsOf({ "site/pages/skills/demo.mdx": '## <a id="limits" />Limits\n\nCo-Authored-By: someone\n' });
  assert.ok(problems.some((p) => p.startsWith("pages/skills/demo.mdx: forbidden text")), problems.join("\n"));
});

test("reports a translation with unusable front matter, and one with no generated page to translate", () => {
  const good = '---\ntitle: "Installa e configura eng-skills"\ndescription: "Come installare il plugin eng-skills e configurarlo per un progetto, dal README del repository."\nsource: "README.md"\nsourceHash: "sha256:0"\n---\n\nTesto.\n';
  assert.deepEqual(problemsOf({ "site/i18n/it/setup.md": good, "site/i18n/it/skills/other.md": good.replace("README.md", "skills/other/SKILL.md") }), []);
  assert.deepEqual(problemsOf({ "site/i18n/it/setup.md": '---\ntitle: "Breve"\n---\n', "site/i18n/it/skills/demo.md": good }), [
    "i18n/it/setup.md: no description",
    "i18n/it/setup.md: no source",
    "i18n/it/setup.md: no sourceHash",
    'i18n/it/setup.md: title is 18 characters with " · eng-skills", not 30 to 60',
    "i18n/it/skills/demo.md: no generated page skills/demo to translate (it has a hand-written page, or the repository ships no such component)",
  ]);
});
