# eng-skills

Four Claude Code plugins with skills and agents for software engineering work. They share this repository, its CI and
its documentation site; each one is installed on its own and has its own version.

| Plugin | What it is for |
|--------|----------------|
| [`eng-skills`](plugins/eng-skills/README.md) | Technical writing, documentation impact checks, architecture decision records, CI/CD pipelines, API design, integration design, persistence design, safe migrations, codebase conventions, legacy modernization, testing strategy, design simplification, domain-driven design, domain knowledge and clean architecture |
| [`ui-skills`](plugins/ui-skills/README.md) | The frontend flow: design tokens, UI kit, features, mockups, prototypes and checks, on React, TypeScript, Storybook and Playwright |
| [`sec-skills`](plugins/sec-skills/README.md) | Technical security decisions: access control, personal data, threat models and the software supply chain |
| [`ops-skills`](plugins/ops-skills/README.md) | Platform and operations work: delivery pipelines and branches, observability, environments, resilience, release rollout, incident readiness and performance |

## Installation

```text
/plugin marketplace add MrBogomips/claude-plugins
/plugin install eng-skills@mrbogomips
```

Replace `eng-skills` with the plugin you want. No plugin needs the others.

## Documentation

<https://mrbogomips.github.io/eng-skills/>, in English and Italian. Its source is in [`site/`](site/README.md).

## Development

```sh
claude --plugin-dir plugins/<plugin>           # try a plugin from this checkout
claude plugin validate plugins/<plugin> --strict
```

Releases are tagged `<plugin>--v<version>`. [`AGENTS.md`](AGENTS.md) has the layout, the commands and the rules for
contributors.

## License

MIT
