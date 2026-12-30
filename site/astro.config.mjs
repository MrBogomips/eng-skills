// The eng-skills site on the MrBogomips site harness. The URL, base path, languages, mark and inks come
// from the site's entry ("eng-skills") in the governed-site registry of @mrbogomips/seo; the site adds its
// title, sidebar, edit link and its own styles. The skill and agent pages are written by
// scripts/prepare.mjs before each build, so the sidebar has one section per plugin and lists whatever it
// ships: a new plugin, skill or agent appears with no change here.
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { defineSiteConfig } from "@mrbogomips/theme";
import { components, pagePrefix, pluginPageId, plugins } from "./scripts/prepare.mjs";

const ROOT = resolve(fileURLToPath(import.meta.url), "../..");
const KINDS = [
  { kind: "skill", directory: "skills", label: "Skills", translations: { it: "Skill" } },
  { kind: "agent", directory: "agents", label: "Agents", translations: { it: "Agenti" } },
];
const shipped = components(ROOT);

/** One sidebar section per plugin: its page, then a group for each kind of component it ships. */
const pluginSections = plugins(ROOT).map((plugin) => ({
  label: plugin,
  items: [
    { label: "The plugin", translations: { it: "Il plugin" }, slug: pluginPageId(plugin).replace(/\/index$/, "") },
    ...KINDS.filter(({ kind }) => shipped.some((c) => c.plugin === plugin && c.kind === kind)).map(
      ({ directory, label, translations }) => ({ label, translations, items: [{ autogenerate: { directory: `${pagePrefix(plugin)}${directory}` } }] }),
    ),
  ],
}));

export default defineSiteConfig("eng-skills", {
  zoomImages: true,
  valueProposition: {
    en: "engineering governed with method",
    it: "responsabilità governate con metodo",
  },
  navigation: {
    en: [{ label: "Areas", path: "#areas" }, { label: "Method", path: "method/" }, { label: "Install", path: "#start" }],
    it: [{ label: "Ambiti", path: "#areas" }, { label: "Metodo", path: "method/" }, { label: "Installazione", path: "#start" }],
  },
  starlight: {
    title: "eng-skills",
    sidebar: [
      { label: "Overview", translations: { it: "Panoramica" }, slug: "" },
      { label: "The method", translations: { it: "Il metodo" }, slug: "method" },
      { label: "An API, start to finish", translations: { it: "Un’API, dall’inizio alla fine" }, slug: "story" },
      { label: "What each tool reads and writes", translations: { it: "Che cosa legge e scrive ogni strumento" }, slug: "tools" },
      { label: "The principles", translations: { it: "I principi" }, slug: "principles" },
      ...pluginSections,
    ],
  },
});
