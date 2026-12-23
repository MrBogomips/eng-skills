#!/bin/sh
set -eu
curl -fsS -X POST -H "Authorization: Bearer $DEPLOY_TOKEN" --data-binary @dist/loans.js https://deploy.shelf.example/release
