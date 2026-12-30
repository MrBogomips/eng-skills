import assert from "node:assert/strict";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { readCollection } from "./collection.mjs";

const README = "# p\n\n## Installation\n\n```text\n/plugin marketplace add a/b\n/plugin install p@m\n```\n";

function repository(t, { manifest = { version: "1.2.3" }, readme = README } = {}) {
  const root = mkdtempSync(join(tmpdir(), "collection-"));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  const write = (path, text) => {
    mkdirSync(dirname(join(root, path)), { recursive: true });
    writeFileSync(join(root, path), text);
  };
  write("plugins/p/.claude-plugin/plugin.json", JSON.stringify(manifest));
  write("plugins/p/README.md", readme);
  write("plugins/p/skills/one/SKILL.md", "---\nname: one\n---\n");
  write("plugins/p/agents/reader.md", "---\nname: reader\n---\n");
  return root;
}

test("a plugin comes with its version, its command, its skills and its agents", (t) => {
  assert.deepEqual(readCollection(repository(t)), {
    marketplace: "/plugin marketplace add a/b",
    plugins: [{ name: "p", page: "p/", version: "1.2.3", install: "/plugin install p@m", skills: [{ name: "one", page: "p/skills/one" }], agents: [{ name: "reader", page: "p/agents/reader" }] }],
  });
});

test("a plugin without a version stops the build", (t) => {
  assert.throws(() => readCollection(repository(t, { manifest: {} })), /plugins\/p: no version/);
});

test("a plugin whose README gives no install command stops the build", (t) => {
  assert.throws(() => readCollection(repository(t, { readme: "# p\n" })), /plugins\/p\/README\.md: no \/plugin install/);
});

test("this repository can be read", () => {
  const { plugins } = readCollection(resolve(dirname(fileURLToPath(import.meta.url)), "../../.."));
  assert.equal(plugins[0].name, "eng-skills");
  for (const plugin of plugins) assert.ok(plugin.skills.length > 0, plugin.name);
});
