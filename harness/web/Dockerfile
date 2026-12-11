# Web reader harnesses (foliate-js, Thorium Web): Node, Vite and headless
# Chromium from the Playwright image whose version matches package.json.
FROM mcr.microsoft.com/playwright:v1.66.0-noble
RUN apt-get update \
 && apt-get install -y --no-install-recommends python3 python3-pil luajit \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /rh
ENTRYPOINT ["/bin/bash", "/rh/harness/web/run.sh"]
CMD ["test", "foliate"]
