#!/bin/bash
# calibre harness entrypoint (runs inside the container).
#   run.sh test [--update-baselines]   annotate the sample book, check it,
#                                      then screenshot it in the E-book viewer
#   run.sh dev                         calibre on a virtual screen, viewable
#                                      at http://<host>:8704/vnc.html
set -u
MODE="${1:-test}"; shift || true
RH_ROOT=/rh
OUT=/out/calibre
BOOK="${RH_BOOK:-$RH_ROOT/fixtures/dist/sample.epub}"
W=800; H=1000
export RH_ROOT
export CALIBRE_CONFIG_DIRECTORY=/tmp/calibre-config
rm -rf "$CALIBRE_CONFIG_DIRECTORY"; mkdir -p "$CALIBRE_CONFIG_DIRECTORY" "$OUT"

# Install the plugin from the bind-mounted source folder.
calibre-customize -b "$RH_ROOT/harness/calibre/plugin" >/dev/null

case "$MODE" in
  test)
    rm -f "$OUT"/result.json "$OUT"/page.png "$OUT"/*.diff.png "$OUT"/annotated.epub
    calibre-debug -r "Reader harness probe" -- "$BOOK" "$OUT/annotated.epub" "$OUT/result.json" \
      >"$OUT/calibre.log" 2>&1
    echo "plugin exit code $?"
    if [ -f "$OUT/annotated.epub" ]; then
      # Screenshot the annotated copy in the real E-book viewer.
      xvfb-run -a -s "-screen 0 ${W}x${H}x24" bash -c "
        ebook-viewer --full-screen --open-at=toc:'Numbers on the Page' '$OUT/annotated.epub' >>'$OUT/calibre.log' 2>&1 &
        VPID=\$!
        sleep \${RH_VIEWER_WAIT:-12}
        import -window root '$OUT/page.png'
        kill \$VPID 2>/dev/null; wait \$VPID 2>/dev/null
      "
    else
      tail -30 "$OUT/calibre.log"
    fi
    exec python3 "$RH_ROOT/tools/check.py" --reader calibre --out "$OUT" "$@"
    ;;
  dev)
    Xvfb :1 -screen 0 1280x1000x24 >/dev/null 2>&1 &
    sleep 1
    export DISPLAY=:1
    x11vnc -display :1 -forever -shared -nopw -quiet >/dev/null 2>&1 &
    websockify --web /usr/share/novnc 8704 localhost:5900 >/dev/null 2>&1 &
    echo "calibre dev view: http://<this host>:8704/vnc.html"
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
