FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements/ requirements/

RUN pip install --no-cache-dir -r requirements/prod.txt

COPY . .

RUN chmod +x entrypoint.sh

EXPOSE 8000
