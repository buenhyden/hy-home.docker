# Firecrawl machine API gate (SPEC-0276 TSK-0034 T03): the standard library
# plus pg8000 for the receipt ledger, installed only from hashed pure wheels.
FROM python:3.15.2-alpine@sha256:0f9552bb28711333da16915ec146f5e6bb44a7fdac9ced15dc17c2e0206346dd
COPY gate-requirements.lock /tmp/gate-requirements.lock
RUN pip install --no-cache-dir --no-deps --only-binary=:all: --require-hashes \
      -r /tmp/gate-requirements.lock \
    && rm /tmp/gate-requirements.lock
COPY firecrawl_gate.py /app/firecrawl_gate.py
USER 65534:65534
CMD ["python", "/app/firecrawl_gate.py"]
