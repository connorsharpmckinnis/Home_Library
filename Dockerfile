# Use the official Python image
FROM python:3.11-slim

# Install system dependencies for barcodes (optional but good for future)
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install 'uv' for fast dependency management
RUN pip install uv

# Copy project files
# Copy project files
COPY pyproject.toml uv.lock ./
RUN uv pip install --system -r pyproject.toml

# Copy the rest of the application
# This includes 'library.db' to seed the database with existing data
COPY . .

# Expose the port FastAPI runs on
EXPOSE 8000

# Command to run the application
# Use uvicorn directly as we installed dependencies to the system python
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]
