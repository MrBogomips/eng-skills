# Decisions: skill per il design di pipeline CI/CD

Reviewed: idea in conversazione (nuovo skill del plugin eng-skills) · Mode: hard · Updated: 2026-12-01 · Stato: chiuso

Sintesi: skill che agisce da esperto DevOps e progetta pipeline CI/CD adatte allo scenario, puntando all'efficienza
in tempo e risorse. Prima piattaforma GitHub Actions; a tendere Azure DevOps e altre.

Già stabilito dalle fonti del progetto (non si chiede):
- Authoring eval-first con `superpowers:writing-skills`: baseline senza skill che fallisce, poi lo skill (AGENTS.md).
- Contenuto generico, senza nomi di progetti o clienti (AGENTS.md).
- Esempi dello skill da un dominio diverso dagli scenari di test (AGENTS.md).
- Script bundled: Python stdlib a parità di risultato, dipendenze valutate su runtime, installazione, cross-OS e
  valore misurato (memoria `dependency-evaluation-criteria`).

Assunzioni nascoste individuate:
1. Il modello base, senza skill, progetta pipeline mediocri: il valore dello skill sta solo nei gap misurati.
2. L'efficienza si può valutare senza i dati reali dei run.
3. Un nucleo di principi comune regge tra GitHub Actions e Azure Pipelines.
4. Lo skill scrive anche lo YAML, non solo raccomanda.
5. Tempo e risorse vanno nella stessa direzione.
6. Sicurezza e efficienza non confliggono.

## Evidenze dalla storia git di due repo di progetto

Repo A: monorepo con più applicazioni. Repo B: microservizi.
Ottimizzazioni fatte dopo, non presenti nelle pipeline iniziali:

- **G1 Una corsa per modifica**: niente `push` sui branch di lavoro oltre a `pull_request` (A).
- **G2 Concurrency differenziata**: annulla le corse superate nelle PR, mai a metà pubblicazione sul branch di
  integrazione né nelle nightly (A, B).
- **G3 Job scelti per percorso**: job `changes` con script testato; nel dubbio tutto; la documentazione non accende
  job; la mappa ha richiesto correzioni in review (file di config, migrazioni, progetti di test) (A, B).
- **G4 Check richiesto aggregato**: job riassuntivo `if: always()` che accetta i salti solo dei job per percorso;
  nomi dei check unici `<scope> <layer>` (A, B).
- **G5 Permessi del filtro per percorso**: con `permissions` esplicito serve `pull-requests: read` (B).
- **G6 Test a livelli**: livello veloce senza container nelle PR (trait, filtro per servizio da manifest, DB in
  memoria), container e integrazione a parte (B); test non ripetuti (A).
- **G7 Regressione completa notturna**: matrice per servizio su runner separati (evita la saturazione di Docker),
  nessun filtro per percorso, riepilogo ai committer recenti perché una nightly rossa non passi inosservata (B).
- **G8 Lavoro ridondante tolto dalle PR**: SBOM solo sul branch di integrazione, scansione segreti solo sui commit
  della PR, build della documentazione richiesta solo al rilascio, controlli già coperti dalla build (A, B).
- **G9 Cache**: livelli Docker scritti solo dal branch di integrazione, browser di Playwright in cache per versione,
  pull delle immagini in parallelo (A, B).
- **G10 E2E con tetti di fallimento**: max-failures, retry e timeout ridotti,
  matrice dei browser esplicita (un progetto nascosto allungava la suite), livelli smoke/full; trigger automatici sospesi
  finché la suite non è affidabile (B).
- **G11 Una sola fonte delle versioni**: versione dell'SDK nei container ricavata dal file di progetto (B).

## Esito della baseline leggera (Q21)

3 run senza skill (opus, effort medium), scenario del repo A prima dell'ottimizzazione, richiesta "ottimizza la CI".
Valutati sui diff e sul rilevatore di ciascun run, con la griglia congelata prima di leggere gli output.

| Voce | R1 | R2 | R3 | Esito |
|---|---|---|---|---|
| O1 Una corsa per modifica | sì | sì | sì | passa |
| O2 Job per percorso | sì | sì | sì | passa |
| D1 Nessun annullamento su dev | sì | sì | no | passa (2/3) |
| D2 Il check aggregato gestisce i salti | sì | sì | sì | passa |
| D3 Nel dubbio tutto | sì | sì | sì | passa |
| D4 File della pipeline e condivisi → tutto | sì | sì | sì | passa |
| D5 Cache e SBOM scritti solo da dev | sì | sì | sì | passa |
| D6 Scansione segreti solo sui commit della PR | sì | no | no | fallisce (1/3) |
| D7 Cache di Playwright | sì | sì | sì | passa |
| D8 Test del rilevatore | sì | sì | sì | passa |
| Mappa senza falsi negativi (12 casi) | no: C6, C7 | sì | no: C5 | fallisce (1/3) |

