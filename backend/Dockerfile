FROM python:3.12.13-slim

# Install system dependencies including ffmpeg for audio processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install uv by copying it from the official docker image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Copy all files first (so README.md, pyproject.toml, requirements.txt, and code are present)
COPY . .

# Install dependencies using uv into the system python environment
RUN uv pip install --system --no-cache -e .

# Expose FastAPI default port
EXPOSE 8000

# Start Uvicorn ASGI server
ENV PYTHONPATH=.
CMD ["uv", "run", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
