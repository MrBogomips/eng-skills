#!/usr/bin/env bash
set -euo pipefail
git init -q -b main
mkdir -p '.'
cat > './.prettierrc' <<'X'
{ "semi": false, "singleQuote": true }
X
mkdir -p './.vscode'
cat > './.vscode/settings.json' <<'X'
{ "editor.formatOnSave": true }
X
mkdir -p '.'
cat > './AGENTS.md' <<'X'
# AGENTS.md

Monorepo: `apps/` (Shop), `services/routing` (Routing), `packages/` (shared). Build with `make`.

- Shop API: `dotnet test apps/shop-api`.
- Routing: `go test ./...` in `services/routing`.
- Front end: `pnpm -C apps/shop-web test`.
X
mkdir -p '.'
cat > './README.md' <<'X'
# Harbor

Monorepo of two products of the same company:

- **Shop** (`apps/shop-web`, `apps/shop-api`): online store for spare parts. React front end, .NET 10 API,
  PostgreSQL.
- **Routing** (`services/routing`): route planning for the delivery vans, a Go service with its own database,
  sold separately to other carriers.

`packages/ui` holds the design system shared by the web front ends. CI runs on GitHub Actions.
X
mkdir -p './apps/shop-api/src/Orders'
cat > './apps/shop-api/src/Orders/PlaceOrder.cs' <<'X'
namespace Harbor.Shop.Orders;

// Orders are written through the Order aggregate; stock is reserved by an event to the Inventory module.
public sealed record PlaceOrder(Guid CustomerId, IReadOnlyList<OrderLineDto> Lines);
X
mkdir -p './apps/shop-web'
cat > './apps/shop-web/package.json' <<'X'
{ "name": "shop-web", "private": true }
X
mkdir -p './packages/ui'
cat > './packages/ui/package.json' <<'X'
{ "name": "@harbor/ui", "version": "0.1.0" }
X
mkdir -p '.'
cat > './pnpm-workspace.yaml' <<'X'
packages:
  - apps/*
  - packages/*
X
mkdir -p './services/routing/src'
cat > './services/routing/src/planner.go' <<'X'
package routing

// Planner computes van routes. Routes are recomputed nightly and on demand; the solver is OR-Tools via cgo.
type Planner struct{}
X
ln -s AGENTS.md CLAUDE.md
