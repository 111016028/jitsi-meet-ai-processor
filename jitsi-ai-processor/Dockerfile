FROM python:3.9-slim

# Install system dependencies (ffmpeg required by Whisper)
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies first for better layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Ensure recordings directory exists for volume mounting
RUN mkdir -p /recordings

EXPOSE 8501

# Start the Streamlit app
CMD ["streamlit", "run", "app_module.py", "--server.port=8501", "--server.address=0.0.0.0"]

