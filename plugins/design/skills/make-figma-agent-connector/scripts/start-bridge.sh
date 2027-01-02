#!/usr/bin/env bash
# Starts (or reuses) the figma-bridge server and its ngrok tunnel, then prints the exact
# values Figma's custom-connector form needs. Idempotent: a bridge already listening on the
# port and a tunnel already forwarding to it are reused, never duplicated.
#
# Env: FIGMA_BRIDGE_DIR (default <git root>/tools/figma-bridge), FIGMA_BRIDGE_PORT (8934),
#      FIGMA_BRIDGE_TOKEN (pins the token across restarts), FIGMA_BRIDGE_TUNNEL_DOMAIN
#      (a reserved ngrok domain; without it the hostname changes on every tunnel restart).
# Exit: 0 ready
#       2 ngrok says it has no authtoken: the account step is the human's
#       3 a prerequisite is missing or unusable: bridge dir, a tool, or an ngrok configuration that fails its check
#       4 the server or tunnel did not come up, or the tunnel is not the requested one
#       5 preparation failed: TLS certificates (npm run setup-tls) or dependencies (npm ci)
# Every nonzero exit prints its reason on stderr and no connector values. 2, 3 and 5 happen before any launch.
set -euo pipefail

PORT="${FIGMA_BRIDGE_PORT:-8934}"
STATE="${HOME}/.cache/figma-bridge"
mkdir -p "$STATE"
SERVER_LOG="$STATE/server.log"
TUNNEL_LOG="$STATE/tunnel.log"

fail() { echo "start-bridge: $2" >&2; exit "$1"; }
# Track only groups created here. Keep them on success, roll them back on failure.
started=()
detach() {
  (
    if [ "$1" = npm ]; then cd "$FIGMA_BRIDGE_DIR" || exit 1; fi
    exec perl -MPOSIX -e 'POSIX::setsid() > 0 or die "setsid: $!"; exec @ARGV or die "exec: $!"' -- "$@"
  ) &
  started+=("$!")
  trap cleanup EXIT
}
cleanup() {
  local pid
  for pid in "${started[@]}"; do
    kill -TERM -- "-$pid" 2>/dev/null || kill -TERM "$pid" 2>/dev/null || true
  done
  sleep 0.2
  for pid in "${started[@]}"; do
    kill -KILL -- "-$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  done
}
said() { printf '%s\n' "$CHECK" | LC_ALL=C grep -Ei "$1" >/dev/null; }

# 1. Locate the bridge.
if [ -z "${FIGMA_BRIDGE_DIR:-}" ]; then
  ROOT="$(git rev-parse --show-toplevel 2>/dev/null || true)"
  [ -n "$ROOT" ] || fail 3 "cannot find a Git root for tools/figma-bridge (set FIGMA_BRIDGE_DIR)"
  FIGMA_BRIDGE_DIR="${ROOT}/tools/figma-bridge"
fi
[ -f "$FIGMA_BRIDGE_DIR/package.json" ] || fail 3 "no figma-bridge at $FIGMA_BRIDGE_DIR (set FIGMA_BRIDGE_DIR)"
command -v node >/dev/null || fail 3 "node is not on PATH"
command -v ngrok >/dev/null || fail 3 "ngrok is not on PATH (brew install ngrok)"

for tool in lsof curl perl; do
  command -v "$tool" >/dev/null || fail 3 "$tool is not on PATH"
done

# 2. ngrok account: a human step, never scripted around. The check's own output can quote the configuration, so it
# is matched here and never printed. Only an explicit missing-token message means signup; a syntax, permission or
# unknown failure leaves the account status unknown.
if ! CHECK="$(ngrok config check 2>&1)"; then
  if ! said 'ERR_NGROK_4018|(no|missing) authtoken|authtoken( is| was)? (missing|required|not (set|found|configured))' ||
    said 'syntax|pars(e|ing)|yaml:|permission|denied'; then
    fail 3 "ngrok could not validate its configuration, so the account status is unknown. Run 'ngrok config check' in your own terminal, fix the file it names, then re-run (its output is not shown here because it can hold credentials)"
  fi
  cat >&2 <<'MSG'
