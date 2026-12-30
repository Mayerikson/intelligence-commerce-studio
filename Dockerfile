ARG PYTHON_BASE_IMAGE=public.ecr.aws/docker/library/python:3.12-slim
FROM ${PYTHON_BASE_IMAGE}

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AFFILIATE_AUDIT_LOG=/data/audit.jsonl \
    ICS_RUNTIME_MODE=cloud \
    ICS_CLOUD_BIND=0.0.0.0
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m pip install --no-cache-dir ".[cloud]" \
    && useradd --system --uid 10001 --create-home appuser \
    && mkdir -p /data \
    && chown appuser:appuser /data

USER 10001:10001
VOLUME ["/data"]
ENTRYPOINT ["ics-cloud-api"]
