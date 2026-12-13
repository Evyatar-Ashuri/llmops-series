#!/usr/bin/env bash
# Reset application data in the local Docker Compose development stack.
#
# Deletes rows, Redis keys, Qdrant points, MinIO objects, and RabbitMQ task
# messages. Keeps schemas, alembic_version, collection configuration, buckets,
# Docker volumes, images, and Ollama models.
#
# Run from backend/: make reset-data

set -eEuo pipefail
shopt -s inherit_errexit

mutations_started=0
data_verified=0
restart_services_display="none"
COMPOSE_PROJECT=""
state_dir=""
inherited_compose_file="${COMPOSE_FILE-}"

die() {
  trap - ERR
  printf 'error: %s\n' "$*" >&2
  if [[ "$data_verified" -eq 1 ]]; then
    printf 'error: application data was verified empty, but restarting services failed.\n' >&2
    printf 'error: start the previously running services manually: %s\n' "$restart_services_display" >&2
  elif [[ "$mutations_started" -eq 1 ]]; then
    printf 'error: stopped application services were not restarted.\n' >&2
    printf 'error: data may be unchanged or only partly cleared. This run did not succeed.\n' >&2
    printf 'error: fix the error and run make reset-data again. The command is safe to repeat.\n' >&2
  fi
  exit 1
}

on_error() {
  local line="$1"
  local status="$2"
  trap - ERR
  if [[ "$status" -eq 0 ]]; then
    status=1
  fi
  printf 'error: reset failed at line %s.\n' "$line" >&2
  if [[ "$data_verified" -eq 1 ]]; then
    printf 'error: application data was verified empty, but a later step failed.\n' >&2
    printf 'error: start the previously running services manually: %s\n' "$restart_services_display" >&2
  elif [[ "$mutations_started" -eq 1 ]]; then
    printf 'error: stopped application services were not restarted.\n' >&2
    printf 'error: data may be unchanged or only partly cleared. This run did not succeed.\n' >&2
    printf 'error: fix the error and run make reset-data again. The command is safe to repeat.\n' >&2
  else
    printf 'error: no application data was changed.\n' >&2
  fi
  exit "$status"
}

trap 'on_error "$LINENO" "$?"' ERR

cleanup_state() {
  if [[ -n "$state_dir" ]]; then
    rm -rf "$state_dir"
  fi
}
trap cleanup_state EXIT

log() {
  printf '==> %s\n' "$*"
}

canon() {
  python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$1"
}

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    die "Required command not found: $1"
  fi
}

assert_safe_name() {
  local value="$1"
  local label="$2"
  case "$value" in
    ""|*[!A-Za-z0-9_.:@-]*)
      die "Unexpected ${label}. Refusing to continue."
      ;;
  esac
}

assert_table_name() {
  local table="$1"
  case "$table" in
    [a-z_][a-z0-9_]*) ;;
    *) die "Unexpected PostgreSQL table name. Refusing to continue." ;;
  esac
}

assert_number() {
  local value="$1"
  local label="$2"
  case "$value" in
    ""|*[!0-9]*) die "Unexpected ${label}. Refusing to continue." ;;
  esac
}

note_project() {
  local project="$1"
  case "$project" in
    "" )
      die "A container is missing its Compose project label."
      ;;
    prod|production|*production*|*[-_]prod|*[-_]prod[-_]*|prod[-_]*)
      die "Refusing a Compose project that looks like production."
      ;;
  esac
  if [[ -z "$COMPOSE_PROJECT" ]]; then
    COMPOSE_PROJECT="$project"
  elif [[ "$COMPOSE_PROJECT" != "$project" ]]; then
    die "Compose containers do not belong to one project."
  fi
}

# ---------------------------------------------------------------------------
# Paths and target rejection
# ---------------------------------------------------------------------------

if [[ "$#" -ne 0 ]]; then
  die "reset-data does not take arguments. From the backend directory run: make reset-data"
fi

require_command docker
require_command python3

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${BACKEND_DIR}/.." && pwd)"
COMPOSE_FILE="${REPO_ROOT}/docker-compose.yml"
ENV_FILE="${REPO_ROOT}/.env"

if [[ "$(basename "$COMPOSE_FILE")" != "docker-compose.yml" ]]; then
  die "Refusing to use a Compose file that is not docker-compose.yml."
fi
if [[ ! -f "$COMPOSE_FILE" ]]; then
  die "Local development Compose file was not found."
fi
case "$COMPOSE_FILE" in
  *production*) die "Refusing a Compose path that looks like production." ;;
esac

if [[ -n "${DOCKER_HOST:-}" ]]; then
  case "$DOCKER_HOST" in
    unix://*) ;;
    *) die "Refusing non-local DOCKER_HOST. This reset only talks to a local Docker engine." ;;
  esac
fi

context_name="$(docker context show)"
case "$context_name" in
  *production*|*prod*)
    die "Refusing a Docker context that looks like production."
    ;;
esac

