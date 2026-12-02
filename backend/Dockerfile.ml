FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt requirements-ml.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-ml.txt && useradd --create-home temfyla
COPY --chown=temfyla:temfyla . ./
RUN mkdir -p /app/ml/artifacts && chown -R temfyla:temfyla /app/ml/artifacts
USER temfyla
CMD ["python", "-m", "workers.forecast", "--processes", "1", "--threads", "1"]
