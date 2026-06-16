# Use slim Python base image
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir streamlit requests pandas numpy

# Copy frontend source code
COPY . .

# Expose port 3000 to match compose expectations
EXPOSE 3000

# Healthcheck for Streamlit service
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:3000')" || exit 1

# Start Streamlit served on port 3000
CMD ["streamlit", "run", "app.py", "--server.port", "3000", "--server.address", "0.0.0.0"]
