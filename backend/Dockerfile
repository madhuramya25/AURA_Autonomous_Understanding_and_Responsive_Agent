FROM python:3.13-slim

WORKDIR /workspace

# Install essential build requirements for SQLite / bcrypt packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Install python dependencies
COPY backend/requirements.txt /workspace/backend/requirements.txt
RUN pip install --no-cache-dir -r /workspace/backend/requirements.txt

# Copy all codebase
COPY . /workspace

EXPOSE 8000

# Set python path to allow absolute imports from workspace root
ENV PYTHONPATH=/workspace

CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
