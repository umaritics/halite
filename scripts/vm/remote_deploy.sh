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
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

api_key = os.environ["GEMINI_API_KEY"].strip()
preferred = (
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3-flash",
    "gemini-3.0-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.0-flash",
    "gemini-2.0-flash-001",
    "gemini-flash-latest",
)
excluded = (
    "embedding", "imagen", "veo", "tts", "audio", "aqa", "lyria",
    "robotics", "computer-use", "deep-research", "learnlm", "gemma",
    "image", "transcribe", "live", "moderation",
)


def discover_model(key: str) -> str:
    raw_ids = []
    endpoints = [
        (
            "https://generativelanguage.googleapis.com/v1beta/openai/models",
            {"Authorization": f"Bearer {key}"},
        ),
        (
            "https://generativelanguage.googleapis.com/v1beta/models",
            {"x-goog-api-key": key},
        ),
    ]
    for url, hdrs in endpoints:
        try:
            req = urllib.request.Request(url, headers=hdrs, method="GET")
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for item in data.get("data") or []:
                if isinstance(item, dict) and item.get("id"):
                    raw_ids.append(str(item["id"]))
            for item in data.get("models") or []:
                if isinstance(item, dict) and item.get("name"):
                    methods = item.get("supportedGenerationMethods") or []
                    if not methods or "generateContent" in methods:
                        raw_ids.append(str(item["name"]))
            if raw_ids:
                break
        except Exception as exc:
            print(f"Gemini model list probe ({url}) failed: {exc}")

    cleaned = []
    seen = set()
    for raw in raw_ids:
        mid = raw[len("models/"):] if raw.startswith("models/") else raw
        low = mid.lower()
        if not low.startswith("gemini-") or low in seen or any(b in low for b in excluded):
            continue
        seen.add(low)
        cleaned.append(mid)
    print(f"Discovered {len(cleaned)} candidate Gemini chat models (sample: {cleaned[:8]})")
    by_lower = {m.lower(): m for m in cleaned}
    for pref in preferred:
        if pref in by_lower:
            return by_lower[pref]
    flashes = [m for m in cleaned if "flash" in m.lower()]
    if flashes:
        stable = [m for m in flashes if "exp" not in m.lower() and "preview" not in m.lower()]
        return sorted(stable or flashes, reverse=True)[0]
    return sorted(cleaned, reverse=True)[0] if cleaned else "gemini-3.8-flash"


chosen_model = discover_model(api_key)
try:
    smoke_body = json.dumps({
        "model": chosen_model,
        "messages": [{"role": "user", "content": "Reply with OK"}],
        "max_tokens": 64,
        "temperature": 0.0,
    }).encode("utf-8")
    smoke_req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        data=smoke_body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(smoke_req, timeout=20) as resp:
        smoke_json = json.loads(resp.read().decode("utf-8"))
        finish = (smoke_json.get("choices") or [{}])[0].get("finish_reason")
        print(f"Gemini live smoke PASSED: model={chosen_model} HTTP={resp.status} finish_reason={finish}")
except urllib.error.HTTPError as exc:
    err_body = exc.read().decode("utf-8", errors="replace")[:300]
    print(f"WARNING: Gemini smoke returned HTTP {exc.code} for model={chosen_model}: {err_body}")
except Exception as exc:
    print(f"WARNING: Gemini smoke check failed for model={chosen_model}: {exc}")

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