docker_endpoint="$(docker context inspect --format '{{.Endpoints.docker.Host}}')"
case "$docker_endpoint" in
  ""|unix://*|npipe://*|fd://*) ;;
  *) die "Refusing a non-local Docker context endpoint." ;;
esac

if [[ -n "$inherited_compose_file" && "$(canon "$inherited_compose_file")" != "$(canon "$COMPOSE_FILE")" ]]; then
  die "Refusing to run because COMPOSE_FILE does not point at this repository's docker-compose.yml."
fi

log "Checking the local Docker Compose target"

if ! docker compose version >/dev/null 2>&1; then
  die "Docker Compose is not available."
fi

expected_repo="$(canon "$REPO_ROOT")"
expected_compose="$(canon "$COMPOSE_FILE")"

for needle in \
  'container_name: llmops-series-postgres' \
  'container_name: llmops-series-redis' \
  'container_name: llmops-series-rabbitmq' \
  'container_name: llmops-series-qdrant' \
  'container_name: llmops-series-minio' \
  'container_name: llmops-series-app' \
  'container_name: llmops-series-celery-worker' \
  'container_name: llmops-series-dbgate'
do
  if ! grep -F -q -- "$needle" "$COMPOSE_FILE"; then
    die "Local Compose file is missing ${needle}."
  fi
done

if ! python3 - "$BACKEND_DIR" "$ENV_FILE" <<'PY'
import sys
from pathlib import Path
from urllib.parse import urlparse

backend = Path(sys.argv[1])
env_file = Path(sys.argv[2])
problems = []

def read(path: Path) -> str:
    try:
        return path.read_text()
    except OSError:
        problems.append(f"cannot read {path.name}")
        return ""

config = read(backend / "app/config/config.yaml")
infrastructure = read(backend / "app/core/container/infrastructure.py")
repositories = read(backend / "app/core/container/repositories.py")
celery_app = read(backend / "app/worker/celery_app.py")
ingestion = read(backend / "app/worker/tasks/ingestion_tasks.py")
chat = read(backend / "app/worker/tasks/chat_tasks.py")

host = port = collection = None
in_retriever = False
for line in config.splitlines():
    if line.startswith("retriever:"):
        in_retriever = True
        continue
    if in_retriever:
        if line and not line.startswith(" "):
            break
        if ":" not in line:
            continue
        key, value = line.strip().split(":", 1)
        value = value.strip().strip("\"'")
        if key == "host":
            host = value
        elif key == "port":
            port = value
        elif key == "collection_name":
            collection = value

if (host, port, collection) != ("qdrant", "6333", "document_chunks"):
    problems.append("Qdrant settings in config.yaml are not the local document_chunks collection")
if 'bucket_name="documents"' not in repositories:
    problems.append("MinIO bucket is not documents")
if 'host="redis"' not in infrastructure or "port=6379" not in infrastructure:
    problems.append("Redis client is not redis:6379")
if 'endpoint="minio:9000"' not in infrastructure:
    problems.append("MinIO client is not minio:9000")
if "app.worker.tasks.chat_tasks" not in celery_app or "app.worker.tasks.ingestion_tasks" not in celery_app:
    problems.append("Celery task modules changed")
if "queue=" in ingestion or "queue=" in chat:
    problems.append("Celery tasks declare an explicit queue; update the reset script before using it")

