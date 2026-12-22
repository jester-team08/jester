#!/bin/bash
# Deploy a git ref (default origin/develop) to staging. Needs ssh access to the EC2 host.
#   STAGING_HOST=3.120.10.20 STAGING_KEY=~/.ssh/jester-staging.pem deploy/deploy.sh [ref]
# The server keeps only ~/jester/.env between deploys; the code is replaced from `git archive`,
# so the server needs no GitHub access.
set -euo pipefail

REF="${1:-origin/develop}"
HOST="${STAGING_HOST:?set STAGING_HOST (Elastic IP or hostname)}"
KEY="${STAGING_KEY:-$HOME/.ssh/jester-staging.pem}"
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new "ubuntu@$HOST")

git fetch --quiet origin
COMMIT=$(git rev-parse --short "$REF")
echo "Deploying $REF ($COMMIT) to $HOST"

git archive --format=tar "$REF" | "${SSH[@]}" "set -e
  cd ~/jester
  test -f .env || { echo 'Missing ~/jester/.env (see deploy/.env.staging.example)'; exit 1; }
  find . -mindepth 1 -maxdepth 1 ! -name .env -exec rm -rf {} +
  tar -x
  echo $COMMIT > REVISION
  docker compose -f deploy/docker-compose.staging.yml --env-file .env up -d --build --remove-orphans
  # Migrations run once, in the api container's start command (backend/Dockerfile CMD).
  # Running them here as well raced with that start and crashed the api once per deploy.
  docker image prune -f >/dev/null
  docker compose -f deploy/docker-compose.staging.yml --env-file .env ps --format '{{.Name}} {{.Status}}'"

echo "Done: $COMMIT is on staging"
