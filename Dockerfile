FROM python:3.12-slim

# Unbuffered: print() and logs show up in `docker compose logs` right away.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Dependencies first: this layer is reused until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY readlater/ readlater/

# Default command is the API; docker-compose.yml overrides it for the bot.
CMD ["uvicorn", "readlater.api:app", "--host", "0.0.0.0", "--port", "8000"]
