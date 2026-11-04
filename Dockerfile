# Use an official Python runtime as a parent image
FROM python:3.11-slim

# 1. Install system dependencies required to compile mysqlclient
RUN apt-get update && apt-get install -y \
    default-libmysqlclient-dev \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# 2. Set the working directory inside the container
WORKDIR /app

# 3. Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt gunicorn

# 4. Copy the rest of the project code
COPY . .

# 5. Collect static files (Crucial: must use the PROD settings)
RUN python manage.py collectstatic --noinput --settings=config.settings.prod

# 6. Run Gunicorn (Production WSGI server). Cloud Run injects the $PORT variable.
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 config.wsgi:application