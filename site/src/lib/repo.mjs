// Facts the pages show that the repository already holds, read at build time so the site keeps no second
// copy: the plugin's version from its manifest, the install commands from the README, and which top-level
// documents exist. A missing manifest, version or install command fails the build and names it.
import { existsSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { readmeInstall } from "../../scripts/pages.mjs";

/** The repository root: the site is built from `site/`. */
export const REPO = resolve(process.cwd(), "..");
export const REPO_URL = "https://github.com/MrBogomips/eng-skills";

/** The plugin's version, from `.claude-plugin/plugin.json`. */
export function version() {
  const path = join(REPO, ".claude-plugin", "plugin.json");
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
  const path = join(REPO, "README.md");
  const block = readmeInstall(readFileSync(path, "utf8"));
  if (!block) throw new Error(`${path}: no code block in an Installation section, for the home page's install commands`);
  return block;
}

/** The repository's top-level documents for readers: README.md always, DESIGN.md once it exists. */
export function repoDocuments() {
  return ["README.md", "DESIGN.md"]
    .filter((file) => existsSync(join(REPO, file)))
    .map((file) => ({ file, href: file === "README.md" ? `${REPO_URL}#readme` : `${REPO_URL}/blob/main/${file}` }));
}
