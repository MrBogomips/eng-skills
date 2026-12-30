// relations.json: what each skill and agent reads, creates and updates, and which others it works with. One home for these
// facts: the page `tools` is written from it in both languages, and checkRelations() compares it with the plugins' files.
//
// A file is its default path, as the product writes it. What is not a file (the code, the diff) goes under `readsAlso` and
// `writesAlso`, with a word of WORDS, which holds it in every language.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { extname, join } from "node:path";
import { frontmatter, REPO_URL, siteUrl } from "./pages.mjs";

export const RELATIONS = "relations.json";
const FILES = ["reads", "creates", "updates"];
const OTHERS = ["readsAlso", "writesAlso"];
const LISTS = [...FILES, ...OTHERS, "worksWith"];
const TEXT = new Set([".md", ".mjs", ".js", ".ts", ".py", ".sh", ".json", ".yaml", ".yml", ".txt"]);

export const WORDS = {
  code: "codice",
  diff: "diff",
  tests: "test",
  documentation: "documentazione",
  "decision records": "decisioni registrate",
  pipelines: "pipeline",
  "CI runs": "esecuzioni della CI",
  "API contract": "contratto dell’API",
  configuration: "configurazione",
  "git history": "storia di git",
  design: "design",
  styles: "stili",
  components: "componenti",
  "issue or plan": "issue o piano",
};

const PAGE = {
  en: {
    title: "What each tool reads and writes",
    description: "Every skill and agent of the four plugins in one table: the files it reads, those it creates or updates in the project, and which others it works with.",
    intro: [
      "A skill or an agent works on the files of your project. These tables say which ones, and which other skills and agents it works with. *Creates* means that it writes the file when it is missing, *updates* that it changes the file once it exists. A skill also reads the files it writes. `ui-feature` ends by deleting the folder of a prototype, and `ui-mockup` writes in the folder of the piece of work. Paths are the default ones: a project can move most of them.",
      "Agents that review change nothing in the project, and return a report. The code and the documents a tool works on are named without a path.",
    ],
    which: "Which one to use",
    independent: "The four plugins are independent: install the ones you need. The marketplace is added once, for all of them.",
    asks: ["Your question", "Skill", "Plugin"],
    columns: ["Skill or agent", "Files", "Works with"],
    uses: { reads: "Reads", both: "Creates and updates", creates: "Creates", updates: "Updates" },
    none: "—",
  },
  it: {
    title: "Che cosa legge e scrive ogni strumento",
    description: "Tutte le skill e gli agenti dei quattro plugin in una tabella: i file che leggono, quelli che creano o aggiornano nel progetto e con chi lavorano.",
    intro: [
      "Una skill o un agente lavora sui file del tuo progetto. Queste tabelle dicono quali, e con quali altre skill e agenti lavora. *Crea* vuol dire che scrive il file quando manca, *aggiorna* che lo modifica quando c'è già. Una skill legge anche i file che scrive. `ui-feature` alla fine elimina la cartella di un prototipo, e `ui-mockup` scrive nella cartella di lavoro. I percorsi sono quelli predefiniti: un progetto può spostarne la maggior parte.",
      "Gli agenti che fanno review non cambiano niente nel progetto, e restituiscono un report. Il codice e i documenti su cui uno strumento lavora sono indicati senza percorso.",
    ],
    which: "Quale usare",
    independent: "I quattro plugin sono indipendenti: installa quelli che ti servono. Il marketplace si aggiunge una volta sola, per tutti.",
    asks: ["La tua domanda", "Skill", "Plugin"],
    columns: ["Skill o agente", "File", "Lavora con"],
    uses: { reads: "Legge", both: "Crea e aggiorna", creates: "Crea", updates: "Aggiorna" },
    none: "—",
  },
};

