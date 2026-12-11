# calibre harness: the official calibre Linux build, run headless.
# The E-book viewer runs under Xvfb for screenshots and behind noVNC in dev mode.
FROM ubuntu:24.04

ARG CALIBRE_VERSION=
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

# Official installer; pass CALIBRE_VERSION to pin a release.
RUN curl -fsSL https://download.calibre-ebook.com/linux-installer.sh -o /tmp/install.sh \
 && sh /tmp/install.sh install_dir=/opt isolated=y ${CALIBRE_VERSION:+version=$CALIBRE_VERSION} \
 && rm /tmp/install.sh
ENV PATH=/opt/calibre:$PATH \
    QTWEBENGINE_CHROMIUM_FLAGS=--no-sandbox \
    QTWEBENGINE_DISABLE_SANDBOX=1

WORKDIR /rh
ENTRYPOINT ["/bin/bash", "/rh/harness/calibre/run.sh"]
CMD ["test"]