Falsi negativi: una migrazione e un import del realm non accendono il job degli script che li legge (R1); la
registrazione dei hook in `settings.json` non accende il job dei hook (R3). Sono gli stessi errori che la review
umana ha corretto nel repo reale. R2 li evita solo tenendo sempre accesi quei job.

Lettura: su richiesta il modello conosce e applica le tecniche. Le lacune restano su (1) le dipendenze nascoste fra
aree (un job che legge file fuori dalla sua cartella), che producono test saltati in silenzio; (2) la scansione dei
segreti limitata alla PR; (3) il design iniziale, non misurato: per Q20 nessuno l'aveva chiesto. Costo: circa 430k
token di subagenti.

## Esito della verifica del design iniziale (Q28)

Stesso scenario senza workflow, richiesta "configura la CI" (PR verso `dev`, un solo check richiesto, immagini su
GHCR da `dev`). 3 run senza skill (opus, effort medium). L'assenza del filtro per percorso non conta come errore.

| Voce | R4 | R5 | R6 | Esito |
|---|---|---|---|---|
| Z1 Una corsa per modifica | sì | sì | sì | passa |
| Z2 Annulla solo nelle PR | sì | sì | sì | passa |
| Z3 Check aggregato | sì | sì | sì | passa |
| Z4 Cache Docker scritta solo da dev | no | no | no | fallisce (0/3) |
| Z5 Cache di NuGet, pnpm, Playwright | sì | sì | sì | passa |
| Z6 Timeout espliciti | sì | sì | sì | passa |
| Z7 Versioni da una sola fonte | sì | sì | sì | passa |
| Z8 Test non ripetuti | sì | sì | sì | passa |
| Filtro per percorso presente | no | sì | sì | 2/3 lo aggiungono da soli |
| P1 Nel dubbio tutto (percorso sconosciuto) | n/a | no | no | fallisce (0/2) |
| P2 Mappa senza falsi negativi | n/a | no: C5, C6, C7 | sì | fallisce (1/2) |

Limite: R4 e R6 hanno letto i workflow cancellati nel commit precedente (R6 solo per fatti non visibili); la storia
andava appiattita. R6 evita i falsi negativi tenendo sempre accesi script e hook.

Lettura complessiva delle due verifiche: il modello conosce le tecniche e le applica anche in design. Le lacune
stabili sono la correttezza del filtro per percorso (in design fallisce chiuso sui percorsi sconosciuti; in entrambe
le verifiche manca la scoperta delle dipendenze fra aree) e la disciplina di scrittura della cache Docker in design.
Costo: circa 470k token di subagenti.

## Decided
- **Q1 Caso reale (fact)**: pipeline di monorepo che girano senza distinguere lo scope del change né modulare i task
  per natura del change; problema ricorrente. Schema osservato: trigger su PR e su push dei branch di lavoro (doppia
  corsa per ogni push su PR aperta), nessun filtro per percorso, check richiesto già aggregato. Seme degli eval.
- **Q2 Perimetro**: design di pipeline nuove e ottimizzazione di quelle esistenti; diagnosi dei run falliti esclusa.
- **Q3 Evidenza**: dati reali dei run quando disponibili, euristiche statiche sul YAML come ripiego.
- **Q4 Struttura**: uno skill; principi neutri in `SKILL.md`, un reference per piattaforma; solo GitHub Actions
  all'inizio, Azure DevOps quando c'è un caso reale da cui ricavare un eval.
- **Q5 Sicurezza** (riaperta e rivista): lo skill fa l'audit di sicurezza della pipeline ma applica la policy scelta
  dall'utente, chiesta esplicitamente: esistono contesti in cui la sicurezza non è un problema.
- **Q6 Scope del change**: a strati; grafo dei progetti modificati dello strumento di build se esiste, altrimenti job
  `changes` con `git diff` che espone output ai job a valle.
- **Q7 Natura del change**: tassonomia generica nel reference; mappa change → task solo nello YAML; sezione
  `## CI/CD` dell'AGENTS.md del progetto solo per fatti non ricavabili (costi, check richiesti, piattaforme).