def unquote(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
        return value[1:-1]
    return value

def check_target(key: str, value: str) -> None:
    if key == "ENV" and value == "production":
        problems.append("ENV is production")
    elif key == "DATABASE_URL":
        hostname = urlparse(value).hostname
        if hostname != "postgres":
            problems.append("DATABASE_URL does not use the local postgres service")
    elif key == "CELERY_BROKER_URL":
        hostname = urlparse(value).hostname
        if hostname != "rabbitmq":
            problems.append("CELERY_BROKER_URL does not use the local rabbitmq service")
    elif key == "CELERY_RESULT_BACKEND" and value not in {"", "rpc://"}:
        hostname = urlparse(value).hostname
        if hostname not in {None, "", "redis"}:
            problems.append("CELERY_RESULT_BACKEND is not local")
    elif key == "REDIS_HOST" and value not in {"", "redis"}:
        problems.append("REDIS_HOST is not the local redis service")
    elif key == "QDRANT_HOST" and value not in {"", "qdrant"}:
        problems.append("QDRANT_HOST is not the local qdrant service")
    elif key == "MINIO_ENDPOINT" and value not in {"", "minio:9000"}:
        problems.append("MINIO_ENDPOINT is not the local minio service")

if env_file.is_file():
    for raw in env_file.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        check_target(key.strip(), unquote(value.strip()))

if problems:
    print("; ".join(problems), file=sys.stderr)
    sys.exit(1)
PY
then
  die "Refusing to reset because the local configuration does not target this development stack."
fi

lookup_container() {
  local service="$1"
  local name="$2"
  local requirement="$3"
  local cid_var="$4"
  local running_var="$5"
  local ids cid running service_label project_label workdir_label config_label

  ids="$(docker ps -aq --filter "name=^/${name}$")"
  if [[ -z "$ids" ]]; then
    if [[ "$requirement" == "required" ]]; then
      die "Local container ${name} is not available. Start this repository's Compose stack first."
    fi
    printf -v "$cid_var" '%s' ""
    printf -v "$running_var" '%s' "false"
    return 0
  fi
  if [[ "$(printf '%s\n' "$ids" | wc -l | tr -d ' ')" -ne 1 ]]; then
    die "Expected exactly one container named ${name}."
  fi
  cid="$ids"

  service_label="$(docker inspect -f '{{index .Config.Labels "com.docker.compose.service"}}' "$cid")"
  project_label="$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project"}}' "$cid")"
  workdir_label="$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.working_dir"}}' "$cid")"
  config_label="$(docker inspect -f '{{index .Config.Labels "com.docker.compose.project.config_files"}}' "$cid")"
  running="$(docker inspect -f '{{.State.Running}}' "$cid")"

  if [[ "$service_label" != "$service" ]]; then
    die "Container ${name} is not the ${service} service from this Compose file."
  fi
  note_project "$project_label"
  if [[ "$(canon "$workdir_label")" != "$expected_repo" ]]; then
    die "Container ${name} does not belong to this repository."
  fi
  case "$config_label" in
    *","*) die "Container ${name} was created from multiple Compose files." ;;
    *production*) die "Container ${name} was created from a production Compose file." ;;
  esac
  if [[ "$(canon "$config_label")" != "$expected_compose" ]]; then
    die "Container ${name} was not created from the local development Compose file."
  fi
  if [[ "$requirement" == "required" && "$running" != "true" ]]; then
    die "Container ${name} is not running. Start this repository's Compose stack first."
  fi

  printf -v "$cid_var" '%s' "$cid"
  printf -v "$running_var" '%s' "$running"
}

check_container_env() {
  local cid="$1"
  local label="$2"
  if [[ -z "$cid" ]]; then
    return 0
  fi
  docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' "$cid" | python3 -c '
import sys
from urllib.parse import urlparse
problems = []
for raw in sys.stdin:
    line = raw.rstrip("\n")
    if "=" not in line:
        continue
    key, value = line.split("=", 1)
    if key == "ENV" and value == "production":
        problems.append("ENV is production")
    elif key == "DATABASE_URL" and urlparse(value).hostname != "postgres":
        problems.append("DATABASE_URL does not use the local postgres service")
    elif key == "CELERY_BROKER_URL" and urlparse(value).hostname != "rabbitmq":
        problems.append("CELERY_BROKER_URL does not use the local rabbitmq service")
    elif key == "CELERY_RESULT_BACKEND" and value not in {"", "rpc://"}:
        hostname = urlparse(value).hostname
        if hostname not in {None, "", "redis"}:
            problems.append("CELERY_RESULT_BACKEND is not local")
    elif key == "REDIS_HOST" and value not in {"", "redis"}:
        problems.append("REDIS_HOST is not the local redis service")
    elif key == "QDRANT_HOST" and value not in {"", "qdrant"}:
        problems.append("QDRANT_HOST is not the local qdrant service")
    elif key == "MINIO_ENDPOINT" and value not in {"", "minio:9000"}:
        problems.append("MINIO_ENDPOINT is not the local minio service")
if problems:
    print("; ".join(dict.fromkeys(problems)), file=sys.stderr)
    sys.exit(1)
' || die "${label} is configured for an external or production target."
}

lookup_container postgres llmops-series-postgres required POSTGRES_CID POSTGRES_RUNNING
lookup_container redis llmops-series-redis required REDIS_CID REDIS_RUNNING
lookup_container rabbitmq llmops-series-rabbitmq required RABBIT_CID RABBIT_RUNNING
lookup_container qdrant llmops-series-qdrant required QDRANT_CID QDRANT_RUNNING
lookup_container minio llmops-series-minio required MINIO_CID MINIO_RUNNING
lookup_container app llmops-series-app optional APP_CID APP_RUNNING
lookup_container celery_worker llmops-series-celery-worker optional WORKER_CID WORKER_RUNNING
lookup_container dbgate llmops-series-dbgate optional DBGATE_CID DBGATE_RUNNING
lookup_container flower llmops-series-flower optional FLOWER_CID FLOWER_RUNNING
lookup_container frontend llmops-series-frontend optional FRONTEND_CID FRONTEND_RUNNING

if [[ -n "${COMPOSE_PROJECT_NAME:-}" && "$COMPOSE_PROJECT_NAME" != "$COMPOSE_PROJECT" ]]; then
  die "Refusing to run because COMPOSE_PROJECT_NAME does not match the running local project."
fi

check_container_env "$APP_CID" "The app container"
check_container_env "$WORKER_CID" "The celery worker container"
check_container_env "$FLOWER_CID" "The flower container"

restart_names=()
if [[ "$APP_RUNNING" == "true" ]]; then
  restart_names+=(app)
fi
if [[ "$WORKER_RUNNING" == "true" ]]; then
  restart_names+=(celery_worker)
