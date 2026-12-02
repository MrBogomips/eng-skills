# AGENTS.md

Monorepo: `apps/` (Shop), `services/routing` (Routing), `packages/` (shared). Build with `make`.

- Shop API: `dotnet test apps/shop-api`.
- Routing: `go test ./...` in `services/routing`.
- Front end: `pnpm -C apps/shop-web test`.