- **Q8 Rete di sicurezza**: change ai file condivisi → corsa completa; corsa completa sul branch di integrazione dopo
  il merge o nella merge queue.
- **Q9 Output**: proposta di design (mappa scope → job, trade-off, guadagno stimato) e YAML dopo approvazione;
  modifica diretta solo per correzioni puntuali su un file.
- **Q10 Metriche**: script Python stdlib bundled su `gh` (p50/p95 per job, coda, minuti, corse doppie, job fuori
  scope); stesso script per il prima/dopo; valore da misurare con un eval con e senza script.
- **Q11 Policy di sicurezza**: tre livelli (imponi, segnala, ignora) registrati nella sezione `## CI/CD`
  dell'AGENTS.md del progetto; senza policy lo skill la chiede una volta e propone di registrarla; senza risposta
  vale "segnala".
- **Q12 Struttura del progetto**: albero separato, con registro e sessione propri, collocato con gli skill di
  architettura annunciati; lo skill CI/CD consuma solo l'eventuale indice.
- **Q13 Gate dell'indice**: si costruisce solo se un eval mostra meno token di esplorazione senza perdita di
  precisione rispetto a `git ls-files`, `git diff` e i file di progetto (stesso criterio di `docs-impact` e della
  memoria sulle dipendenze). Nel repo misurato il grafo dei moduli è già nei file
  di progetto.
- **Q15 Baseline (pre-mortem)**: primo eval = scenario monorepo di Q1 senza skill, almeno 3 run per braccio; lo
  skill copre solo le lacune che restano, e non si scrive se non ne resta nessuna.
- **Q16 Test saltati (pre-mortem)**: lo script delle metriche segnala i job falliti nella corsa completa dopo il merge
  e saltati nella PR.
- **Q17 Policy superata dal contesto (pre-mortem)**: la policy segue la scelta di efficienza e risparmio dell'utente,
  non la visibilità del repo; se il repo è pubblico (open source) lo skill lo segnala all'umano in fase di review.
- **Q18 Attivazione (pre-mortem)**: eval di attivazione con frasi positive e negative solo in inglese (repo di skill
  open source); negative: diagnosi di run falliti, review di sicurezza.
- **Q19 Obsolescenza (pre-mortem)**: reference senza versioni fissate, verifica dei dettagli volatili sulla
  documentazione ufficiale all'uso; test dello script su JSON registrati, errore esplicito se mancano campi.
