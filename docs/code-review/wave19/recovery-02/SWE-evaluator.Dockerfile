FROM python:3.12.10-slim-bookworm@sha256:fd95fa221297a88e1cf49c55ec1828edd7c5a428187e67b5d1805692d11588db
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY pyproject.toml README.md LICENSE /opt/swebench/
COPY swebench /opt/swebench/swebench
RUN pip install --no-cache-dir /opt/swebench datasets==3.6.0 pyarrow==20.0.0 && pip check
ENV HF_HUB_DISABLE_TELEMETRY=1 PYTHON_DOTENV_DISABLED=1 PYTHONUNBUFFERED=1
WORKDIR /work
