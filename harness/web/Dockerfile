# Web reader harnesses (foliate-js, Thorium Web): Node, Vite and headless
# Chromium from the Playwright image whose version matches package.json.
FROM mcr.microsoft.com/playwright:v1.66.0-noble@sha256:34fd38488e4367bb217f88795119f8f07eb2822ee8684d7f24d3430945319bbe
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pil luajit git ca-certificates \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /rh
ENTRYPOINT ["/bin/bash", "/rh/harness/web/run.sh"]
CMD ["test", "foliate"]
