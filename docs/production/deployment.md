# CommerceForge: Production Deployment Architecture & Guide

This document outlines the standard production deployment architecture, container topology, web server configurations, and deployment strategies for **CommerceForge**.

---

## 1. System Topology Overview

CommerceForge operates as a containerized **Modular Monolith** orchestrated via Docker Compose or Kubernetes, fronted by an Nginx reverse proxy / SSL termination layer.

```
                  +--------------------------------+
                  | Internet (Clients / Webhooks)  |
                  +---------------+----------------+
                                  |
                                  v HTTPS (Port 443 / TLS 1.3)
                  +---------------+----------------+
                  |  Nginx Reverse Proxy & Static  |
                  +---------------+----------------+
                                  |
            +---------------------+---------------------+
            | /api/*, /auth/*                           | / (HTML, JS, CSS)
            v                                           v
+------------------------+                  +------------------------+
| Gunicorn WSGI Server   |                  | Vite SPA Static Build  |
| (Django 4.2+ Monolith) |                  | (Nginx Root Asset Hub) |
+-----------+------------+                  +------------------------+
            |
    +-------+-------+-----------------------+
    |               |                       |
    v               v                       v
+-------+       +-------+               +-------+
| Post- |       | Redis | <-----------> | Celery|
| greSQL|       | (6379)| Broker/Cache  | Worker|
+-------+       +-------+               +-------+
```

---

## 2. Containerized Services & Docker Compose

### Production Service Matrix

| Service Container | Base Image / Build Target | Role & Responsibilities | Port Mappings |
|---|---|---|---|
| `reverse-proxy` | `nginx:alpine` | SSL termination, HTTP/2, static asset caching, rate-limit ingress. | `80:80`, `443:443` |
| `backend` | `infrastructure/docker/backend.Dockerfile` | Gunicorn WSGI runtime executing Django REST API (`config.wsgi`). | Internal `8000` |
| `celery-worker` | `infrastructure/docker/backend.Dockerfile` | Asynchronous worker processing notifications, WhatsApp, and background jobs. | None |
| `celery-beat` | `infrastructure/docker/backend.Dockerfile` | Periodic cron scheduler for reservation expiration and report aggregation. | None |
| `postgres` | `postgres:15-alpine` | Relational database storage with persistent volume mounting. | Internal `5432` |
| `redis` | `redis:7-alpine` | High-throughput in-memory cache and Celery message broker. | Internal `6379` |

---

## 3. Web Server & Gunicorn Configuration

### Gunicorn WSGI Server Command
```bash
gunicorn config.wsgi:application \
  --workers 4 \
  --worker-class gthread \
  --threads 4 \
  --worker-connections 1000 \
  --bind 0.0.0.0:8000 \
  --timeout 60 \
  --keep-alive 5 \
  --max-requests 10000 \
  --max-requests-jitter 1000 \
  --access-logfile - \
  --error-logfile - \
  --log-level info
```

### Production Nginx Virtual Host (`/etc/nginx/conf.d/commerceforge.conf`)
```nginx
upstream django_backend {
    server backend:8000;
    keepalive 32;
}

server {
    listen 80;
    server_name store.example.com api.example.com;
    return 301 https://$host$request_uri;
}

server {
    listen 443 ssl http2;
    server_name store.example.com api.example.com;

    ssl_certificate /etc/letsencrypt/live/example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 1d;

    # Security Headers
    add_header X-Frame-Options "DENY" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
    add_header Referrer-Policy "same-origin" always;

    # Gzip Compression
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types text/plain text/css application/json application/javascript text/xml application/xml text/javascript image/svg+xml;

    # Static & Media Assets
    location /staticfiles/ {
        alias /app/staticfiles/;
        expires 30d;
        add_header Cache-Control "public, max-age=2592000, immutable";
    }

    location /media/ {
        alias /app/media/;
        expires 7d;
        add_header Cache-Control "public, max-age=604800";
    }

    # Backend API Routing
    location /api/ {
        proxy_pass http://django_backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Request-ID $request_id;
        proxy_read_timeout 60s;
        proxy_connect_timeout 10s;
    }

    # Frontend Single Page App
    location / {
        root /usr/share/nginx/html;
        index index.html;
        try_files $uri $uri/ /index.html;
    }
}
```

---

## 4. Zero-Downtime Rolling Deployment Procedure

```bash
#!/usr/bin/env bash
set -e

echo "==> 1. Pulling latest release images..."
docker compose -f docker-compose.yml pull

echo "==> 2. Running database migrations..."
docker compose -f docker-compose.yml run --rm backend python manage.py migrate --noinput

echo "==> 3. Collecting static assets..."
docker compose -f docker-compose.yml run --rm backend python manage.py collectstatic --noinput

echo "==> 4. Reloading Celery workers..."
docker compose -f docker-compose.yml up -d --no-deps celery-worker celery-beat

echo "==> 5. Performing zero-downtime rolling restart of backend web instances..."
docker compose -f docker-compose.yml up -d --no-deps --scale backend=2 --no-recreate backend
docker compose -f docker-compose.yml up -d --no-deps backend

echo "==> 6. Verifying API health check..."
curl -f https://store.example.com/api/v1/health/ || exit 1

echo "==> Deployment successfully completed!"
```
