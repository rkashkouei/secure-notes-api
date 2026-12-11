FROM python:3.12-slim

WORKDIR /app

# Install dependencies first: this layer is cached until requirements change.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# Keep the SQLite file in /data so a volume can persist it.
ENV DB_PATH=/data/notes.db
RUN mkdir -p /data

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
