# 0003 Invio email SMTP diretto nel modulo Notifications

Stato: Accettata (2026-06-11)

## Contesto
Notifications non ha regole di dominio: riceve un evento, compone un testo e lo invia per email. Una porta
`IEmailSender` con un solo adapter SMTP aggiungerebbe un'astrazione senza una seconda implementazione
prevista.

## Decisione
1. Gli handler del modulo Notifications usano MailKit e il server SMTP configurato direttamente, senza una
   porta applicativa.
2. La deroga vale solo per l'invio SMTP nel modulo Notifications. Gli altri moduli e gli altri sistemi
   esterni passano da una porta.

## Conseguenze
Negative accettate: i test degli handler di Notifications richiedono un server SMTP di prova.

## Quando rivederla
Se si aggiunge un secondo canale (SMS, push) o un secondo fornitore email.
