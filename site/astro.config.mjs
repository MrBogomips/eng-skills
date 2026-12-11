// The eng-skills site on the MrBogomips site harness. The URL, base path, languages, mark and inks come
// from the site's entry ("eng-skills") in the governed-site registry of @mrbogomips/seo; the site adds its
// title, sidebar, edit link and its own styles. The skill and agent pages are written by
// scripts/prepare.mjs before each build, so the sidebar lists whatever the repository ships: a new skill
// or agent appears with no change here.
import { defineSiteConfig } from "@mrbogomips/theme";

const REPO_URL = "https://github.com/MrBogomips/eng-skills";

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
      { label: "Skills", translations: { it: "Skill" }, items: [{ autogenerate: { directory: "skills" } }] },
      { label: "Agents", translations: { it: "Agenti" }, items: [{ autogenerate: { directory: "agents" } }] },
    ],
  },
});
