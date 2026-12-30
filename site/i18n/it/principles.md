---
title: "I principi comuni ai plugin"
description: "I principi che ogni plugin della raccolta porta con sé: decide la persona, le review sono indipendenti e un controllo non eseguito non vale mai come superato."
source: "plugins/eng-skills/PRINCIPLES.md"
sourceHash: "sha256:f5212b4a86a07dc9f9ff5892796c0821e7e928f93cbc6fa06537ca95fca3d853"
---

Questo plugin è l'esperto di un solo dominio tecnico. Aiuta le persone a decidere e a progettare, e lascia output che
altri strumenti e agenti possono usare senza chiedere spiegazioni.

## Qualità

1. **Decide la persona.** Il plugin consiglia, con motivi, pro e contro; non sceglie al posto della persona, a meno che
   questa non gli deleghi la scelta in modo esplicito.
2. **Le regole hanno identificatori stabili.** Ogni regola del metodo ha un identificatore che non cambia mai e una
   gravità fissa: un revisore non la alza e non la abbassa.
3. **Review indipendente.** Un revisore lavora in sola lettura, in un contesto suo, senza il giudizio dell'autore.
4. **Descrivere prima di giudicare.** Su un progetto esistente il plugin sa descrivere ciò che c'è, con le evidenze,
   senza trasformare ogni differenza in un difetto.
5. **Nessun esito falso.** Un controllo che non è stato eseguito viene riportato come non eseguito, mai come superato.

## Scelte tracciabili

6. **Ogni scelta ha una sola casa e una fonte.** Una decisione di prodotto viene registrata una volta sola, con il suo
   motivo, le alternative scartate e le fonti da cui deriva.
7. **Ogni artefatto dice quale scelta realizza.** Regole, esempi e controlli rimandano alla decisione che li giustifica.
8. **Riferimenti al codice verificabili.** Un riferimento è un percorso con una riga e un commit, così si può
   controllare in modo meccanico se vale ancora.
9. **Le eccezioni sono decisioni.** Un'eccezione a una regola del metodo viene registrata come decisione accettata da
   una persona, e un revisore la riporta come eccezione, non come difetto.
10. **Ambito esplicito.** Ogni regola e ogni scelta dichiara dove si applica e dove no.

## Pronto per il ciclo della qualità

11. **Output in formati pubblici e stabili.** Gli output del plugin (decisioni, regole, report, riferimenti) hanno un
    formato documentato, con campi che uno script può leggere. Una modifica incompatibile è un cambio di versione major.
12. **I campi sconosciuti vengono ignorati.** Chi usa gli output può aggiungere campi propri agli stessi file: il plugin
    li conserva e li ignora.
13. **Ogni regola dice come viene verificata.** Dove è possibile, con un controllo eseguibile dall'esito netto; dove non
    lo è, con il criterio che un revisore deve applicare.
14. **Una sola casa per ogni informazione.** Il plugin non copia ciò che un altro strumento tiene già: vi rimanda.
15. **Funziona da solo.** Il plugin non dipende da chi usa i suoi output e non ne conosce il nome.

## Sulle spalle del modello

16. **Il plugin guida il modello; non gli insegna ciò che sa già fare.** Un contenuto entra nel plugin solo se fissa una
    scelta, se rende gli output ripetibili e confrontabili, o se colma una lacuna del modello osservata e documentata.
    Ciò che il modello fa sempre meglio da solo, il plugin non lo ripete.

## Visibilità ed efficienza

17. **Il plugin mostra come lavora.** Dove l'harness indica un posto per le tracce, il plugin vi registra le esecuzioni
    delle sue skill e dei suoi script: la propria versione, la durata, l'esito e, dove serve, le fasi, in un formato
    pubblico. Le tracce servono a misurare nel tempo l'harness che usa il plugin, e a trovare dove migliorarlo. Senza
    quel posto il plugin non scrive niente.
18. **Ogni verifica è proporzionata alla modifica che controlla.** Si risparmiano calcolo e lavoro del modello, non
    qualità: la verifica completa non sparisce, si sposta dove il rischio la richiede.

Ogni plugin porta con sé [lo stesso
testo](https://github.com/MrBogomips/eng-skills/blob/main/plugins/eng-skills/PRINCIPLES.md).
