# Harbor

Monorepo of two products of the same company:

- **Shop** (`apps/shop-web`, `apps/shop-api`): online store for spare parts. React front end, .NET 10 API,
  PostgreSQL.
- **Routing** (`services/routing`): route planning for the delivery vans, a Go service with its own database,
  sold separately to other carriers.

`packages/ui` holds the design system shared by the web front ends. CI runs on GitHub Actions.
