FROM python:3.11-slim AS builder
WORKDIR /build
COPY pyproject.toml ./
COPY gws_cli/ ./gws_cli/
RUN pip install --no-cache-dir --target=/install .

FROM python:3.11-slim
WORKDIR /app
COPY --from=builder /install /app/site-packages
ENV PYTHONPATH=/app/site-packages
ENV PATH="/app/site-packages/bin:${PATH}"
# Convenience: a `gws` symlink so the goclaw secure_cli_run can invoke /usr/local/bin/gws
RUN ln -s /app/site-packages/bin/gws /usr/local/bin/gws || true
ENTRYPOINT ["python", "-m", "gws_cli"]
