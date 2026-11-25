#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
case "$(uname -m)" in
  arm64|aarch64) export DOCKER_DEFAULT_PLATFORM=linux/arm64 ;;
  x86_64|amd64) export DOCKER_DEFAULT_PLATFORM=linux/amd64 ;;
  *) echo "UNSUPPORTED_HOST_ARCHITECTURE" >&2; exit 2 ;;
esac

mode="${1:-start}"
if [[ "$mode" == start ]]; then
  docker compose --profile real-ai build ai-service
  docker compose --profile real-ai up -d --no-build --pull never ai-service
elif [[ "$mode" != status ]]; then
  echo "Usage: ./scripts/ai-service-e2.sh [start|status]" >&2
  exit 2
fi

container="$(docker compose --profile real-ai ps -q ai-service)"
if [[ -z "$container" ]]; then
  echo "E2_AI_SERVICE_NOT_RUNNING" >&2
  exit 3
fi
for _ in {1..30}; do
  health="$(docker inspect --format '{{.State.Health.Status}}' "$container")"
  if [[ "$health" == healthy ]]; then
    echo "E2_AI_SERVICE_READY http://ai-service:8001 (Compose internal network)"
    exit 0
  fi
  if [[ "$health" == unhealthy ]]; then
    echo "E2_AI_SERVICE_UNHEALTHY" >&2
    exit 4
  fi
  sleep 2
done
echo "E2_AI_SERVICE_START_TIMEOUT" >&2
exit 4
