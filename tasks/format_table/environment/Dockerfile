FROM python:3.11-slim

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends git less \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Repository at the recorded base commit (all existing tests pass here).
RUN git clone https://github.com/pallets/click.git . \
 && git checkout --quiet 08b803cf32ceb2ae6a772c62d5da42757a897d44 \
 && test "$(git rev-parse HEAD)" = "08b803cf32ceb2ae6a772c62d5da42757a897d44"

RUN pip install --no-cache-dir -e . pytest
