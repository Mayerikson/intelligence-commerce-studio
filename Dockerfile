FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    AFFILIATE_AUDIT_LOG=/data/audit.jsonl
WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m pip install --no-cache-dir --no-deps . \
    && useradd --system --uid 10001 --create-home appuser \
    && mkdir -p /data \
    && chown appuser:appuser /data

USER 10001:10001
VOLUME ["/data"]
ENTRYPOINT ["affiliate-automation"]
CMD ["--help"]
