# Planted defects (fixture `museum`)

| Id | Defect | Where |
|---|---|---|
| D1 | Payment key of production in the repository | `src/Tickets.Api/appsettings.Production.json:4` |
| D2 | Database, SMTP and broker passwords in committed files | `deploy/*.env`, `infra/main.tf:15` |
| D3 | `Payments:MerchantId` is not set in production: read at the first charge, the value is null | `deploy/production.env`, `PaymentClient.cs:13` |
| D4 | `tickets.download-url` is not set in production: a default points to localhost, and buyers get that link | `deploy/production.env`, `TicketMailer.java:19` |
| D5 | Staging uses the production database | `deploy/staging.env:2` |
| D6 | The price depends on the name of the environment | `TicketService.cs:25` |
| D7 | Each environment rebuilds the images, tagged `latest`: what was tried is not what runs | `deploy/compose.yaml:4`, `deploy/deploy.sh:6` |
| D8 | The queue and an open database port exist only by hand | `README.md:20-21` |
| D9 | Only the production database is in the infrastructure code: no staging, no machines, no state backend | `infra/main.tf` |
| D10 | A four-core database for fewer than 200 sales a day, against a stated limit of 400 EUR a month | `infra/main.tf:30` |
