# KOReader harness: the official Linux AppImage, unpacked (no FUSE needed),
# run under Xvfb. noVNC gives a browser view for dev mode.
FROM ubuntu:24.04

ARG KOREADER_VERSION=v2026.07.1
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl file xvfb xauth x11vnc novnc websockify \
      python3 python3-pil luajit fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /tmp/ko.AppImage \
      "https://github.com/koreader/koreader/releases/download/${KOREADER_VERSION}/koreader-${KOREADER_VERSION}-x86_64.AppImage" \
 && chmod +x /tmp/ko.AppImage \
 && cd /opt && /tmp/ko.AppImage --appimage-extract >/dev/null \
 && mv /opt/squashfs-root /opt/koreader \
 && rm /tmp/ko.AppImage

# The repo is bind-mounted at /rh; results go to /out.
WORKDIR /rh
ENTRYPOINT ["/bin/bash", "/rh/harness/koreader/run.sh"]
CMD ["test"]
