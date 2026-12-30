#!/usr/bin/env bash
# Pokretanje aplikacije "EV punjači u Srbiji" na Linux-u (MiniStack + Serverless).
#
#   ./pokreni.sh        pokreće MiniStack, radi deploy, uploaduje stranicu i puni tabelu
#   ./pokreni.sh stop   gasi MiniStack
#
# Skripta stoji u korenu projekta, pored serverless.yml(.yaml) i package.json.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

ENDPOINT="http://localhost:4566"
CONTAINER="ministack"
NETWORK="ev-chargers-net"

log()  { printf '\n==> %s\n' "$*"; }
fail() { printf 'Greška: %s\n' "$*" >&2; exit 1; }

compose_file() {
  local f
  for f in compose.yml compose.yaml docker-compose.yml docker-compose.yaml; do
    if [[ -f "$f" ]]; then echo "$f"; return; fi
  done
}

if [[ "${1:-}" == "stop" ]]; then
  if [[ -n "$(compose_file)" ]]; then
    docker compose down
  else
    docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  fi
  echo "MiniStack je ugašen."
  exit 0
fi

log "Provera alata i fajlova"
for tool in node npm docker curl; do
  command -v "$tool" >/dev/null || fail "nije instaliran '$tool'."
done
docker info >/dev/null 2>&1 || fail "Docker ne radi ili tvoj korisnik nema pristup (sudo usermod -aG docker \$USER, pa se ponovo prijavi)."
[[ -f package.json ]] || fail "nema package.json. Pokreni skriptu iz korena projekta."
[[ -f serverless.yml || -f serverless.yaml ]] || fail "nema serverless.yml / serverless.yaml."
[[ -f scripts/upload-web.js ]] || fail "nema scripts/upload-web.js."
grep -Eq '^OCM_API_KEY=.+' .env 2>/dev/null || fail "u .env fajlu nedostaje OCM_API_KEY=<tvoj ključ>."

# Lažni kredencijali: MiniStack ih ne proverava.
export AWS_ACCESS_KEY_ID=test
export AWS_SECRET_ACCESS_KEY=test
export AWS_REGION=us-east-1
export AWS_DEFAULT_REGION=us-east-1
export AWS_ENDPOINT_URL="$ENDPOINT"

# serverless.yml koristi host http://ministack, pa to ime mora da se razreši.
if ! getent hosts ministack >/dev/null; then
  log "Ime 'ministack' nije poznato na ovom računaru"
  read -rp "Dodati '127.0.0.1 ministack' u /etc/hosts (traži sudo)? [d/N] " answer
  [[ "$answer" == [dD] ]] || fail "bez toga deploy ne može da pronađe MiniStack."
  echo "127.0.0.1 ministack" | sudo tee -a /etc/hosts >/dev/null
fi

log "Pokretanje MiniStack-a"
if curl -fs "$ENDPOINT/_ministack/health" >/dev/null; then
  echo "Već radi."
elif [[ -n "$(compose_file)" ]]; then
  docker compose up -d
else
  docker network inspect "$NETWORK" >/dev/null 2>&1 || docker network create "$NETWORK" >/dev/null
  docker rm -f "$CONTAINER" >/dev/null 2>&1 || true
  docker run -d --name "$CONTAINER" --network "$NETWORK" -p 4566:4566 \
    -e LAMBDA_EXECUTOR=docker -e DOCKER_NETWORK="$NETWORK" \
    -v /var/run/docker.sock:/var/run/docker.sock \
    ministackorg/ministack >/dev/null
fi

for _ in $(seq 1 60); do
  curl -fs "$ENDPOINT/_ministack/health" >/dev/null && break
  sleep 1
done
curl -fs "$ENDPOINT/_ministack/health" >/dev/null || fail "MiniStack se nije pokrenuo (docker logs $CONTAINER)."

log "npm paketi"
# npm posle uspešne instalacije pravi node_modules/.package-lock.json.
# Instaliramo samo ako ga nema ili su package.json / package-lock.json noviji od njega.
marker="node_modules/.package-lock.json"
if [[ ! -f "$marker" || package.json -nt "$marker" || package-lock.json -nt "$marker" ]]; then
  if [[ -f package-lock.json ]]; then npm ci; else npm install; fi
  touch "$marker"
else
  echo "Već instalirani."
fi

log "Deploy (Lambde, DynamoDB, API, S3)"
npx serverless deploy --stage local

log "Upload stranice u S3"
output="$(node scripts/upload-web.js)"
echo "$output"
url="$(grep -Eo 'http://[^ ]+index\.html\?api=[^ ]+' <<<"$output" | tail -n 1)"
[[ -n "$url" ]] || fail "upload skripta nije ispisala link."
api_host="$(sed -E 's|.*\?api=http://([^:/]+).*|\1|' <<<"$url")"

log "Prvo preuzimanje punjača (POST /sync)"
if ! curl -fsS -X POST -H "Host: $api_host:4566" "$ENDPOINT/sync"; then
  echo "Sync nije uspeo. Proveri OCM ključ i logove, ili klikni 'Osveži podatke' na stranici."
fi

log "Gotovo. Otvori: $url"
if command -v xdg-open >/dev/null; then
  xdg-open "$url" >/dev/null 2>&1 || true
fi