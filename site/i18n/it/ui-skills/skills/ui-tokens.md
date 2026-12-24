---
title: "Skill ui-tokens: i design token"
description: "Modifica i design token di un frontend (colori, spaziature, temi, contrasto) nella loro unica fonte e ricompila gli stili con i controlli superati."
source: "plugins/ui-skills/skills/ui-tokens/README.md"
sourceHash: "sha256:d2228f0a952e1e6ac74f0939e63a0dc49a05921e442f98820e949ffe77c614d7"
---

Modifica un colore, una spaziatura, un raggio o un tema nei file di token che li definiscono, e ricompila i fogli di
stile che li usano. Ottieni il nuovo valore in ogni tema, con il contrasto fra testo e sfondo controllato in ciascuno.

## Perché

«Rendi il verde più scuro» finisce per diventare una modifica in cinque fogli di stile, e un tema scuro con testo illeggibile.
Con i design token il valore vive in un solo posto, ma solo finché nessuno modifica i file generati, e finché ogni
componente usa il token che dice a che cosa serve il colore. Questa skill mantiene vere entrambe le condizioni.

## Uso

Chiedi con parole tue:

```text
Make our brand green a bit darker everywhere.
Add a dark theme.
The contrast of the muted text is too low.
```

Ottieni la fonte dei token modificata, i file di output ricompilati e il risultato dei controlli sui token. Per vedere
i token che uno stile può usare, esegui:

```sh
node .ui-skills/scripts/ui-check.mjs token-list
```

## Ingressi e uscite

- **Fonte**: i file di token, nel formato del Design Tokens Community Group (DTCG), in `tokens/`.
- **Uscite**: `src/tokens/`, compilati da Terrazzo. Non modificarli mai a mano: il controllo li confronta con la fonte.

## Requisiti

- I controlli e lo strumento per i token installati da [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md), passo 1.

## Configurazione

`.ui-skills/ui-tokens.md`, nel suo front matter:

| Impostazione | Valore predefinito | Che cosa cambia |
|---|---|---|
| `tokens_tool` | `terrazzo` | il nome del compilatore, per persone e agenti: nessuno script lo legge |
| `tokens_resolver` | `tokens/tokens.resolver.json` | dove i controlli trovano la fonte; tienilo uguale a `tokens` in `terrazzo.config.ts` |
| `tokens_out` | `src/tokens` | dove i controlli trovano i file compilati; tienilo uguale a `outDir` in `terrazzo.config.ts` |
| `primitive_token_prefixes` | `[color-palette-, space-scale-]` | i token che solo altri token possono usare |

## Limiti

- Terrazzo è l'unico compilatore supportato dai controlli.
- Il contrasto viene controllato per le coppie di testo e sfondo elencate in `terrazzo.config.ts`: una coppia che
  nessuno ha elencato non lo è.
- Non sceglie il design.

## Skill correlate

- **Si abbina a**: [`ui-kit`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-kit/README.md): quando un componente richiede un valore che nessun token fornisce.
- **Si abbina a**: [`ui-feature`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-feature/README.md): quando una schermata richiede un valore che nessun token fornisce.
- **Si abbina a**: [`ui-check`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-check/README.md): esegue i controlli e ne legge i report.
- **Si abbina a**: [`ui-setup`](https://github.com/MrBogomips/eng-skills/blob/main/plugins/ui-skills/skills/ui-setup/README.md): porta i token in un progetto esistente.