/** The page of the relations: the question each skill answers (`questions`, by name), then one table for each plugin. Names are linked, all of them: it is the way to their pages. */
export function relationsPage({ tools, components, plugins, questions = {}, lang, history }) {
  const t = PAGE[lang];
  const pages = new Map(components.map((c) => [c.name, c.page]));
  const name = (n) => (pages.has(n) ? `[\`${n}\`](${siteUrl(pages.get(n), lang)})` : `\`${n}\``);
  const list = (files, words = []) => [...files.map((f) => `\`${f}\``), ...words.map((w) => (lang === "en" ? w : WORDS[w]))].join(", ");
  const uses = ({ reads = [], creates = [], updates = [], readsAlso, writesAlso }) =>
    Object.entries({
      reads: list(reads.filter((f) => !creates.includes(f) && !updates.includes(f)), readsAlso),
      both: list(creates.filter((f) => updates.includes(f))),
      creates: list(creates.filter((f) => !updates.includes(f))),
      updates: list(updates.filter((f) => !creates.includes(f)), writesAlso),
    })
      .filter(([, what]) => what)
      .map(([use, what]) => `**${t.uses[use]}**: ${what}`)
      .join("<br />");
  const row = ({ name: n }) => {
    const e = tools[n] ?? {};
    return `| ${[`<a id="${n}"></a>${name(n)}`, uses(e) || t.none, (e.worksWith ?? []).map(name).join(", ") || t.none].join(" | ")} |`;
  };
  const table = (plugin) => {
    const own = components.filter((c) => c.plugin === plugin).toSorted((a, b) => b.kind.localeCompare(a.kind) || a.name.localeCompare(b.name));
    return [`## <a id="${plugin}" />${plugin}`, "", `| ${t.columns.join(" | ")} |`, `|${" --- |".repeat(t.columns.length)}`, ...own.map(row)].join("\n");
  };
  const cells = (list) => `| ${list.join(" | ")} |`;
  const asked = plugins.flatMap((plugin) => components.filter((c) => c.plugin === plugin && questions[c.name]).map((c) => cells([questions[c.name], name(c.name), `\`${plugin}\``])));
  const which = asked.length > 0 ? [`## <a id="which" />${t.which}`, t.independent, [cells(t.asks), cells(t.asks.map(() => "---")), ...asked].join("\n")] : [];
  const head = frontmatter({
    title: t.title,
    description: t.description,
    editUrl: `${REPO_URL}/edit/main/site/${RELATIONS}`,
    published: history.published,
    lastUpdated: history.updated ?? history.published,
  });
  return `${head}\n${[...t.intro, ...which, ...plugins.map(table)].join("\n\n")}\n`;
}

/** The text of a skill's folder, or of an agent's file: what the product itself says, without the skill's README. */
function productText(root, c) {
  const read = (path) => readFileSync(path, "utf8");
  if (c.kind === "agent") return read(join(root, c.source));
  const dir = join(root, c.dir);
  return readdirSync(dir, { recursive: true })
    .filter((f) => TEXT.has(extname(f)) && f !== "README.md" && statSync(join(dir, f)).isFile())
    .map((f) => read(join(dir, f)))
    .join("\n");
}

/** Problems of relations.json against the repository: one line each. */
export function checkRelations(site, root, components) {
  const path = join(site, RELATIONS);
  if (!existsSync(path)) return [];
  const { tools } = JSON.parse(readFileSync(path, "utf8"));
  const problems = [];
  const texts = new Map(components.map((c) => [c.name, productText(root, c)]));
  for (const name of texts.keys()) if (!tools[name]) problems.push(`${name} is in the repository and has no entry`);
  for (const [name, entry] of Object.entries(tools)) {
    const text = texts.get(name);
    if (text === undefined) {
      problems.push(`${name} has an entry and is not in the repository`);
      continue;
    }
    for (const list of LISTS) if (!Array.isArray(entry[list])) problems.push(`${name}: no list "${list}"`);
    for (const file of FILES.flatMap((list) => entry[list] ?? [])) if (!text.includes(file.replace(/\/$/, ""))) problems.push(`${name}: its files never name ${file}`);
    for (const word of OTHERS.flatMap((list) => entry[list] ?? [])) if (!WORDS[word]) problems.push(`${name}: "${word}" is not among the words of scripts/relations.mjs`);
    for (const other of entry.worksWith ?? []) {
      if (!tools[other]) problems.push(`${name}: works with ${other}, which has no entry`);
      else if (!tools[other].worksWith?.includes(name)) problems.push(`${name}: works with ${other}, whose entry does not say so`);
      if (!text.includes(other) && !texts.get(other)?.includes(name)) problems.push(`${name}: neither its files nor those of ${other} name the other`);
    }
  }
  return problems.map((p) => `${RELATIONS}: ${p}`);
}
