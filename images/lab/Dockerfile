# Build from the repository root (the exercise files live in lab*/work):
#   docker build -f images/lab/Dockerfile .
FROM python:3.12-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends socat curl postgresql-client \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir requests==2.32.3

COPY images/lab/entrypoint.sh /usr/local/bin/entrypoint.sh
# Copies of the exercises, used when /work is empty (e.g. no repo checkout).
COPY lab1-authentik/work /opt/lab/authentik
COPY lab2-logto/work /opt/lab/logto
RUN chmod +x /usr/local/bin/entrypoint.sh

WORKDIR /work
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["bash"]
