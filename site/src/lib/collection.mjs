// What the home page says the repository ships, read from the repository at build time: every plugin with its version,
// its install command, its skills and its agents. A plugin without a version or an install command fails the build.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { readmeInstall } from "../../scripts/pages.mjs";
import { components, pluginPageId, plugins } from "../../scripts/prepare.mjs";

const MARKETPLACE = /^\/plugin marketplace add \S+$/m;
const INSTALL = /^\/plugin install \S+$/m;

/** { marketplace, plugins: [{ name, page, version, install, skills: [{ name, page }], agents: [{ name, page }] }] } */
export function readCollection(root) {
  const shipped = components(root);
  const all = plugins(root).map((name) => {
    const home = join(root, "plugins", name);
    const { version } = JSON.parse(readFileSync(join(home, ".claude-plugin/plugin.json"), "utf8"));
    if (!version) throw new Error(`plugins/${name}: no version in its manifest`);
    const commands = readmeInstall(readFileSync(join(home, "README.md"), "utf8"))?.code ?? "";
    const install = commands.match(INSTALL)?.[0];
    if (!install) throw new Error(`plugins/${name}/README.md: no /plugin install command in its Installation section`);
    const of = (kind) => shipped.filter((c) => c.plugin === name && c.kind === kind).map((c) => ({ name: c.name, page: c.page }));
    return { name, page: `${pluginPageId(name).replace(/\/index$/, "")}/`, version, install, marketplace: commands.match(MARKETPLACE)?.[0], skills: of("skill"), agents: of("agent") };
  });
  const marketplace = all.find((p) => p.marketplace)?.marketplace;
  if (!marketplace) throw new Error("no plugin's README says how to add the marketplace");
  return { marketplace, plugins: all.map(({ marketplace: _, ...plugin }) => plugin) };
}
