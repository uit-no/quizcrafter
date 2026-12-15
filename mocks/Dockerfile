FROM python:3.12-slim

# Install Debian security updates the base image doesn't have yet
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies, then remove pip, which is not needed at runtime and
# carries known advisories
RUN pip install --no-cache-dir fastapi uvicorn python-multipart \
    && pip uninstall --yes pip

# Copy the mock server
COPY . .

# Run as a non-root user
RUN useradd --create-home --shell /usr/sbin/nologin mockuser \
    && chown -R mockuser:mockuser /app
USER mockuser

# Expose port
EXPOSE 8001

# Run the server
CMD ["uvicorn", "oauth_mock_server:app", "--host", "0.0.0.0", "--port", "8001"]