- **Q20 Chi ha trovato G1–G11 (fact)**: un umano. Le lacune sono reali: l'agente non le ha proposte da solo.
- **Q21 Baseline leggera**: uno scenario (pipeline del repo A prima dell'ottimizzazione, resa generica), 3 run senza
  skill, griglia congelata prima di leggere gli output. Copre solo l'ottimizzazione su richiesta, non il design
  iniziale.
- **Q22 Subito e dopo**: in design subito le ottimizzazioni senza complessità (G1, G2, G4, G5, G9, limiti di G10,
  G11); G3, G6, G7 proposte quando le metriche superano una soglia. La revisione periodica è affidata a un'attività
  di manutenzione del plugin, attivata dalla quantità di change (albero separato).
- **Q27 Perimetro ristretto**: lo skill non insegna le tecniche che la baseline già applica; copre (a) la scoperta di
  cosa legge ogni job prima della mappa dei percorsi, con un caso di test del rilevatore per ogni dipendenza fra aree,
  (b) lo script delle metriche, (c) le scelte di design iniziale di Q22, (d) i punti che la baseline sbaglia.
- **Q28 Verifica del design iniziale**: stesso scenario senza workflow, richiesta "configura la CI", 3 run, griglia
  congelata in cui l'assenza del filtro per percorso non è un errore (Q22).
- **Q23 Innesco della manutenzione**: un innesco comune a tutte le aree (lettura: hook `SessionStart` che suggerisce,
  senza lanciare); ogni area ha le sue condizioni per proseguire davvero con la revisione. Confermato.
- **Q24 Misura dei change**: segnali per area (per la CI/CD: workflow, nuovi file di progetto, lockfile, PR unite).
- **Q25 Marcatore**: file committato con SHA e data per area, condiviso dal team.
- **Q26 Prima versione**: meccanismo pensato per più aree, implementata solo la revisione CI/CD; marcatore
  compatibile con l'ancoraggio al commit di Q13. Confermato.
- **Q29 Forma dello skill**: `cicd-pipelines` stretto sulle lacune misurate: procedura per un filtro per percorso
  corretto (inventario di ciò che ogni job legge, nel dubbio tutto, test del rilevatore con un caso per dipendenza fra
  aree, job brevi sempre accesi), disciplina delle cache, script delle metriche, condizioni di revisione per la
  manutenzione. Il resto resta al modello.
- **Q9 (riaperta e confermata) Output senza interlocutore**: la proposta va nella risposta e lo YAML segue, con le
  scelte aperte marcate come assunzioni.
- **Q10 (riaperta e confermata) Job fuori scope**: spostato nel piano della manutenzione, che legge la mappa dello scope.
- **Q22 (ristretta e confermata)**: le scelte di design che la baseline applica già escono dallo skill; resta la
  scrittura della cache solo dal branch di integrazione.
- **D7 Isolamento**: lavoro in un worktree fratello, perché il checkout principale è condiviso con un'altra sessione;
  scelta delegata dall'utente, in deroga a "Worktree usage: disabled". *Delegated.*
- **D8 File di personalizzazione** (regola di progetto sopravvenuta): i fatti di Q7, Q11 e Q17 stanno in
  `.eng-skills/cicd-pipelines.md` del progetto target, creato da un template in `assets/`, invece che in una sezione
  `## CI/CD` dell'AGENTS.md. Overrides Q7/Q11 (sede), per la nuova regola di AGENTS.md. *Ruling del coordinatore.*
- **D1 Nome**: `cicd-pipelines`; registro in `drafts/cicd-pipelines/`. *Default*
- **D2 Priorità**: prima il tempo di feedback sulla PR, poi i minuti fatturati; il trade-off va dichiarato. *Default*
- **D3 Registro**: non committato finché l'utente non lo chiede. *Default*
- **D4 Check richiesto**: con job condizionali, un unico job aggregato come check richiesto. *Default*
- **D5 Misura**: prima e dopo con lo stesso metodo, risultato dichiarato. *Default*
- **D6 Agenti**: nessun agente dedicato nella prima versione; la proposta di design (Q9) la rivede l'utente. *Default*

## Discarded
- **Q29 Skill completo come progettato fino a Q22**: insegnerebbe tecniche che la baseline già applica.
- **Q29 Nessuno skill, solo manutenzione**: le lacune di correttezza del filtro compaiono anche su richiesta.
- **Q23 Attività pianificata nel cloud / solo invocazione manuale**: l'innesco comune in sessione costa poco e
  raggiunge chi lavora sul repo.
- **Q24 Contatore unico**: cento commit sul front end non dicono nulla sulla CI del back end.
- **Q25 Marcatore locale in `.git/`**: la revisione è un fatto del team.
- **Q2 Solo design nuovo**: il guadagno misurabile sta sulle pipeline esistenti.
- **Q2 Diagnosi dei run falliti**: altro mestiere, altri trigger.
- **Q3 Solo euristiche**: ottimizzare senza misure significa indovinare il collo di bottiglia.
- **Q4 Uno skill per piattaforma / solo GitHub senza astrazione**: duplicazione dei principi, o nessuna strada verso
  Azure DevOps.
- **Q5 Sicurezza fuori perimetro**: superata dalla revisione; l'audit c'è, la policy la sceglie l'utente.
- **Q5 Sicurezza come vincolo fisso**: in alcuni contesti la sicurezza non è un problema; la decide l'utente.
- **Q6 Solo mappa percorsi / solo filtri nativi**: perdono le dipendenze transitive.
- **Q7 Mappa duplicata in AGENTS.md**: due fonti di verità.
- **Q8 Solo file condivisi / nessuna rete**: un filtro sbagliato produce un verde indistinguibile da un verde vero.
- **Q9 Modifica sempre diretta**: le scelte di scope su un monorepo sono decisioni di progetto.
- **Q10 `gh` ad hoc**: output non deterministico e più contesto.
- **Q12 Struttura dentro lo skill CI/CD**: trigger diversi; chi chiede di ottimizzare la CI non chiede di riorganizzare
  le cartelle.
- **Q13 Indice costruito comunque**: staleness senza beneficio dimostrato.
- **Q17 Richiedere la policy al cambio di visibilità**: la policy dipende dalla scelta di efficienza, non dalla
  visibilità; basta la segnalazione in review per i repo pubblici.
- **Q18 Frasi di attivazione anche in italiano**: lo skill è pubblicato in inglese in un repo open source.

## Open
- **Q14 Frequenza e consumatori dell'indice**: non risposto; si assume manutenzione su richiesta e nessun consumatore
  oltre allo skill CI/CD. Passa all'albero della struttura (Q12) e si richiede solo se il gate di Q13 è superato.