fi
if [[ "$DBGATE_RUNNING" == "true" ]]; then
  restart_names+=(dbgate)
fi
if [[ "${#restart_names[@]}" -gt 0 ]]; then
  restart_services_display="${restart_names[*]}"
fi

# ---------------------------------------------------------------------------
# Confirmation
# ---------------------------------------------------------------------------

if [[ ! -t 0 || ! -t 1 ]]; then
  die "This reset requires an interactive terminal so you can confirm the deletion. No data was changed."
fi

printf '\n'
printf 'This will permanently delete local application data.\n'
printf 'Repository: %s\n' "$REPO_ROOT"
printf 'Compose project: %s\n' "$COMPOSE_PROJECT"
printf '\n'
if [[ "${#restart_names[@]}" -gt 0 ]]; then
  printf 'Services stopped for the reset and started again afterwards: %s\n' "${restart_names[*]}"
else
  printf 'No application writer services are running. Data stores will still be cleared.\n'
fi
printf '\n'
printf 'Data that will be removed:\n'
printf '  - RabbitMQ task messages, including ingestion and chat persistence tasks\n'
printf '  - PostgreSQL rows in user, oauth_accounts, chat_sessions, chat_messages, and documents\n'
printf '  - Redis keys in the local Redis service\n'
printf '  - Qdrant points in collection document_chunks\n'
printf '  - MinIO objects in bucket documents\n'
printf '\n'
printf 'Kept: database schema, alembic_version, Qdrant collection configuration and indexes,\n'
printf 'MinIO buckets, Docker volumes, images, and Ollama models.\n'
printf '\n'
printf "Type 'reset local data' to continue: "
confirmation=""
if ! IFS= read -r confirmation; then
  die "Confirmation was not read. No data was changed."
fi
if [[ "$confirmation" != "reset local data" ]]; then
  die "Reset cancelled. No data was changed."
fi

state_dir="$(mktemp -d "${TMPDIR:-/tmp}/reset-local-data.XXXXXX")"

# ---------------------------------------------------------------------------
# Stop writers and wait until background work has drained
# ---------------------------------------------------------------------------

log "Stopping application services that can write data"
mutations_started=1

stop_ids=()
if [[ "$APP_RUNNING" == "true" ]]; then
  stop_ids+=("$APP_CID")
fi
if [[ "$DBGATE_RUNNING" == "true" ]]; then
  stop_ids+=("$DBGATE_CID")
fi
if [[ "${#stop_ids[@]}" -gt 0 ]]; then
  if ! docker stop -t 30 "${stop_ids[@]}" >/dev/null; then
    die "Failed to stop the API or database UI."
  fi
fi
if [[ "$WORKER_RUNNING" == "true" ]]; then
  log "Waiting for the Celery worker to finish its current task"
  if ! docker stop -t 180 "$WORKER_CID" >/dev/null; then
    die "Failed to stop the Celery worker."
  fi
fi

assert_stopped() {
  local cid="$1"
  local label="$2"
  local running
  if [[ -z "$cid" ]]; then
    return 0
  fi
  running="$(docker inspect -f '{{.State.Running}}' "$cid")"
  if [[ "$running" == "true" ]]; then
    die "${label} is still running."
  fi
}

assert_stopped "$APP_CID" "The API"
assert_stopped "$WORKER_CID" "The Celery worker"
assert_stopped "$DBGATE_CID" "The database UI"

log "Waiting until background tasks have stopped"

psql_exec() {
  docker exec -i -e PGAPPNAME=reset-local-data "$POSTGRES_CID" \
    sh -c 'psql -v ON_ERROR_STOP=1 -X -q --username "$POSTGRES_USER" --dbname "$POSTGRES_DB"'
}

psql_tuples() {
  docker exec -i -e PGAPPNAME=reset-local-data "$POSTGRES_CID" \
    sh -c 'psql -v ON_ERROR_STOP=1 -X -q -At --username "$POSTGRES_USER" --dbname "$POSTGRES_DB"'
}

psql_query() {
  printf '%s\n' "$1" | psql_tuples
}

wait_for_postgres_clients() {
  local attempt=0
  local count
  while [[ "$attempt" -lt 30 ]]; do
    count="$(psql_query "SELECT count(*) FROM pg_stat_activity WHERE datname = current_database() AND pid <> pg_backend_pid() AND backend_type = 'client backend'")"
    count="${count//[[:space:]]/}"
    assert_number "$count" "PostgreSQL client count"
    if [[ "$count" -eq 0 ]]; then
      return 0
    fi
    attempt=$((attempt + 1))
    sleep 1
  done
  return 1
}

if ! wait_for_postgres_clients; then
  die "PostgreSQL still has application clients connected."
fi

redis_client_count() {
  docker exec "$REDIS_CID" redis-cli --raw INFO clients \
    | awk -F: '/^connected_clients:/{gsub(/\r/, "", $2); print $2; exit}'
}

