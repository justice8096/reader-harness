#!/bin/bash
# KOReader harness entrypoint (runs inside the container).
#   run.sh test [--update-baselines]   headless self-test, then check results
#   run.sh dev                         KOReader on a virtual screen, viewable
#                                      at http://<host>:8703/vnc.html
set -u
MODE="${1:-test}"; shift || true
RH_ROOT=/rh
TOOL="${RH_TOOL:-number-readback}"
BOOK_ID="${RH_BOOK_ID:-sample}"
OUT=/out/koreader/$TOOL/$BOOK_ID
BOOK="${RH_BOOK:-$RH_ROOT/fixtures/dist/$(python3 "$RH_ROOT/tools/book-info.py" "$BOOK_ID" file)}"
KO=/opt/koreader/usr/lib/koreader
W=600; H=800

# Fresh, throwaway settings for every run.
export HOME=/tmp/kohome
rm -rf "$HOME"; mkdir -p "$HOME/.config/koreader" "$OUT"
# Mount the plugin into KOReader's own plugin folder.
ln -sfn "$RH_ROOT/harness/koreader/rhprobe.koplugin" "$KO/plugins/rhprobe.koplugin"

export RH_ROOT RH_OUT="$OUT" RH_TOOL="$TOOL"
export EMULATE_READER_W=$W EMULATE_READER_H=$H EMULATE_READER_DPI=160
export SDL_AUDIODRIVER=dummy

case "$MODE" in
  test)
    rm -f "$OUT"/result.json "$OUT"/*.png
    export RH_SELFTEST=1
    timeout 180 xvfb-run -a -s "-screen 0 ${W}x${H}x24" /opt/koreader/AppRun "$BOOK" >"$OUT/koreader.log" 2>&1
    echo "koreader exit code $?"
    if [ ! -f "$OUT/result.json" ]; then
      echo "no result.json; last log lines:"; tail -40 "$OUT/koreader.log"
    fi
    exec python3 "$RH_ROOT/tools/check.py" --reader koreader --tool "$TOOL" --book "$BOOK_ID" --out "$OUT" "$@"
    ;;
  dev)
    Xvfb :1 -screen 0 ${W}x${H}x24 >/dev/null 2>&1 &
    sleep 1
    export DISPLAY=:1
    x11vnc -display :1 -forever -shared -nopw -quiet >/dev/null 2>&1 &
    websockify --web /usr/share/novnc 8703 localhost:5900 >/dev/null 2>&1 &
    echo "KOReader dev view is ready. The plugin is in the Tools menu: Mark numbers (reader harness)."
    # Restart KOReader whenever it exits, so plugin edits take effect on reopen.
    while true; do /opt/koreader/AppRun "$BOOK"; sleep 1; done
    ;;
  *)
    echo "usage: run.sh test|dev"; exit 2 ;;
esac
