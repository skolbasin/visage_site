#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

LOCK_FILE="/tmp/visage-deploy.lock"
exec 9>"$LOCK_FILE"
if ! flock -n 9; then
  echo "ERROR: another deployment is already running" >&2
  exit 1
fi

# git pull заменяет этот файл. Bash дочитывает его с прежнего смещения
# и выполняет смесь старой и новой версии. Поэтому обновляем код и
# запускаем уже новый скрипт с начала.
if [[ "${1:-}" != "--run" ]]; then
  git fetch --prune origin master
  git pull --ff-only origin master
  exec "$0" --run
fi

LOG_DIR="$ROOT_DIR/backups/deploy"
mkdir -p "$LOG_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG_FILE="$LOG_DIR/deploy-$STAMP.log"
exec > >(tee -a "$LOG_FILE") 2>&1

cleanup() {
  if [[ "${ROLLBACK_NEEDED:-0}" != "1" ]]; then
    return
  fi
  echo "Rolling back containers to pre-deploy images..."
  echo "Database is not restored. Dump: ${BACKUP_FILE:-unknown}"
  docker tag visage_site-backend:predeploy-$STAMP visage_site-backend:latest >/dev/null 2>&1 || true
  docker tag visage_site-frontend:predeploy-$STAMP visage_site-frontend:latest >/dev/null 2>&1 || true
  docker compose up -d --no-build --force-recreate --no-deps backend frontend nginx || true
}
trap cleanup EXIT
trap 'exit 1' INT TERM

command -v docker >/dev/null
command -v flock >/dev/null

https_code() {
  local code
  code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 5 \
    --resolve anastasia-romancha.ru:443:127.0.0.1 \
    "$1" 2>/dev/null || true)"
  if [[ -z "$code" ]]; then
    echo "000"
    return
  fi
  echo "$code"
}

wait_for_postgres() {
  local attempt
  docker compose up -d postgres
  for attempt in $(seq 1 30); do
    if docker compose exec -T postgres pg_isready -U "$(docker compose exec -T postgres printenv POSTGRES_USER)" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  echo "ERROR: postgres is not ready" >&2
  return 1
}

wait_for_https() {
  local attempt home_code api_code
  for attempt in $(seq 1 30); do
    home_code="$(https_code https://anastasia-romancha.ru/)"
    api_code="$(https_code https://anastasia-romancha.ru/api/v1/openapi.json)"
    if docker compose exec -T backend python -c 'import urllib.request; urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2).read()' >/dev/null 2>&1 \
       && [[ "$home_code" == "200" ]] \
       && [[ "$api_code" == "200" ]]; then
      echo "health ok on attempt $attempt"
      return 0
    fi
    echo "health attempt $attempt: home=$home_code api=$api_code"
    sleep 2
  done
  return 1
}

echo "Deployment started: $STAMP"
TARGET_COMMIT="$(git rev-parse --short HEAD)"
echo "Target commit: $TARGET_COMMIT"

if [[ ! -f .env ]]; then
  echo "ERROR: .env is missing" >&2
  exit 1
fi

BACKEND_IMAGE="$(docker compose images -q backend 2>/dev/null || true)"
FRONTEND_IMAGE="$(docker compose images -q frontend 2>/dev/null || true)"

if [[ -n "$BACKEND_IMAGE" ]]; then
  docker tag "$BACKEND_IMAGE" "visage_site-backend:predeploy-$STAMP"
fi
if [[ -n "$FRONTEND_IMAGE" ]]; then
  docker tag "$FRONTEND_IMAGE" "visage_site-frontend:predeploy-$STAMP"
fi

mkdir -p backups
BACKUP_FILE="backups/pre-deploy-$STAMP.dump"
echo "Creating database backup: $BACKUP_FILE"
docker exec makeup_postgres pg_dump \
  -U "$(docker exec makeup_postgres printenv POSTGRES_USER)" \
  -d "$(docker exec makeup_postgres printenv POSTGRES_DB)" \
  -Fc --no-owner --no-acl > "$BACKUP_FILE"

if [[ ! -s "$BACKUP_FILE" ]]; then
  echo "ERROR: database backup is empty" >&2
  exit 1
fi

echo "Building backend and frontend..."
docker compose build --pull backend frontend

echo "Checking nginx config before replacing the application..."
# Отдельный контейнер монтирует файл заново. Уже запущенный nginx
# держит прежний inode и не видит файл после git pull.
if ! docker run --rm \
  -v "$ROOT_DIR/nginx/nginx.conf:/etc/nginx/nginx.conf:ro" \
  -v "$ROOT_DIR/nginx/ssl:/etc/nginx/ssl:ro" \
  nginx:alpine nginx -t; then
  echo "ERROR: nginx config test failed; application containers were not replaced" >&2
  exit 1
fi

echo "Migrating database while old application remains available..."
wait_for_postgres
docker compose run --rm --no-deps backend alembic upgrade head

ROLLBACK_NEEDED=1

echo "Replacing backend and frontend containers..."
docker compose up -d --no-deps --remove-orphans backend frontend

echo "Recreating nginx so the updated config is actually mounted..."
docker compose up -d --force-recreate --no-deps nginx

echo "Waiting for application health..."
if ! wait_for_https; then
  echo "ERROR: application health check failed" >&2
  docker compose ps
  docker compose logs --tail=100 backend frontend nginx || true
  exit 1
fi

ROLLBACK_NEEDED=0
trap - EXIT

echo "Deployment completed: $TARGET_COMMIT"
echo "Log: $LOG_FILE"