wait_for_redis_clients() {
  local attempt=0
  local count
  while [[ "$attempt" -lt 30 ]]; do
    count="$(redis_client_count)"
    count="${count//[[:space:]]/}"
    assert_number "$count" "Redis client count"
    # The probe connection is the only client when the count is 1.
    if [[ "$count" -eq 1 ]]; then
      return 0
    fi
    attempt=$((attempt + 1))
    sleep 1
  done
  return 1
}

if ! wait_for_redis_clients; then
  die "Redis still has other clients connected."
fi

write_queue_snapshot() {
  local destination="$1"
  if ! docker exec "$RABBIT_CID" rabbitmqctl list_queues --quiet -p / \
      name messages messages_unacknowledged consumers \
      | tr -d '\r' >"$destination"; then
    die "Failed to list RabbitMQ queues."
  fi
}

queue_is_preserved() {
  case "$1" in
    amq.*|celeryev.*) return 0 ;;
    *) return 1 ;;
  esac
}

assert_broker_idle() {
  local snapshot="$state_dir/queues.txt"
  local name messages unacked consumers
  write_queue_snapshot "$snapshot"
  while IFS=$'\t' read -r name messages unacked consumers; do
    [[ -n "$name" ]] || continue
    [[ "$name" == "name" ]] && continue
    assert_safe_name "$name" "RabbitMQ queue name"
    assert_number "$messages" "RabbitMQ message count"
    assert_number "$unacked" "RabbitMQ unacked count"
    assert_number "$consumers" "RabbitMQ consumer count"
    if queue_is_preserved "$name"; then
      continue
    fi
    if [[ "$consumers" -ne 0 || "$unacked" -ne 0 ]]; then
      return 1
    fi
  done <"$snapshot"
  return 0
}

broker_attempt=0
until assert_broker_idle; do
  broker_attempt=$((broker_attempt + 1))
  if [[ "$broker_attempt" -ge 60 ]]; then
    die "RabbitMQ still has task consumers or unacknowledged messages."
  fi
  sleep 1
done

log "Background workers are stopped and task queues have no unacknowledged messages"

# ---------------------------------------------------------------------------
# RabbitMQ
# ---------------------------------------------------------------------------

log "Purging RabbitMQ task queues"

vhosts="$(docker exec "$RABBIT_CID" rabbitmqctl list_vhosts --quiet | tr -d '\r')"
if [[ "$vhosts" != $'name\n/' ]]; then
  die "RabbitMQ has a vhost other than the local application vhost. Refusing to continue."
fi

purged_celery=0
while IFS=$'\t' read -r name messages unacked consumers; do
  [[ -n "$name" ]] || continue
  [[ "$name" == "name" ]] && continue
  assert_safe_name "$name" "RabbitMQ queue name"
  assert_number "$messages" "RabbitMQ message count"
  if queue_is_preserved "$name"; then
    continue
  fi
  if [[ "$name" == "celery" ]]; then
    purged_celery=1
  fi
  if ! docker exec "$RABBIT_CID" rabbitmqctl purge_queue -p / "$name" \
      >"$state_dir/purge.out" 2>&1; then
    if grep -Eiq 'not found|NOT_FOUND' "$state_dir/purge.out"; then
      log "RabbitMQ queue ${name} was already absent"
    else
      die "Failed to purge RabbitMQ queue ${name}."
    fi
  else
    log "Purged RabbitMQ queue ${name} (${messages} ready message(s))"
  fi
done <"$state_dir/queues.txt"

if [[ "$purged_celery" -eq 0 ]]; then
  log "RabbitMQ task queue celery is absent, so there are no queued ingestion or chat tasks"
fi

# ---------------------------------------------------------------------------
# PostgreSQL
# ---------------------------------------------------------------------------

log "Truncating PostgreSQL application tables"

extra_schemas="$(psql_query "SELECT n.nspname FROM pg_namespace n JOIN pg_class c ON c.relnamespace = n.oid WHERE c.relkind = 'r' AND n.nspname NOT IN ('public', 'pg_catalog', 'information_schema') AND n.nspname NOT LIKE 'pg_toast%' AND n.nspname NOT LIKE 'pg_temp_%' GROUP BY n.nspname ORDER BY 1")"
if [[ -n "${extra_schemas//[[:space:]]/}" ]]; then
  die "PostgreSQL has tables outside the public schema. Refusing to continue."
fi

snapshot_schema() {
  local dir="$1"
  mkdir -p "$dir"
  psql_query "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY 1" >"${dir}/tables.txt"
  psql_query "SELECT format('%s|%s|%s|%s|%s', table_name, column_name, data_type, is_nullable, COALESCE(column_default, '')) FROM information_schema.columns WHERE table_schema = 'public' ORDER BY table_name, ordinal_position" >"${dir}/columns.txt"
  psql_query "SELECT indexname FROM pg_indexes WHERE schemaname = 'public' ORDER BY 1" >"${dir}/indexes.txt"
  psql_query "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = 'public' AND c.relkind = 'S' ORDER BY 1" >"${dir}/sequences.txt"
  psql_query "SELECT conrelid::regclass::text || '|' || conname FROM pg_constraint WHERE connamespace = 'public'::regnamespace ORDER BY 1" >"${dir}/constraints.txt"
  psql_query "SELECT version_num FROM alembic_version ORDER BY 1" >"${dir}/alembic.txt"
}

