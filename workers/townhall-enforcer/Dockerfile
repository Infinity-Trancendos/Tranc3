FROM python:3.11-slim@sha256:bab1b7ef4b450c81002278d035eff85ebe394ae94df904f7a3ba14f7e16e487b
WORKDIR /app
COPY workers/townhall-enforcer/board.py workers/townhall-enforcer/rules.py workers/townhall-enforcer/worker.py ./
RUN mkdir -p /data && addgroup --system appgroup && adduser --system --ingroup appgroup appuser && chown -R appuser:appgroup /app /data
USER appuser
EXPOSE 8112
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8112/health', timeout=4).read()"
CMD ["python", "worker.py"]
