# Firecrawl machine API gate: the standard library
# plus pg8000 for the receipt ledger, installed only from hashed pure wheels.
FROM python:3.14.11-alpine@sha256:9d944bbbe74e157fd2489f44c5217fdf29c5edde90a11f1a99626570ae0ce193
COPY gate-requirements.lock /tmp/gate-requirements.lock
RUN pip install --no-cache-dir --no-deps --only-binary=:all: --require-hashes \
      -r /tmp/gate-requirements.lock \
    && rm /tmp/gate-requirements.lock
COPY firecrawl_gate.py /app/firecrawl_gate.py
USER 65534:65534
CMD ["python", "/app/firecrawl_gate.py"]
