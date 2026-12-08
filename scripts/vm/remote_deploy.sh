#!/usr/bin/env bash
# Runs ON the VM (invoked by GitHub Actions over SSH).
# Expects: repo checkout at $DEPLOY_PATH, Docker Compose v2, backend/.env already present.
set -euo pipefail

DEPLOY_PATH="${DEPLOY_PATH:?DEPLOY_PATH is required}"
DEPLOY_SHA="${DEPLOY_SHA:?DEPLOY_SHA is required}"
DEPLOYED_AT="${DEPLOYED_AT:-$(date -u +%Y-%m-%dT%H:%M:%SZ)}"

cd "$DEPLOY_PATH"

echo "==> Fetching $DEPLOY_SHA"
git fetch --all --prune
git checkout --force "$DEPLOY_SHA"
git reset --hard "$DEPLOY_SHA"

if [ -n "${GEMINI_API_KEY:-}" ]; then
  echo "==> Syncing optional Gemini chat configuration into backend/.env"
  python3 - <<'GEMINI_SYNC'
import os
from pathlib import Path

api_key = os.environ["GEMINI_API_KEY"].strip()
chosen_model = "gemini-3.5-flash-lite"

env_file = Path("backend/.env")
lines = env_file.read_text(encoding="utf-8").splitlines() if env_file.exists() else []
updates = {
    "GEMINI_API_KEY": api_key,
    "GEMINI_MODEL": chosen_model,
}
seen = set()
out = []
for line in lines:
    key = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else ""
    if key in updates:
        out.append(f"{key}={updates[key]}")
        seen.add(key)
    else:
        out.append(line)
for key, val in updates.items():
    if key not in seen:
        out.append(f"{key}={val}")
env_file.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"Synced GEMINI_API_KEY and GEMINI_MODEL={chosen_model} into backend/.env (key redacted)")
GEMINI_SYNC
fi

export GIT_SHA="$DEPLOY_SHA"
export DEPLOYED_AT

echo "==> Building and restarting halite-api"
docker compose -f docker-compose.vm.yml build --build-arg GIT_SHA="$GIT_SHA" --build-arg DEPLOYED_AT="$DEPLOYED_AT"
docker compose -f docker-compose.vm.yml up -d --remove-orphans

echo "==> Waiting for health"
healthy=0
for attempt in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:8002/api/health" >/tmp/halite-health.json; then
    healthy=1
    break
  fi
  sleep 2
done

if [ "$healthy" -ne 1 ]; then
  echo "==> Health check failed" >&2
  docker compose -f docker-compose.vm.yml ps || true
  docker logs --tail=120 halite-api || true
  exit 1
fi

echo "==> Health OK"
cat /tmp/halite-health.json
echo
curl -fsS "http://127.0.0.1:8002/api/ops/version" | tee /tmp/halite-version.json
echo

echo "==> Verifying security posture on localhost:8002"
python3 - <<'PY'
import json
import urllib.error
import urllib.request
from pathlib import Path

env_map: dict[str, str] = {}
for raw_line in Path("backend/.env").read_text(encoding="utf-8").splitlines():
    line = raw_line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue
    k, v = line.split("=", 1)
    env_map[k.strip()] = v.strip().strip('"').strip("'")

api_key = env_map.get("HALITE_API_KEY", "").strip()
if not api_key:
    raise SystemExit("FATAL: HALITE_API_KEY is missing in backend/.env on the VM")

health = json.loads(Path("/tmp/halite-health.json").read_text(encoding="utf-8"))
version = json.loads(Path("/tmp/halite-version.json").read_text(encoding="utf-8"))
if version.get("auth_enabled") is not True:
    raise SystemExit(f"FATAL: auth_enabled is not True: {version}")
if version.get("openapi_enabled") is not False:
    raise SystemExit(f"FATAL: openapi_enabled must be False on VM: {version}")
if health.get("auth_db_mode") != "postgresql":
    raise SystemExit(f"FATAL: expected auth_db_mode=postgresql on VM, got {health.get('auth_db_mode')}")

