# KOReader harness: the official Linux AppImage, unpacked (no FUSE needed),
# run under Xvfb. noVNC gives a browser view for dev mode.
FROM ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391

ARG KOREADER_VERSION=v2026.07.1
# SHA-256 of the x86_64 AppImage for that version; update both together
ARG KOREADER_SHA256=e60ed106cf4e824d50394a259b3aa6c46fb1daee189df73a1734e5732b5dc245
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8 LC_ALL=C.UTF-8

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates curl file xvfb xauth x11vnc novnc websockify \
      python3 python3-pil luajit fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL -o /tmp/ko.AppImage \
      "https://github.com/koreader/koreader/releases/download/${KOREADER_VERSION}/koreader-${KOREADER_VERSION}-x86_64.AppImage" \
 && echo "${KOREADER_SHA256}  /tmp/ko.AppImage" | sha256sum -c - \
 && chmod +x /tmp/ko.AppImage \
 && cd /opt && /tmp/ko.AppImage --appimage-extract >/dev/null \
 && mv /opt/squashfs-root /opt/koreader \
 && rm /tmp/ko.AppImage

# The repo is bind-mounted at /rh; results go to /out.
WORKDIR /rh
ENTRYPOINT ["/bin/bash", "/rh/harness/koreader/run.sh"]
CMD ["test"]
