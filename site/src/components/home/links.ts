// The addresses the home leads to.
import type { Lang } from "./text";

const BASE = "/eng-skills/";
export const REPOSITORY = "https://github.com/MrBogomips/eng-skills";
/** Every plugin carries the same copy: this is the first one's. */
export const PRINCIPLES = `${REPOSITORY}/blob/main/plugins/eng-skills/PRINCIPLES.md`;

/** A page of the site, in the page's language. */
export const pageOf = (lang: Lang, path: string): string => `${BASE}${lang === "it" ? "it/" : ""}${path}`;
