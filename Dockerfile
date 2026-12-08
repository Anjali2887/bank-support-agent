# Chapter 7: package the agent so it runs the same on any machine.
FROM python:3.12-slim

# Don't run as root inside the container.
RUN useradd --create-home appuser
WORKDIR /app

# Install dependencies first: Docker caches this layer until requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chown -R appuser /app
USER appuser

# Hosts like Render tell the app which port to use in $PORT.
ENV PORT=8000
EXPOSE 8000

# Build the policy store, then start the web service.
CMD ["sh", "-c", "python rag_ingest.py && uvicorn app:app --host 0.0.0.0 --port $PORT"]
