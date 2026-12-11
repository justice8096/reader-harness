# calibre harness: the official calibre Linux build, run headless.
# The E-book viewer runs under Xvfb for screenshots and behind noVNC in dev mode.
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

ARG CALIBRE_VERSION=9.20.0
# SHA-256 of calibre-<version>-x86_64.txz; update both together
ARG CALIBRE_SHA256=7627722d7357a35fa5bf5524ea5f9ae2f11a08b46a9ec58d3120aa6412fa700e
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl xz-utils xdg-utils python3 python3-pil \
      xvfb xauth x11vnc novnc websockify imagemagick \
      libegl1 libopengl0 libgl1 libxcb-cursor0 libxkbcommon0 libxkbcommon-x11-0 \
      libnss3 libxcomposite1 libxdamage1 libxrandr2 libxtst6 libxi6 libasound2t64 \
      libfontconfig1 libfreetype6 libglib2.0-0t64 libdbus-1-3 libxcb-icccm4 libxcb-image0 \
      libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-xinerama0 \
      libxcb-xkb1 fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

# Official calibre build, checked against a pinned hash, unpacked to /opt/calibre.
RUN curl -fsSL -o /tmp/calibre.txz \
      "https://download.calibre-ebook.com/${CALIBRE_VERSION}/calibre-${CALIBRE_VERSION}-x86_64.txz" \
 && echo "${CALIBRE_SHA256}  /tmp/calibre.txz" | sha256sum -c - \
 && mkdir -p /opt/calibre && tar xJf /tmp/calibre.txz -C /opt/calibre \
 && rm /tmp/calibre.txz
# xdotool sizes the viewer window and dismisses the first-run welcome screen
RUN apt-get update && apt-get install -y --no-install-recommends xdotool && rm -rf /var/lib/apt/lists/*
ENV PATH=/opt/calibre:$PATH \
    QTWEBENGINE_CHROMIUM_FLAGS=--no-sandbox \
    QTWEBENGINE_DISABLE_SANDBOX=1

WORKDIR /rh
ENTRYPOINT ["/bin/bash", "/rh/harness/calibre/run.sh"]
CMD ["test"]
