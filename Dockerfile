FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/data/huggingface U2NET_HOME=/data/u2net
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
COPY requirements*.txt ./
ARG WITH_AI=1
RUN pip install -r requirements.txt && if [ "$WITH_AI" = "1" ]; then pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu && pip install -r requirements-ai.txt; fi
RUN useradd --create-home --uid 10001 wearly && mkdir -p /data && chown wearly:wearly /data
COPY --chown=wearly:wearly . .
USER wearly
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py collectstatic --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 1 --threads 4 --timeout 300"]
