#!/bin/sh
set -e
echo "Applying database migrations..."
alembic upgrade head
echo "Starting API..."
# Без --reload: в контейнер смонтированы логи и загрузки, и каждое их
# изменение перезапускало процесс посреди запроса.
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --forwarded-allow-ips="*"
