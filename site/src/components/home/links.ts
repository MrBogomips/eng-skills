// The addresses the home leads to.
import type { Lang } from "./text";

const BASE = "/eng-skills/";
export const REPOSITORY = "https://github.com/MrBogomips/eng-skills";

/** A page of the site, in the page's language. */
export const pageOf = (lang: Lang, path: string): string => `${BASE}${lang === "it" ? "it/" : ""}${path}`;
