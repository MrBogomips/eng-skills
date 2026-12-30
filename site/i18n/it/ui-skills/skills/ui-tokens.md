---
title: "Skill ui-tokens: i design token"
description: "Modifica i design token di un frontend (colori, spaziature, temi) nella loro unica fonte, ricompila gli stili e controlla il contrasto in ogni tema."
source: "plugins/ui-skills/skills/ui-tokens/README.md"
sourceHash: "sha256:dff0b97229a60218eabb87d8eb0cadf29432391c0a24612fa8fc4e2d016f67ef"
---

Modifica un colore, una spaziatura, un raggio o un tema nei file di token che li definiscono, e ricompila i fogli di
stile che li usano. Ottieni il nuovo valore in ogni tema, con il contrasto fra testo e sfondo controllato in ciascuno.

## Perché

«Rendi il verde più scuro» finisce per diventare una modifica in cinque fogli di stile, e un tema scuro con testo
illeggibile. Con i design token il valore vive in un solo posto, ma solo finché nessuno modifica i file generati, e
finché ogni componente usa il token che dice a che cosa serve il colore. Questa skill mantiene vere entrambe le
condizioni.

## Casi d'uso

### Cambiare un colore ovunque

- **Contesto:** il verde del marchio è troppo chiaro, e lo usano molte schermate.
- **Azione:** chiedine uno più scuro.
- **Risultato:** il valore cambia nella fonte dei token, i fogli di stile vengono ricompilati e il contrasto delle
  coppie dichiarate viene controllato in ogni tema.

### Aggiungere un valore che nessun token dà

- **Contesto:** a una schermata serve un colore di sfondo per un avviso, e nessun token dice «warning».
- **Azione:** chiedi il token.
- **Risultato:** un token che prende il nome dal suo ruolo, con un valore in ogni tema, in una modifica a sé prima
  della schermata che lo usa.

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

## Configurazione

`.ui-skills/ui-tokens.md`, nel suo front matter. Il file è committato con il progetto. `ui-setup` lo crea; se manca, lo
crea questa skill:

| Impostazione | Nel template | Che cosa cambia |
|---|---|---|
| `tokens_tool` | `terrazzo` | il nome del compilatore, per persone e agenti: nessuno script lo legge |
| `tokens_resolver` | `tokens/tokens.resolver.json` | dove i controlli trovano la fonte; tienilo uguale a `tokens` in `terrazzo.config.ts` |
| `tokens_out` | `src/tokens` | dove i controlli trovano i file compilati; tienilo uguale a `outDir` in `terrazzo.config.ts` |
| `primitive_token_prefixes` | `[color-palette-, space-scale-]` | i token che solo altri token possono usare |

## Ingressi e uscite

- **File delle impostazioni**: `.ui-skills/ui-tokens.md`.
- **Fonte**: i file di token, nel formato del Design Tokens Community Group (DTCG), in `tokens/`.
- **Uscite**: `src/tokens/`, compilati da Terrazzo e inclusi nei commit. Non modificarli mai a mano: il controllo li
  confronta con la fonte.
- **Coppie di contrasto**: in `terrazzo.config.ts`, dove la skill aggiunge ogni nuova coppia di testo e sfondo.

## Requisiti

- I controlli e lo strumento per i token installati da [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/), passo 1.

## Limiti

- Terrazzo è l'unico compilatore supportato dai controlli.
- Il contrasto viene controllato per le coppie di testo e sfondo elencate in `terrazzo.config.ts`: una coppia che
  nessuno ha elencato non lo è.
- Non sceglie il design.

## Skill correlate

- **Si affianca a**: [`ui-kit`](/eng-skills/ui-skills/skills/ui-kit/): quando a un componente serve un valore che
  nessun token dà.
- **Si affianca a**: [`ui-feature`](/eng-skills/ui-skills/skills/ui-feature/): quando a una schermata serve un valore
  che nessun token dà.
- **Si affianca a**: [`ui-check`](/eng-skills/ui-skills/skills/ui-check/): esegue i controlli e ne legge i report.
- **Si affianca a**: [`ui-setup`](/eng-skills/ui-skills/skills/ui-setup/): porta i token in un progetto esistente.
- **Revisore**: [`ui-reviewer`](/eng-skills/ui-skills/agents/ui-reviewer/): applica a una modifica le regole di questa
  skill.
