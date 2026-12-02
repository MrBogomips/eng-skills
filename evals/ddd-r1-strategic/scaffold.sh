#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p 'docs'
cat > 'docs/glossario.md' <<'X'
# Glossario

| Termine | Definizione | Note |
|---|---|---|
| Paziente | L'animale in cura | In fatturazione si usa "Cliente" per il proprietario |
| Proprietario | Persona responsabile dell'animale | Un animale può avere più proprietari |
| Cliente | Chi paga la fattura | Di solito il proprietario, a volte l'assicurazione |
| Visita | Per l'accettazione: un appuntamento prenotato. Per il veterinario: l'atto clinico con anamnesi e diagnosi | Il termine è ambiguo, segnalato dai veterinari |
| Prestazione | Voce del listino addebitabile (visita, esame, intervento) | |
| Prescrizione | Indicazione di un farmaco con posologia, firmata dal veterinario | |
| Dispensazione | Consegna di un farmaco dalla farmacia di clinica | Scala lo stock |
| Prodotto | Per la farmacia: un farmaco con AIC. Per la fatturazione: qualunque voce vendibile, inclusi accessori | |
| Richiamo | Dose successiva di un vaccino con scadenza | |
| Piano terapeutico | Insieme di prescrizioni e controlli per una patologia | |
| Referto | Risultato di un esame di laboratorio | Arriva dal laboratorio esterno |
| Dimissione | Chiusura dell'episodio di cura in clinica | Fa scattare la fattura |
X
mkdir -p 'docs'
cat > 'docs/prd.md' <<'X'
# PRD — VetNet, piattaforma per una rete di cliniche veterinarie

## Contesto
VetNet gestisce una rete di 40 cliniche veterinarie di proprietà di un unico gruppo. Oggi ogni clinica usa
un gestionale diverso; il gruppo vuole una piattaforma unica. Il vantaggio competitivo dichiarato dal gruppo
è la **continuità di cura**: un animale può essere visitato in qualunque clinica della rete e il veterinario
ha subito la storia clinica completa, i piani terapeutici in corso e i richiami vaccinali.

## Utenti
- Proprietari degli animali (app e sito)
- Veterinari e infermieri
- Personale di accettazione
- Farmacisti di clinica
- Amministrazione del gruppo

## Requisiti funzionali
1. **Prenotazioni**: il proprietario prenota una visita online scegliendo clinica, tipo di visita e slot.
   L'accettazione può spostare o annullare. Le cliniche definiscono turni e ambulatori.
2. **Cartella clinica**: ogni visita produce anamnesi, esame obiettivo, diagnosi (codificate), trattamenti.
   La cartella segue l'animale in tutte le cliniche. Le correzioni non cancellano: si aggiunge un'annotazione.
3. **Piani terapeutici e prescrizioni**: il veterinario prescrive farmaci con posologia; il sistema controlla
   interazioni con le terapie in corso e allergie note. Una prescrizione emessa non si modifica: si revoca e
   se ne emette un'altra.
4. **Farmacia di clinica**: ogni clinica ha uno stock di farmaci con lotti e scadenze. La dispensazione scala
   lo stock. I farmaci stupefacenti richiedono un registro di carico/scarico con firma del veterinario.
5. **Vaccinazioni e richiami**: il sistema calcola le scadenze dei richiami e notifica i proprietari.
6. **Fatturazione e pagamenti**: ogni visita e dispensazione genera righe addebitabili; la fattura si emette
   alla dimissione. Pagamenti con POS e online tramite un PSP esterno. Fatturazione elettronica verso SdI.
7. **Assicurazioni**: alcuni animali sono assicurati con compagnie esterne; la clinica invia la richiesta di
   rimborso con il dettaglio delle prestazioni. Ogni compagnia ha un proprio formato e API.
8. **Laboratorio**: gli esami del sangue sono svolti da un laboratorio esterno che restituisce i referti
   via API in un suo formato; i referti entrano nella cartella clinica.
9. **Anagrafiche**: proprietari, animali (specie, razza, microchip), personale, cliniche.
10. **Accesso**: login per proprietari e personale, ruoli per clinica.
11. **Reportistica di gruppo**: fatturato per clinica, consumo farmaci, aderenza ai richiami.

## Vincoli
- Team di 8 sviluppatori .NET; nessuna esperienza di microservizi in produzione.
- Primo rilascio in 9 mesi con prenotazioni, cartella clinica, prescrizioni e farmacia.
- Dati sanitari: audit di ogni accesso alla cartella clinica.
X
git add -A
git -c user.name=t -c user.email=t@t commit -qm fixture
