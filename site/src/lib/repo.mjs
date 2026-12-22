// Facts the pages show that the repository already holds, read at build time so the site keeps no second
// copy: the version of eng-skills from its manifest, the install commands from its README, and which
// documents it has for readers. A missing manifest, version or install command fails the build and names it.
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { MAIN_PLUGIN_DIR, readmeInstall, REPO_URL } from "../../scripts/pages.mjs";

/** The folder of eng-skills: the site is built from `site/`. */
const PLUGIN = resolve(process.cwd(), "..", MAIN_PLUGIN_DIR);

/** The plugin's version, from `.claude-plugin/plugin.json`. */
export function version() {
  const path = join(PLUGIN, ".claude-plugin", "plugin.json");
  let manifest;
  try {
    manifest = JSON.parse(readFileSync(path, "utf8"));
  } catch (err) {
    throw new Error(`${path}: ${err.message}`);
  }
  if (!manifest.version) throw new Error(`${path}: no version`);
  return manifest.version;
}

/** The first code block of the README's Installation section: { lang, code }. */
export function installCommands() {
  const path = join(PLUGIN, "README.md");
  const block = readmeInstall(readFileSync(path, "utf8"));
  if (!block) throw new Error(`${path}: no code block in an Installation section, for the home page's install commands`);
  return block;
}

/** The plugin's documents for readers: README.md always, DESIGN.md once it exists. */
export function repoDocuments() {
  return ["README.md", "DESIGN.md"]
    .filter((file) => existsSync(join(PLUGIN, file)))
    .map((file) => ({ file, href: `${REPO_URL}/blob/main/${MAIN_PLUGIN_DIR}/${file}` }));
}