snapshot_schema "$state_dir/schema-before"

if [[ ! -s "$state_dir/schema-before/alembic.txt" ]]; then
  die "alembic_version has no revision. Refusing to reset an unstamped database."
fi

for required_table in user oauth_accounts chat_sessions chat_messages documents; do
  if ! grep -Fxq "$required_table" "$state_dir/schema-before/tables.txt"; then
    die "Required PostgreSQL table ${required_table} is missing."
  fi
done
if ! grep -Fxq "alembic_version" "$state_dir/schema-before/tables.txt"; then
  die "alembic_version is missing."
fi

if ! psql_exec <<'SQL'
BEGIN;
SET LOCAL lock_timeout = '5s';
DO $$
DECLARE
  expected text[] := ARRAY['user', 'oauth_accounts', 'chat_sessions', 'chat_messages', 'documents'];
  missing text;
  others integer;
  stmt text;
BEGIN
  SELECT string_agg(t, ', ' ORDER BY t)
    INTO missing
  FROM unnest(expected) AS t
  WHERE to_regclass(format('public.%I', t)) IS NULL;

  IF missing IS NOT NULL THEN
    RAISE EXCEPTION 'missing application tables: %', missing;
  END IF;

  IF to_regclass('public.alembic_version') IS NULL THEN
    RAISE EXCEPTION 'alembic_version is missing';
  END IF;

  SELECT count(*)
    INTO others
  FROM pg_stat_activity
  WHERE datname = current_database()
    AND pid <> pg_backend_pid()
    AND backend_type = 'client backend';

  IF others > 0 THEN
    RAISE EXCEPTION 'postgres still has % other client connection(s)', others;
  END IF;

  SELECT 'TRUNCATE TABLE '
      || string_agg(format('%I.%I', schemaname, tablename), ', ' ORDER BY tablename)
      || ' RESTART IDENTITY CASCADE'
    INTO stmt
  FROM pg_tables
  WHERE schemaname = 'public'
    AND tablename <> 'alembic_version';

  IF stmt IS NULL THEN
    RAISE EXCEPTION 'no application tables to truncate';
  END IF;

  EXECUTE stmt;
END $$;
COMMIT;
SQL
then
  die "Failed to truncate PostgreSQL application tables."
fi

log "PostgreSQL application tables truncated; schema and alembic_version kept"

# ---------------------------------------------------------------------------
# Redis
# ---------------------------------------------------------------------------

log "Clearing Redis data"

if ! wait_for_redis_clients; then
  die "Redis gained another client before the flush."
fi

redis_flush="$(docker exec "$REDIS_CID" redis-cli FLUSHALL | tr -d '\r')"
if [[ "$redis_flush" != "OK" ]]; then
  die "Redis FLUSHALL failed."
fi
log "Redis keys cleared"

# ---------------------------------------------------------------------------
# Qdrant
# ---------------------------------------------------------------------------

log "Deleting Qdrant points"

compose() {
  env -u COMPOSE_FILE -u COMPOSE_PROJECT_NAME \
    docker compose \
      --project-name "$COMPOSE_PROJECT" \
      --project-directory "$REPO_ROOT" \
      -f "$COMPOSE_FILE" \
      "$@"
}

run_qdrant() {
  local action="$1"
  local destination="$2"
  if ! compose run --rm --no-deps --pull never -T --interactive=false --entrypoint python \
      app scripts/reset_qdrant.py "$action" document_chunks \
      < /dev/null >"$destination.raw"; then
    die "Qdrant ${action} failed."
  fi
  python3 - "$destination.raw" "$destination" <<'PY'
import json
import sys

raw_path, destination = sys.argv[1], sys.argv[2]
with open(raw_path, encoding="utf-8") as handle:
    lines = [line for line in handle.read().splitlines() if line.strip().startswith("{")]
if len(lines) != 1:
    sys.exit("Qdrant command did not return exactly one JSON object")
state = json.loads(lines[0])
required = {"exists", "points_count", "config", "payload_schema"}
if set(state) != required or not isinstance(state["points_count"], int):
    sys.exit("Qdrant command returned unexpected data")
with open(destination, "w", encoding="utf-8") as handle:
    json.dump(state, handle, sort_keys=True)
    handle.write("\n")
PY
}

run_qdrant export "$state_dir/qdrant-before.json"
run_qdrant delete "$state_dir/qdrant-after.json"
log "Qdrant points deleted; collection configuration kept"

# ---------------------------------------------------------------------------
# MinIO
# ---------------------------------------------------------------------------

log "Removing MinIO objects"

