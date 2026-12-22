// The eng-skills site on the MrBogomips site harness. The URL, base path, languages, mark and inks come
// from the site's entry ("eng-skills") in the governed-site registry of @mrbogomips/seo; the site adds its
// title, sidebar, edit link and its own styles. The skill and agent pages are written by
// scripts/prepare.mjs before each build, so the sidebar has one section per plugin and lists whatever it
// ships: a new plugin, skill or agent appears with no change here.
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineSiteConfig } from "@mrbogomips/theme";
import { components, pagePrefix, plugins } from "./scripts/prepare.mjs";

const REPO_URL = "https://github.com/MrBogomips/eng-skills";

const ROOT = resolve(fileURLToPath(import.meta.url), "../..");
const KINDS = [
  { kind: "skill", directory: "skills", label: "Skills", translations: { it: "Skill" } },
  { kind: "agent", directory: "agents", label: "Agents", translations: { it: "Agenti" } },
];
const shipped = components(ROOT);

/** One sidebar section per plugin, with a group for each kind of component it ships. */
const pluginSections = plugins(ROOT).map((plugin) => ({
  label: plugin,
  items: KINDS.filter(({ kind }) => shipped.some((c) => c.plugin === plugin && c.kind === kind)).map(
    ({ directory, label, translations }) => ({ label, translations, items: [{ autogenerate: { directory: `${pagePrefix(plugin)}${directory}` } }] }),
  ),
}));

export default defineSiteConfig("eng-skills", {
  zoomImages: true,
  valueProposition: {
    en: "engineering skills for Claude Code",
    it: "skill di ingegneria per Claude Code",
  },
  starlight: {
    title: "eng-skills",
    customCss: ["./src/styles/site.css"],
    social: [{ icon: "github", label: "GitHub", href: REPO_URL }],
    editLink: { baseUrl: `${REPO_URL}/edit/main/site/` },
    sidebar: [
      { label: "Overview", translations: { it: "Panoramica" }, slug: "" },
      { label: "Install and configure", translations: { it: "Installa e configura" }, slug: "setup" },
      ...pluginSections,
    ],
  },
});
