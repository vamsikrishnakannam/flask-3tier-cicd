# syntax=docker/dockerfile:1.6

# ---------- builder ----------
# All dependencies have prebuilt wheels on PyPI for cp311-manylinux,
# so we don't need apt-get install build-essential. Smaller, faster builds.
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

COPY requirements.txt .
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt

# ---------- runtime ----------
FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/install/bin:${PATH}" \
    PYTHONPATH="/install/lib/python3.11/site-packages"

# python:3.11-slim already includes useradd/adduser via the passwd package — no apt needed.
RUN useradd --create-home --shell /bin/bash --uid 10001 appuser

COPY --from=builder /install /install

WORKDIR /app
COPY --chown=appuser:appuser app.py .

USER appuser

EXPOSE 5000

# Python-based healthcheck — no curl/wget required.
HEALTHCHECK --interval=30s --timeout=5s --start-period=25s --retries=3 \
    CMD python -c "import urllib.request,sys; \
sys.exit(0 if urllib.request.urlopen('http://localhost:5000/healthz', timeout=3).getcode()==200 else 1)" \
    || exit 1

CMD ["gunicorn", "--preload", "--bind", "0.0.0.0:5000", "--workers", "2", "--threads", "4", "--access-logfile", "-", "--error-logfile", "-", "app:app"]
