#!/usr/bin/env bash
# Usage: deploy.sh staging|production
set -euo pipefail
export ENVIRONMENT="$1"
export DOCKER_HOST="ssh://deploy@${ENVIRONMENT}.museum.example.com"
docker compose -f "$(dirname "$0")/compose.yaml" up -d --build
