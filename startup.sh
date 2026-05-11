#!/bin/bash
# Azure App Service startup script for Streamlit

# Install Python dependencies
pip install -r requirements.txt

# Run Streamlit app
# Streamlit runs on port 8501 by default
# Azure App Service maps port 8501 to the public port
streamlit run src/dashboard/app.py \
  --server.port=8501 \
  --server.address=0.0.0.0 \
  --server.enableCORS=false \
  --server.enableXsrfProtection=true
