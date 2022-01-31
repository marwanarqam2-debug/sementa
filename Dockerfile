FROM python:3.12-slim
RUN pip install --no-cache-dir "uv==0.5.14"
WORKDIR /app
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN pip install -e ".[dev]" --no-dev && useradd --create-home sementa \
    && mkdir -p /data && chown sementa /data
USER sementa
ENV PATH="/app/.venv/bin:$PATH"
VOLUME /data
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD sementa --db /data/sementa.db health || exit 1
ENTRYPOINT ["sementa", "--db", "/data/sementa.db"]
CMD ["health"]