start-bridge: ngrok has no authtoken configured. One-time human step:
  1. Sign up at https://dashboard.ngrok.com/signup (free tier is enough).
  2. Copy the authtoken from https://dashboard.ngrok.com/get-started/your-authtoken
  3. Run: ngrok config add-authtoken <that token>
  Then re-run this script.
MSG
  exit 2
fi

# 3. TLS certs (mkcert) and dependencies. npm is needed only to prepare or to start a server, never for reuse.
CERTS="" DEPS="" SERVER=""
[ -f "$FIGMA_BRIDGE_DIR/certs/cert.pem" ] && [ -f "$FIGMA_BRIDGE_DIR/certs/key.pem" ] && CERTS=1
[ -d "$FIGMA_BRIDGE_DIR/node_modules" ] && DEPS=1
lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1 && SERVER=1
if [ -z "$CERTS" ] || [ -z "$DEPS" ] || [ -z "$SERVER" ]; then
  command -v npm >/dev/null || fail 3 "npm is not on PATH (it ships with Node.js; reinstall Node.js or fix PATH), needed to prepare or start the bridge"
fi
if [ -z "$CERTS" ]; then
  command -v mkcert >/dev/null || fail 3 "mkcert is not on PATH (brew install mkcert), needed to issue certs"
  echo "start-bridge: issuing mkcert certs..."
  (cd "$FIGMA_BRIDGE_DIR" && npm run --silent setup-tls) ||
    fail 5 "TLS certificate setup failed; run 'npm run setup-tls' in $FIGMA_BRIDGE_DIR to see the error, fix it, then re-run"
fi
if [ -z "$DEPS" ]; then
  (cd "$FIGMA_BRIDGE_DIR" && npm ci --silent) ||
    fail 5 "dependency install failed; run 'npm ci' in $FIGMA_BRIDGE_DIR to see the error, fix it, then re-run"
fi

# 4. Server: reuse if the port is bound, else start and wait for the AUTH TOKEN line.
TOKEN=""
if [ -n "$SERVER" ]; then
  echo "start-bridge: bridge already listening on 127.0.0.1:$PORT, reusing it"
  TOKEN="${FIGMA_BRIDGE_TOKEN:-$(grep -o 'AUTH TOKEN (required on every request): [0-9a-f]*' "$SERVER_LOG" 2>/dev/null | tail -1 | awk '{print $NF}' || true)}"
  [ -n "$TOKEN" ] || fail 4 "server is up but its token is not recoverable from $SERVER_LOG; stop it and re-run, or set FIGMA_BRIDGE_TOKEN"
else
  : > "$SERVER_LOG"
  # detach() puts the child in its own session so a harness waiting on this script's
  # process group (or its stdout pipe) returns as soon as the script itself exits.
  detach npm run --silent start <"/dev/null" >"$SERVER_LOG" 2>&1
  for _ in $(seq 1 40); do
    TOKEN="$(grep -o 'AUTH TOKEN (required on every request): [0-9a-f]*' "$SERVER_LOG" 2>/dev/null | tail -1 | awk '{print $NF}' || true)"
    [ -n "$TOKEN" ] && break
    if grep -q 'HTTPS/WSS is expected' "$SERVER_LOG" 2>/dev/null; then fail 4 "server refused to start (TLS certs), see $SERVER_LOG"; fi
    sleep 0.5
  done
  [ -n "$TOKEN" ] || fail 4 "server printed no AUTH TOKEN within 20s, see $SERVER_LOG"
  echo "start-bridge: server up on https://127.0.0.1:$PORT"
fi

