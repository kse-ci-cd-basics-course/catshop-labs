FROM python:3.12-slim AS builder
WORKDIR /install
COPY requirements.txt .
RUN pip install --prefix=/install -r requirements.txt

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY --from=builder /install /usr/local
COPY app.py .
RUN useradd -r -u 10001 appuser && mkdir -p /data && chown appuser /data
USER appuser
EXPOSE 8080
CMD ["python", "app.py"]
