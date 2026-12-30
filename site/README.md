# Documentation site

The source of <https://mrbogomips.github.io/eng-skills/>, in English (at the root) and Italian (under `it/`),
with a dark and a light theme.

It is an Astro site on Starlight, themed and checked by the MrBogomips site harness: `@mrbogomips/theme` gives
the look, the header and footer, the language switch and the theme toggles; `@mrbogomips/seo` gives the
metadata, the sitemap, `llms.txt`, the Markdown copies and the gates. The site's URL, base path, languages, mark
and inks come from its entry, `eng-skills`, in the harness's registry.

## Build and preview

Requirements: Node 24 and pnpm 11.

```bash
cd site
pnpm install
pnpm build                  # writes the generated pages, then astro build and the harness's build checks
pnpm preview                # http://localhost:4321/eng-skills/
node check.mjs              # the source check, with Node alone
pnpm test                   # unit tests of the site's scripts
pnpm i18n:status            # which translations are fresh, stale or missing
```

The harness packages are private on GitHub Packages: a developer reads them with a classic token that has only
`read:packages`, in the user-level `~/.npmrc`, never in the repository; the site's own `.npmrc` only names the
registry of the `@mrbogomips` scope.

## The site-kit plugin

The repository requires the `site-kit` Claude Code plugin (it draws the site's images). The declaration is
committed in `.claude/settings.json` at the repository root: the `web-platform` marketplace, the plugin enabled,
and a SessionStart hook that checks it is installed. `check:static` fails with the rule `site-kit-declaration`
while the declaration is incomplete. Each checkout installs the plugin once, from `site/`, then restarts the
session at the repository root:

```bash
pnpm exec mrbogomips-seo site-kit install   # reads github.com/MrBogomips/web-platform
pnpm exec mrbogomips-seo site-kit setup     # writes or completes the declaration; a repeat run changes nothing
```

## Gates

```bash
pnpm exec mrbogomips-seo check:static dist --site eng-skills
pnpm exec mrbogomips-seo check:browser dist --site eng-skills    # needs: pnpm exec playwright install chromium
pnpm exec mrbogomips-seo check:previews dist --site eng-skills
```

`check.mjs` adds what the gates do not see: the README's Installation section has the install commands, every
hand-written page exists in both languages and belongs to a skill or agent the repository ships (and not to one
whose README now gives its page), Italian pages link Italian pages, every link to a page or an anchor finds it,
and no source carries AI attribution.

## Where the pages come from

The site keeps no second copy of what the repository already says, but for `relations.json`. `scripts/prepare.mjs` runs before every
build (`pnpm build`, `pnpm dev`) and writes these pages, all ignored by git:

| Page | Written from |
| --- | --- |
| `setup` (the page of `eng-skills`), `<plugin>/` | The whole README of the plugin, but for the sections about developing it |
| `principles` | `plugins/eng-skills/PRINCIPLES.md` |
| `tools` (What each tool reads and writes) | `relations.json`, in both languages, with the words in `scripts/relations.mjs` |
| `method`, `story` | The hand-written `pages/method.mdx` and `pages/story.mdx` |
| `skills/<name>` | The skill's own `README.md` if it has one; else the hand-written `pages/skills/<name>.mdx`; else a short page from the `description` in its `SKILL.md` |
| `agents/<name>` | The hand-written `pages/agents/<name>.mdx`; else a short page from the agent's `description` |
| `<plugin>/skills/<name>`, `<plugin>/agents/<name>` | The same, for the plugins other than `eng-skills`; hand-written pages go to `pages/<plugin>/<kind>/<name>.mdx` |

The sidebar has one section per plugin of `plugins/`. The pages of `eng-skills` have no plugin in their address,
which predates the other plugins, and neither has its plugin page, `/setup/`.

The first time a section names a skill, an agent or a plugin in code, the build turns the name into a link to its page
(`linkNames` in `scripts/pages.mjs`), so nobody writes those links by hand.

`relations.json` says, for each skill and agent, the files it reads, creates and updates, and the others it works with. Update
it with the skill: the build fails when an entry has no skill or agent, when one has no entry, and when a relation is
written on one side only. `docs-check.json` gives the same data to the review of the site.

A new skill or agent therefore gets its page, its sidebar entry and its place on the home page
with no change to the site; its question on the home page is a line in `src/components/home/text.en.ts` and `text.it.ts`, and
without one the page shows its name alone. A new plugin needs an area in the same files, or the build fails. Pages from a README or a description are translated by committed files under `i18n/it/` (see
[Translating a generated page](#translating-a-generated-page)); without a translation, or once the English text has
changed since it was translated, the Italian site shows the English page as untranslated, with Starlight's notice
and `noindex`, and the build warns without failing. When a skill gains a README, its hand-written pages stop being used:
`check.mjs` fails until they are deleted. `prepare.mjs` writes the new pages only once all of them were made, so a
failure leaves the last good set in place.

The home page also reads the repository at build time (`src/lib/collection.mjs`): each plugin's version comes from its manifest,
its install command from the Installation section of its README, its skills and agents from its folders.

## Layout

| Path | What it holds |
| --- | --- |
| `astro.config.mjs` | One call to the harness's `defineSiteConfig`: title, navigation, sidebar |
| `src/content/docs/` | The home page (`index.mdx`, `it/index.mdx`) and the 404 page; the generated pages land here too |
| `pages/` | The hand-written pages: the guides and the agents, English under `pages/` and Italian under `pages/it/` |
| `relations.json` | What each skill and agent reads, writes and works with |
| `src/components/home/` | The home page: its parts, its styles and its words in both languages |
| `src/lib/collection.mjs` | What the home page says the repository ships: versions, install commands, skills, agents |
| `scripts/pages.mjs` | Pure functions that turn the repository's files into pages |
| `scripts/relations.mjs` | The page made from `relations.json`, and its checks |
| `scripts/prepare.mjs` | Reads the repository and writes the generated pages |
| `scripts/i18n.mjs` | Translations of the generated pages: freshness, the page made from each, and the `status`, `source` and `stamp` commands |
| `i18n/it/` | The Italian translations of the generated pages: `setup.md`, `principles.md`, `<plugin>/index.md`, `skills/<name>.md`, `<plugin>/skills/<name>.md`… |

## Writing a page

A page is an MDX file with a `title`, a `description` and a `sidebar.label` (the component's name). The gates
want the title, once the template adds ` · eng-skills`, between 30 and 60 characters, and a description of 70 to
160. Every hand-written page has an Italian twin with the same file name under `pages/it/`. Edits to `pages/`
reach the site at the next `pnpm build` or `pnpm dev`.

- **Headings** carry a fixed anchor before their text: `## <a id="limits" />Limits`. Links to a heading use the
  anchor (`/eng-skills/skills/docs-impact/#limits`), so they survive a change of wording and work the same in both
  languages.
- **Links** between pages are absolute paths with the base: `/eng-skills/setup/` in English,
  `/eng-skills/it/setup/` in Italian.
- **No relative imports**: a hand-written page is copied into `src/content/docs/` before the build, so a path
  relative to `pages/` would not resolve there. Import from `src/` with a path relative to the copy, as
  `index.mdx` does.
- A skill page says what the skill does, when Claude Code uses it, how to invoke it, what it produces and its
  limits. It distils `SKILL.md` for a reader who uses the skill; it never copies it.

Tone: a colleague explaining the plugin. Technical and exact, in full sentences; no marketing filler, no invented
facts. Every claim must match the skill's `SKILL.md`, its references and scripts, or the README.

## Translating a generated page

A translation is a Markdown file in `i18n/it/`, named after the page (`setup.md`, `skills/<name>.md`,
`agents/<name>.md`). Its front matter holds the Italian `title` and `description` (in the ranges above), the file
the English page comes from (`source`) and the hash of the English text it was translated from (`sourceHash`):

```bash
pnpm i18n:status                                  # fresh, stale and missing translations (--check: exit 1 unless all fresh)
node scripts/i18n.mjs source setup > setup.en.md  # the English text to translate, exactly as it is hashed
node scripts/i18n.mjs stamp setup                 # after translating: record the current source and hash
```

The body keeps the English page's headings, in the same number and order: the build gives each Italian heading the
anchor of its English twin, so links to `#project-configuration` work in both languages, and turns links to English
pages (`/eng-skills/...`) into links to Italian ones. Code, commands, file names and the names of skills, agents
and configuration keys stay in English. The Italian page's edit link goes to the English source, which the
translation follows.

When the English text changes, the translation goes stale: translate the new text, or update the old translation
from the diff, then stamp it again. The 404 page has no Italian twin: GitHub Pages serves only the root
`404.html`, so the Italian one is Starlight's untranslated fallback.

## Publishing

`.github/workflows/pages.yml` checks the sources, runs the scripts' tests, builds the site with the harness's
build checks, runs the browser and preview gates on every push to `main` that changes the site or a file it
reads, and deploys `site/dist/` to GitHub Pages (the repository's Pages source must be "GitHub Actions"). A pull
request that changes them runs the same checks and deploys nothing.
