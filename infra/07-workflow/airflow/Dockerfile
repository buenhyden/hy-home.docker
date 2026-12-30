ARG AIRFLOW_VERSION=3.4.0
ARG PYTHON_VERSION=3.14
FROM apache/airflow:${AIRFLOW_VERSION}-python${PYTHON_VERSION}@sha256:ad364d4b02364d8a425405e4a52214dd557ee02e16617371758ca88fd8537743

ARG AIRFLOW_VERSION=3.4.0
ARG PYTHON_VERSION=3.14
ARG KEYCLOAK_PROVIDER_VERSION=0.13.0
ARG COMMON_COMPAT_PROVIDER_VERSION=1.23.1
ARG CELERY_PROVIDER_VERSION=3.26.0
# GHSA-9v8h-qqgm-4m35: the constraint of Airflow 3.4.0 still names 25.0.1.
ARG PYARROW_VERSION=26.0.1

USER airflow

# Preserve the upstream shell contract explicitly for pipeline failure detection.
SHELL ["/bin/bash", "-o", "pipefail", "-o", "errexit", "-o", "nounset", "-o", "nolog", "-c"]

# Public upstream constraints are retained byte-for-byte for review/provenance.
# Three direct providers and pyarrow have an explicit reviewed overlay. Resolve the complete
# dependency set against the other upstream pins, then fail on incompatibility.
COPY --chown=airflow:root infra/07-workflow/airflow/constraints-upstream-3.4.0-python3.14.txt /tmp/constraints-upstream.txt
RUN test "${AIRFLOW_VERSION}" = 3.4.0 && test "${PYTHON_VERSION}" = 3.14 && \
    echo '0521ca33b8fcf92d9cd672d25ec85fdaf95a0021116b64d193079eb334143268  /tmp/constraints-upstream.txt' | sha256sum -c - && \
    test "$(grep -c '^apache-airflow-providers-keycloak==' /tmp/constraints-upstream.txt)" = 1 && \
    sed -e "s/^apache-airflow-providers-keycloak==0.11.2$/apache-airflow-providers-keycloak==${KEYCLOAK_PROVIDER_VERSION}/" \
      -e "s/^apache-airflow-providers-common-compat==1.23.0$/apache-airflow-providers-common-compat==${COMMON_COMPAT_PROVIDER_VERSION}/" \
      -e "s/^apache-airflow-providers-celery==3.26.0$/apache-airflow-providers-celery==${CELERY_PROVIDER_VERSION}/" \
      -e "s/^pyarrow==25.0.1$/pyarrow==${PYARROW_VERSION}/" \
      /tmp/constraints-upstream.txt > /tmp/constraints-reviewed.txt && \
    pip install --no-cache-dir \
      "apache-airflow==${AIRFLOW_VERSION}" \
      "apache-airflow-providers-keycloak==${KEYCLOAK_PROVIDER_VERSION}" \
      "apache-airflow-providers-common-compat==${COMMON_COMPAT_PROVIDER_VERSION}" \
      "apache-airflow-providers-celery==${CELERY_PROVIDER_VERSION}" \
      "pyarrow==${PYARROW_VERSION}" \
      --constraint /tmp/constraints-reviewed.txt && \
    pip check && \
    python -c 'import sys; from importlib.metadata import version; assert sys.version_info[:2] == tuple(map(int, sys.argv[1].split("."))); assert version("apache-airflow") == sys.argv[2]; assert version("apache-airflow-providers-keycloak") == sys.argv[3]; assert version("apache-airflow-providers-common-compat") == sys.argv[4]; assert version("apache-airflow-providers-celery") == sys.argv[5]; assert version("pyarrow") == sys.argv[6]' \
      "${PYTHON_VERSION}" "${AIRFLOW_VERSION}" "${KEYCLOAK_PROVIDER_VERSION}" "${COMMON_COMPAT_PROVIDER_VERSION}" "${CELERY_PROVIDER_VERSION}" "${PYARROW_VERSION}"

# The supported _CMD readers call this read-only, dependency-free URI renderer.
# BuildKit gives the created bin directory the same mode, so it must be searchable.
COPY --chown=0:0 --chmod=0555 infra/07-workflow/airflow/connection_uri.py /opt/airflow/bin/connection_uri.py

# Install dependencies during image build; runtime pip changes are unsupported.
ENV _PIP_ADDITIONAL_REQUIREMENTS=
