# The API and the computer vision pipeline, for a server. Built from this folder, because
# backend/ imports pipeline/ from beside it. The dashboard is hosted separately.
FROM python:3.12-slim

# MediaPipe needs the GL libraries even without a GPU.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg libgl1 libegl1 libgles2 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    CVPIPELINE_MODELS=/opt/models DEMO_DATA_DIR=/data PATH=/app/backend/.venv/bin:$PATH
WORKDIR /app/backend

COPY pipeline/ /app/pipeline/
COPY backend/ /app/backend/
RUN uv sync --frozen --no-dev
# Fetched and checked now, so the server starts without needing them from the internet.
RUN python -c "from cvpipeline.models import MODELS, ensure_model; [ensure_model(m) for m in MODELS]"

RUN useradd --uid 10001 app && install -d -o app -m 700 /data
USER app
VOLUME /data
EXPOSE 8000
# One process only: it holds the model, the queue of clips and the lock on the data.
CMD ["uvicorn", "demo_api.hosted:create_hosted_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
