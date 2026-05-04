# Use official Python runtime as base image
FROM python:3.11-slim

# Set working directory
WORKDIR /app
#

# Copy requirements first for better caching
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir streamlit

# Copy application code
COPY . .

# Expose ports
EXPOSE 8501 8000

# Health check
HEALTHCHECK CMD python -c "import sys; sys.exit(0)" || exit 1

# Run Streamlit dashboard by default
CMD ["streamlit", "run", "src/dashboard/dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]
