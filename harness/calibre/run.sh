#!/bin/bash
# calibre harness entrypoint (runs inside the container).
#   run.sh test [--update-baselines]   annotate the sample book, check it,
#                                      then screenshot it in the E-book viewer
#   run.sh dev                         calibre on a virtual screen, viewable
#                                      at http://<host>:8704/vnc.html
set -u
MODE="${1:-test}"; shift || true
RH_ROOT=/rh
TOOL="${RH_TOOL:-number-readback}"
BOOK_ID="${RH_BOOK_ID:-sample}"
OUT=/out/calibre/$TOOL/$BOOK_ID
BOOK="${RH_BOOK:-$RH_ROOT/fixtures/dist/$(python3 "$RH_ROOT/tools/book-info.py" "$BOOK_ID" file)}"
W=800; H=1000
export RH_ROOT RH_TOOL="$TOOL"
export CALIBRE_CONFIG_DIRECTORY=/tmp/calibre-config
rm -rf "$CALIBRE_CONFIG_DIRECTORY"; mkdir -p "$CALIBRE_CONFIG_DIRECTORY" "$OUT"

# Install the plugin from the bind-mounted source folder.
calibre-customize -b "$RH_ROOT/harness/calibre/plugin" >/dev/null

case "$MODE" in
  test)
    rm -f "$OUT"/result.json "$OUT"/*.png "$OUT"/annotated.epub
    calibre-debug -r "Reader harness probe" -- "$BOOK" "$OUT/annotated.epub" "$OUT/result.json" \
      >"$OUT/calibre.log" 2>&1
    echo "plugin exit code $?"
    if [ -f "$OUT/annotated.epub" ]; then
      # Screenshot the annotated copy in the real E-book viewer.
      FIRST_TITLE=$(python3 "$RH_ROOT/tools/book-info.py" "$BOOK_ID" first-title)
      export FIRST_TITLE
      xvfb-run -a -s "-screen 0 ${W}x${H}x24" bash -c '
        ebook-viewer --open-at=toc:"$FIRST_TITLE" "$0" >>"$1/calibre.log" 2>&1 &
        VPID=$!
        # wait for the viewer window, then make it fill the virtual screen
        for _ in $(seq 1 60); do
          WID=$(xdotool search --name "E-book viewer" 2>/dev/null | head -1)
          [ -n "$WID" ] && break; sleep 0.5
        done
        if [ -n "$WID" ]; then
          xdotool windowmove "$WID" 0 0 windowsize "$WID" "$2" "$3"
          sleep 4
          # First run shows a welcome page over a black background. A Shift
          # press dismisses it without turning the page. Under load one press
          # can come too early, so check the picture and try again.
          for try in 1 2 3 4 5; do
            xdotool windowactivate --sync "$WID" key shift 2>/dev/null || xdotool key shift
            sleep "${RH_VIEWER_WAIT:-4}"
            import -window root "$1/page.png"
            python3 "$RH_ROOT/tools/imgdiff.py" --mostly-black "$1/page.png" || break
            echo "viewer still showing the welcome page or a black window (try $try)" >>"$1/calibre.log"
          done
        else
          echo "viewer window not found" >>"$1/calibre.log"
          import -window root "$1/page.png"
        fi
        kill $VPID 2>/dev/null; wait $VPID 2>/dev/null
      ' "$OUT/annotated.epub" "$OUT" "$W" "$H"
    else
      tail -30 "$OUT/calibre.log"
    fi
    exec python3 "$RH_ROOT/tools/check.py" --reader calibre --tool "$TOOL" --book "$BOOK_ID" --out "$OUT" "$@"
    ;;
  dev)
    Xvfb :1 -screen 0 1280x1000x24 >/dev/null 2>&1 &
    sleep 1
    export DISPLAY=:1
    x11vnc -display :1 -forever -shared -nopw -quiet >/dev/null 2>&1 &
    websockify --web /usr/share/novnc 8704 localhost:5900 >/dev/null 2>&1 &
    echo "calibre dev view is ready."
    echo "Edit the plugin, then close the viewer window: it reinstalls the plugin and reopens."
    while true; do
      calibre-customize -b "$RH_ROOT/harness/calibre/plugin" >/dev/null
      calibre-debug -r "Reader harness probe" -- "$BOOK" /tmp/annotated.epub /tmp/result.json >/tmp/calibre.log 2>&1 \
        || tail -20 /tmp/calibre.log
      ebook-viewer /tmp/annotated.epub
      sleep 1
    done
    ;;
  *)
    echo "usage: run.sh test|dev"; exit 2 ;;
esac
