# Firecrawl machine API gate (SPEC-0276 TSK-0034 T03): the standard library
# plus pg8000 for the receipt ledger, installed only from hashed pure wheels.
FROM python:3.15.3-alpine@sha256:ea999940db7b53a00bca06859e4f9e029f432f6c9a30a5138ef3a6e74925d568
COPY gate-requirements.lock /tmp/gate-requirements.lock
RUN pip install --no-cache-dir --no-deps --only-binary=:all: --require-hashes \
      -r /tmp/gate-requirements.lock \
    && rm /tmp/gate-requirements.lock
COPY firecrawl_gate.py /app/firecrawl_gate.py
USER 65534:65534
CMD ["python", "/app/firecrawl_gate.py"]
