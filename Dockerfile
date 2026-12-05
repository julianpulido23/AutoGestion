# Imagen multietapa de AutoGestión (Python 3.11 slim, usuario no root)
FROM python:3.11-slim AS build
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8000 DATABASE_PATH=/data/autogestion.db TZ=America/Bogota
WORKDIR /app
COPY --from=build /install /usr/local
COPY app ./app
COPY run.py wsgi.py ./
RUN useradd --create-home appuser && mkdir -p /data && chown -R appuser /data /app
USER appuser
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://localhost:{os.environ[\"PORT\"]}/api/v1/health')" || exit 1
CMD ["sh", "-c", "gunicorn wsgi:app --bind 0.0.0.0:${PORT} --workers 1 --threads 4"]