minio_state() {
  local operation="$1"
  local destination="$2"
  if [[ "$operation" != "count" && "$operation" != "delete" ]]; then
    die "Unexpected MinIO operation."
  fi
  if ! docker exec -i "$MINIO_CID" bash -eu -s -- "$operation" documents >"$destination" <<'EOS'
set -euo pipefail
operation=$1
bucket=$2
if [[ "$bucket" != "documents" ]]; then
  echo "Refusing unexpected MinIO bucket." >&2
  exit 1
fi
if [[ "$operation" != "count" && "$operation" != "delete" ]]; then
  echo "Refusing unexpected MinIO operation." >&2
  exit 1
fi

config_dir=$(mktemp -d)
trap 'rm -rf "$config_dir"' EXIT

if ! mc --config-dir "$config_dir" alias set local http://127.0.0.1:9000 \
    "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD" >"$config_dir/alias.out" 2>&1; then
  echo "MinIO client setup failed." >&2
  exit 1
fi

bucket_exists() {
  mc --config-dir "$config_dir" stat "local/${bucket}" >"$config_dir/stat.out" 2>&1
}

if ! bucket_exists; then
  printf 'exists=0\nobjects=0\n'
  exit 0
fi

if [[ "$operation" == "delete" ]]; then
  if ! mc --config-dir "$config_dir" rm --recursive --force --versions --quiet \
      "local/${bucket}" >"$config_dir/rm.out" 2>&1; then
    echo "MinIO object removal failed." >&2
    exit 1
  fi
  if ! mc --config-dir "$config_dir" rm --incomplete --recursive --force --quiet \
      "local/${bucket}" >"$config_dir/incomplete.out" 2>&1; then
    echo "MinIO incomplete upload removal failed." >&2
    exit 1
  fi
  if ! bucket_exists; then
    echo "MinIO bucket documents disappeared during object removal." >&2
    exit 1
  fi
fi

list_failed=0
mc --config-dir "$config_dir" ls --recursive --json "local/${bucket}" \
  >"$config_dir/ls.out" 2>"$config_dir/ls.err" || list_failed=$?
if [[ "$list_failed" -ne 0 && -s "$config_dir/ls.out" ]]; then
  echo "MinIO object count failed." >&2
  exit 1
fi
object_count=$(wc -l <"$config_dir/ls.out" | tr -d '[:space:]')
if [[ "$list_failed" -ne 0 && ! -s "$config_dir/ls.out" ]]; then
  object_count=0
fi
case "$object_count" in
  ""|*[!0-9]*)
    echo "MinIO object count failed." >&2
    exit 1
    ;;
esac
printf 'exists=1\nobjects=%s\n' "$object_count"
EOS
  then
    die "MinIO ${operation} failed."
  fi
}

read_minio_state() {
  local file="$1"
  local exists="" objects="" key value
  while IFS='=' read -r key value; do
    case "$key" in
      exists) exists="$value" ;;
      objects) objects="$value" ;;
    esac
  done <"$file"
  case "$exists" in
    0|1) ;;
    *) die "MinIO did not report whether the documents bucket exists." ;;
  esac
  assert_number "$objects" "MinIO object count"
  MINIO_EXISTS="$exists"
  MINIO_OBJECTS="$objects"
}

minio_state count "$state_dir/minio-before.txt"
read_minio_state "$state_dir/minio-before.txt"
minio_before_exists="$MINIO_EXISTS"

minio_state delete "$state_dir/minio-after.txt"
read_minio_state "$state_dir/minio-after.txt"
if [[ "$MINIO_EXISTS" != "$minio_before_exists" || "$MINIO_OBJECTS" -ne 0 ]]; then
  die "MinIO bucket documents was not left empty and intact."
fi
if [[ "$MINIO_EXISTS" == "1" ]]; then
  log "MinIO objects removed; bucket documents kept"
else
  log "MinIO bucket documents is already absent"
fi

# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------

log "Verifying application data stores are empty"

assert_stopped "$APP_CID" "The API"
assert_stopped "$WORKER_CID" "The Celery worker"
assert_stopped "$DBGATE_CID" "The database UI"

write_queue_snapshot "$state_dir/queues-after.txt"
celery_messages=""
while IFS=$'\t' read -r name messages unacked consumers; do
  [[ -n "$name" ]] || continue
  [[ "$name" == "name" ]] && continue
  assert_safe_name "$name" "RabbitMQ queue name"
  assert_number "$messages" "RabbitMQ message count"
  assert_number "$unacked" "RabbitMQ unacked count"
  assert_number "$consumers" "RabbitMQ consumer count"
  if queue_is_preserved "$name"; then
    continue
  fi
  if [[ "$messages" -ne 0 || "$unacked" -ne 0 || "$consumers" -ne 0 ]]; then
    die "RabbitMQ queue ${name} is not empty and idle."
  fi
  if [[ "$name" == "celery" ]]; then
    celery_messages="$messages"
  fi
done <"$state_dir/queues-after.txt"
if [[ -n "$celery_messages" ]]; then
  log "RabbitMQ queue celery: 0 messages"
else
  log "RabbitMQ queue celery: absent"
fi

