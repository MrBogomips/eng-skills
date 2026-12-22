# Museum tickets

Sells timed tickets for a city museum.

- `src/Tickets.Api` (.NET 10): sells tickets, charges the card through the payment provider, publishes `ticket.sold`.
- `mailer` (Java 21, Spring Boot): consumes `ticket.sold` and e-mails the ticket as a PDF.

## Facts

- About 60 000 tickets a year. Most sales come in the ten days before an exhibition opens, up to 40 a minute; on an
  ordinary day there are fewer than 200.
- Four developers. One of them looks after operations, part time. Nobody is on call at night.
- Buyers' names and e-mail addresses must stay in the European Union.
- The museum pays the running costs and accepts up to 400 EUR a month in all.
- The team has used Azure before, and nobody has run Kubernetes.

## Environments

- Staging and production run on virtual machines. `deploy/deploy.sh <environment>` builds and starts everything.
- The queue `tickets-mail` was created by hand in the broker's console, in both environments.
- In March we opened port 5432 of the production database from the portal, to run a report. It is still open.
