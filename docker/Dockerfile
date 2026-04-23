FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
        netcat-traditional \
    && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 10001 gateway

WORKDIR /app

COPY gateway/requirements.txt ./gateway/requirements.txt
RUN pip install -r gateway/requirements.txt

COPY gateway/ ./gateway/

RUN mkdir -p /home/gateway/.mitmproxy \
    && chown -R gateway:gateway /home/gateway /app

USER gateway
ENV HOME=/home/gateway

EXPOSE 54079 54080

CMD ["mitmdump", "-p", "54079", "-s", "gateway/addon.py"]
