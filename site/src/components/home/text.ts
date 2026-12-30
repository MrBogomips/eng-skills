// The words of the home page, in both languages.
import { en } from "./text.en";
import { it } from "./text.it";

export type Lang = "en" | "it";
export type AreaId = "eng-skills" | "ui-skills" | "sec-skills" | "ops-skills";
export const AREAS: readonly AreaId[] = ["eng-skills", "ui-skills", "sec-skills", "ops-skills"];

/** What one step of the method is for one responsibility: a sentence, and the file, check or agent behind it. */
export interface Tread {
  readonly says: string;
  readonly code?: string;
}

export interface Step {
  readonly name: string;
  readonly by: Readonly<Record<AreaId, Tread>>;
}

export interface HomeText {
  readonly opening: {
    readonly title: string;
    readonly lead: string;
    readonly choose: string;
    readonly pick: string;
    /** The step that stays with the person, by its place. */
    readonly steps: readonly Step[];
    readonly note: string;
  };
  readonly areas: {
    readonly title: string;
    readonly text: string;
    readonly by: Readonly<Record<AreaId, { readonly name: string; readonly example: string; readonly says: string; readonly limits: string; /** The skill the reviewer does not read, when there is one. */ readonly unreviewed?: string }>>;
    /** One question for each skill, by the skill's name. */
    readonly questions: Readonly<Record<string, string>>;
    /** Where a skill is going, for the few that are leaving their plugin. */
    readonly moving: Readonly<Record<string, string>>;
    readonly reviewer: readonly [one: string, many: string];
    readonly except: string;
    readonly english: string;
  };
  readonly principles: { readonly title: string; readonly text: string; readonly list: readonly { readonly name: string; readonly says: string }[]; readonly all: string };
  readonly start: { readonly title: string; readonly text: string; readonly first: string; readonly then: string; readonly guide: string; readonly source: string };
}

export const HOME: Readonly<Record<Lang, HomeText>> = { en, it };