# 5. Tunnel: reuse an ngrok tunnel already forwarding to this port, else start one.
API="http://127.0.0.1:4040/api/tunnels"
DOMAIN="${FIGMA_BRIDGE_TUNNEL_DOMAIN:-}"
# One read of the tunnel list, one answer: "url <https origin>" for the tunnel whose OWN addr is this port and whose
# host is the requested domain (any host when none is requested), "other <host>" when this port is only forwarded
# under another host, nothing when it is not forwarded. A real JSON and URL parse: a second, unrelated ngrok tunnel
# must never have its URL handed to Figma as this bridge's. Callers keep the answer; a second read could differ.
find_url() {
  curl -s --max-time 5 "$API" 2>/dev/null | node -e '
    const [port,domain]=process.argv.slice(1);
    let d=""; process.stdin.on("data",c=>d+=c).on("end",()=>{
      let list=[]; try { list=JSON.parse(d).tunnels||[]; } catch(e){}
      const urls=list.filter(t=>t.config&&t.config.addr==="https://127.0.0.1:"+port)
        .map(t=>{ try { return new URL(t.public_url); } catch(e){ return null; } }).filter(u=>u&&u.protocol==="https:");
      const hit=urls.find(u=>!domain||u.hostname===domain.toLowerCase());
      if(hit) process.stdout.write("url "+hit.origin); else if(urls[0]) process.stdout.write("other "+urls[0].hostname); });' "$PORT" "$DOMAIN" || true
}
mismatch() { fail 4 "the ngrok tunnel to :$PORT is ${FOUND#other }, not the requested $DOMAIN; stop that tunnel and re-run, or re-run without the domain to use it"; }
FOUND="$(find_url)"
case $FOUND in
  "url "*) echo "start-bridge: ngrok tunnel already forwarding to :$PORT, reusing it" ;;
  # A second agent would serve its list on another API port, where this script cannot see it: start nothing.
  "other "*) mismatch ;;
  *)
    : > "$TUNNEL_LOG"
    if [ -n "$DOMAIN" ]; then
      detach ngrok http --domain="$DOMAIN" "https://127.0.0.1:$PORT" --verify-upstream-tls=false --log=stdout <"/dev/null" >"$TUNNEL_LOG" 2>&1
    else
      detach ngrok http "https://127.0.0.1:$PORT" --verify-upstream-tls=false --log=stdout <"/dev/null" >"$TUNNEL_LOG" 2>&1
    fi
    for _ in $(seq 1 40); do
      FOUND="$(find_url)"
      case $FOUND in "url "*) break ;; esac
      sleep 0.5
    done
    case $FOUND in
      "url "*) ;;
      "other "*) mismatch ;;
      *) fail 4 "ngrok reported no matching tunnel to :$PORT after 40 checks, see $TUNNEL_LOG" ;;
    esac ;;
esac
URL="${FOUND#url }"

# 6. Prove the path: tunnel -> bridge -> auth. Unauthenticated /mcp must be 401.
CODE="$(curl -s --max-time 15 -o /dev/null -w '%{http_code}' -X POST "$URL/mcp" -H 'content-type: application/json' -d '{}')" || CODE=unreachable
[ "$CODE" = "401" ] || fail 4 "expected 401 from /mcp without a token, got $CODE (tunnel not reaching the bridge?)"

cat <<OUT

=== Figma custom connector: paste exactly these ===
MCP server URL:      $URL/mcp
Additional header:   Authorization
Header value:        Bearer $TOKEN

=== This session's live feed (run in the CURRENT session, never a fork) ===
Monitor({ ws: { url: "wss://127.0.0.1:$PORT/events", protocols: ["bridge-token.$TOKEN"] } })

Logs: $SERVER_LOG, $TUNNEL_LOG
$( [ -z "$DOMAIN" ] && echo "Note: unreserved ngrok hostname; a tunnel restart changes the URL and Figma's connector must be recreated (set FIGMA_BRIDGE_TUNNEL_DOMAIN to a reserved domain to avoid this)." )
OUT
trap - EXIT