snapshot_schema "$state_dir/schema-after"
for schema_file in tables.txt columns.txt indexes.txt sequences.txt constraints.txt alembic.txt; do
  if ! cmp -s "$state_dir/schema-before/${schema_file}" "$state_dir/schema-after/${schema_file}"; then
    die "PostgreSQL schema or alembic_version changed during the reset."
  fi
done

while IFS= read -r table; do
  [[ -n "$table" ]] || continue
  if [[ "$table" == "alembic_version" ]]; then
    continue
  fi
  assert_table_name "$table"
  row_count="$(psql_query "SELECT count(*) FROM public.\"${table}\"")"
  row_count="${row_count//[[:space:]]/}"
  assert_number "$row_count" "PostgreSQL row count"
  if [[ "$row_count" -ne 0 ]]; then
    die "PostgreSQL table ${table} still has rows."
  fi
  log "PostgreSQL ${table}: 0 rows"
done <"$state_dir/schema-after/tables.txt"
log "PostgreSQL alembic_version preserved"

redis_total=0
for redis_db in 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do
  redis_size="$(docker exec "$REDIS_CID" redis-cli -n "$redis_db" DBSIZE | tr -d '\r')"
  redis_size="${redis_size//[[:space:]]/}"
  assert_number "$redis_size" "Redis DBSIZE"
  redis_total=$((redis_total + redis_size))
done
if [[ "$redis_total" -ne 0 ]]; then
  die "Redis still contains keys."
fi
session_keys="$(docker exec "$REDIS_CID" redis-cli --scan --pattern 'session:*')"
if [[ -n "$session_keys" ]]; then
  die "Redis still contains session keys."
fi
log "Redis: 0 keys"

run_qdrant export "$state_dir/qdrant-final.json"
python3 - "$state_dir/qdrant-before.json" "$state_dir/qdrant-final.json" <<'PY'
import json
import sys

def load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))

before = load(sys.argv[1])
after = load(sys.argv[2])
if before["exists"] != after["exists"]:
    sys.exit("Qdrant collection existence changed")
if after["points_count"] != 0:
    sys.exit("Qdrant collection still has points")
if before["exists"]:
    if canonical(before["config"]) != canonical(after["config"]):
        sys.exit("Qdrant collection configuration changed")
    if canonical(before["payload_schema"]) != canonical(after["payload_schema"]):
        sys.exit("Qdrant payload indexes changed")
PY
log "Qdrant document_chunks: 0 points"

minio_state count "$state_dir/minio-final.txt"
read_minio_state "$state_dir/minio-final.txt"
if [[ "$MINIO_EXISTS" != "$minio_before_exists" || "$MINIO_OBJECTS" -ne 0 ]]; then
  die "MinIO verification failed."
fi
if [[ "$MINIO_EXISTS" == "1" ]]; then
  log "MinIO documents: 0 objects, bucket kept"
else
  log "MinIO documents: bucket absent"
fi

volume_list="$(
  docker inspect -f '{{range .Mounts}}{{if eq .Type "volume"}}{{.Name}}{{"\n"}}{{end}}{{end}}' \
    "$POSTGRES_CID" "$REDIS_CID" "$RABBIT_CID" "$QDRANT_CID" "$MINIO_CID" \
    ${APP_CID:+"$APP_CID"} ${WORKER_CID:+"$WORKER_CID"} ${DBGATE_CID:+"$DBGATE_CID"} \
    ${FLOWER_CID:+"$FLOWER_CID"} ${FRONTEND_CID:+"$FRONTEND_CID"} \
    | sed '/^$/d' | sort -u
)"
if [[ -z "$volume_list" ]]; then
  die "Could not find the Compose data volumes."
fi
while IFS= read -r volume_name; do
  [[ -n "$volume_name" ]] || continue
  if ! docker volume inspect "$volume_name" >/dev/null; then
    die "Docker volume ${volume_name} is missing."
  fi
done <<<"$volume_list"
log "Docker volumes are still present"

data_verified=1

# ---------------------------------------------------------------------------
# Restart
# ---------------------------------------------------------------------------

log "Restarting application services"

if [[ "${#restart_names[@]}" -eq 0 ]]; then
  log "No application services were running beforehand, so none were started"
else
  restart_ids=()
  if [[ "$APP_RUNNING" == "true" ]]; then
    restart_ids+=("$APP_CID")
  fi
  if [[ "$WORKER_RUNNING" == "true" ]]; then
    restart_ids+=("$WORKER_CID")
  fi
  if [[ "$DBGATE_RUNNING" == "true" ]]; then
    restart_ids+=("$DBGATE_CID")
  fi
  if ! docker start "${restart_ids[@]}" >/dev/null; then
    die "Failed to start ${restart_services_display}."
  fi
  for cid in "${restart_ids[@]}"; do
    if [[ "$(docker inspect -f '{{.State.Running}}' "$cid")" != "true" ]]; then
      die "A restarted service did not stay running."
    fi
  done
  log "Restarted ${restart_services_display}"
fi

log "Local application data reset is complete"
