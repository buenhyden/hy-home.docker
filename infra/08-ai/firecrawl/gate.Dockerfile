# Firecrawl machine API gate: the standard library
# plus pg8000 for the receipt ledger, installed only from hashed pure wheels.
FROM python:3.15.3-alpine@sha256:13776e2caf0d34b5e76aedb7cec8682d4912b694e2cfda15ec7391124c1d211b
COPY gate-requirements.lock /tmp/gate-requirements.lock
RUN pip install --no-cache-dir --no-deps --only-binary=:all: --require-hashes \
      -r /tmp/gate-requirements.lock \
    && rm /tmp/gate-requirements.lock
COPY firecrawl_gate.py /app/firecrawl_gate.py
USER 65534:65534
CMD ["python", "/app/firecrawl_gate.py"]