def status_of(path: str, headers: dict[str, str] | None = None, method: str = "GET") -> int:
    req = urllib.request.Request(
        f"http://127.0.0.1:8002{path}",
        headers=headers or {},
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            resp.read()
            return resp.status
    except urllib.error.HTTPError as exc:
        exc.read()
        return exc.code

unauth = status_of("/api/maintenance/assets")
if unauth != 401:
    raise SystemExit(f"FATAL: anonymous /api/maintenance/assets returned {unauth}, expected 401")

docs_code = status_of("/docs")
if docs_code != 404:
    raise SystemExit(f"FATAL: /docs returned {docs_code}, expected 404")

webhook_code = status_of("/api/webhook/gitea", method="POST")
if webhook_code != 404:
    raise SystemExit(f"FATAL: /api/webhook/gitea returned {webhook_code}, expected 404")

auth_ok = status_of(
    "/api/maintenance/assets",
    headers={"Authorization": f"Bearer {api_key}"},
)
if auth_ok != 200:
    raise SystemExit(f"FATAL: authenticated /api/maintenance/assets returned {auth_ok}, expected 200")

print("VM security & authenticated smoke checks PASSED (unauth=401, docs=404, gitea=404, auth=200)")
PY

if [ -n "${GEMINI_API_KEY:-}" ]; then
  echo "==> Verifying and pinning fastest live Gemini chat model inside halite-api container"
  PINNED_MODEL=$(docker exec halite-api python -c '
import time
from config import settings
from services.groq_service import GroqService

candidates = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-3.6-flash",
    "gemini-3.8-flash",
]
winner = ""
for cand in candidates:
    svc = GroqService(
        settings.GEMINI_API_KEY,
        cand,
        demo_mode=False,
        provider="openai_compatible",
        openai_compat_base_url=settings.GEMINI_BASE_URL,
        request_timeout_s=15.0,
        is_rich_chat=True,
    )
    try:
        t0 = time.monotonic()
        j = svc.chat([{"role": "user", "content": "Return JSON {\"status\":\"ok\"}"}], max_tokens=512, json_mode=True)
        dt1 = round(time.monotonic() - t0, 2)
        t1 = time.monotonic()
        c = svc.chat([{"role": "user", "content": "Say ready in 3 words."}], max_tokens=512, json_mode=False)
        dt2 = round(time.monotonic() - t1, 2)
        print(f"Gemini container smoke PASSED: model={svc.model} json_s={dt1} chat_s={dt2} reply={c[:80]!r}", flush=True)
        winner = svc.model
        break
    except Exception as exc:
        print(f"Gemini candidate {cand} failed: {exc}", flush=True)
    finally:
        svc.close()
if winner:
    print(f"PINNED_GEMINI_MODEL={winner}", flush=True)
' | tee /dev/stderr | awk -F= '/^PINNED_GEMINI_MODEL=/{print $2}' | tail -n1) || true
  if [ -n "${PINNED_MODEL:-}" ] && [ "$PINNED_MODEL" != "gemini-3.5-flash-lite" ]; then
    echo "==> Updating backend/.env GEMINI_MODEL=$PINNED_MODEL and restarting halite-api"
    PINNED_MODEL="$PINNED_MODEL" python3 - <<'GEMINI_PIN'
import os
from pathlib import Path

model = os.environ["PINNED_MODEL"].strip()
env_file = Path("backend/.env")
lines = env_file.read_text(encoding="utf-8").splitlines()
out = [f"GEMINI_MODEL={model}" if l.startswith("GEMINI_MODEL=") else l for l in lines]
env_file.write_text("\n".join(out) + "\n", encoding="utf-8")
GEMINI_PIN
    docker compose -f docker-compose.vm.yml up -d --force-recreate api
    for attempt in $(seq 1 20); do
      if curl -fsS "http://127.0.0.1:8002/api/health" >/tmp/halite-health.json; then
        cat /tmp/halite-health.json
        echo
        break
      fi
      sleep 2
    done
  fi
fi
