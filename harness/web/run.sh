#!/bin/bash
# Web harness entrypoint (runs inside the container).
#   run.sh test foliate|thorium [--update-baselines]   (tool from RH_TOOL, book from RH_BOOK_ID)
#   run.sh dev  foliate|thorium     Vite dev server with hot reload
#   run.sh conformance              probe ports agree with probe/cases.json
set -u
MODE="${1:-test}"; READER="${2:-foliate}"; shift 2 || shift $#
RH_ROOT=/rh
TOOL="${RH_TOOL:-number-readback}"
BOOK_ID="${RH_BOOK_ID:-sample}"
cd "$RH_ROOT"
info() { python3 tools/book-info.py "$BOOK_ID" "$1"; }
FILE=$(info file); MANIFEST=$(info manifest); UNITS=$(info units)

deps() {
  [ -d node_modules/playwright ] || npm ci --no-audit --no-fund >/dev/null
  # reinstall when the lockfile changed since the last install
  local want have
  want=$(sha256sum "harness/$1/package-lock.json" | cut -d' ' -f1)
  have=$(cat "harness/$1/node_modules/.rh-lock" 2>/dev/null || true)
  if [ ! -d "harness/$1/node_modules/vite" ] || [ "$want" != "$have" ]; then
    (cd "harness/$1" && npm ci --no-audit --no-fund >/dev/null) && echo "$want" >"harness/$1/node_modules/.rh-lock"
  fi
}

case "$READER" in
  foliate) PORT=8701; QUERY="?walk=1&tool=$TOOL&book=$FILE&units=$UNITS" ;;
  thorium) PORT=8702; QUERY="?walk=1&units=$UNITS&tool=$TOOL&manifest=$MANIFEST" ;;
  *) [ "$MODE" = conformance ] || { echo "unknown reader: $READER"; exit 2; } ;;
esac

case "$MODE" in
  conformance)
    exec python3 tools/conformance.py ;;
  test)
    deps "$READER"
    OUT=/out/$READER/$TOOL/$BOOK_ID
    mkdir -p "$OUT"; rm -f "$OUT"/result.json "$OUT"/*.png
    (cd "harness/$READER" && npm run build >"$OUT/build.log" 2>&1) || { tail -30 "$OUT/build.log"; exit 1; }
    (cd "harness/$READER" && npx vite preview --host 127.0.0.1 --port $PORT --strictPort >"$OUT/server.log" 2>&1) &
    SERVER=$!
    for _ in $(seq 1 50); do curl -fs "http://127.0.0.1:$PORT/" >/dev/null 2>&1 && break; sleep 0.2; done
    node tools/web-run.mjs --reader "$READER" --url "http://127.0.0.1:$PORT/$QUERY" --out "$OUT" --settle 2500
    kill $SERVER 2>/dev/null
    exec python3 tools/check.py --reader "$READER" --tool "$TOOL" --book "$BOOK_ID" --out "$OUT" "$@"
    ;;
  dev)
    deps "$READER"
    echo "$READER dev server is starting. Tool: $TOOL (change with ?tool= in the address)."
    cd "harness/$READER" && exec npm run dev
    ;;
  *) echo "usage: run.sh test|dev foliate|thorium, or run.sh conformance"; exit 2 ;;
esac
