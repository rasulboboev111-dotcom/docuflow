# Use an official Python runtime as a parent image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set work directory
WORKDIR /app

# Improve connectivity by switching to a different mirror
RUN sed -i 's/deb.debian.org/ftp.ru.debian.org/g' /etc/apt/sources.list.d/debian.sources || true

# Install system dependencies
RUN apt-get update --fix-missing || apt-get update --fix-missing || apt-get update --fix-missing && \
    apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gettext \
    postgresql-client \
    ca-certificates \
    fonts-liberation \
    fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy project
COPY . /app/

# Collect static files
# RUN python manage.py collectstatic --noinput

# Run migratons and start server (this can be moved to entrypoint.sh)
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
