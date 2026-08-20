# CommerceForge: Production Operations & Runbooks

This guide provides operational runbooks, maintenance procedures, incident management playbooks, and administrative tasks for maintaining **CommerceForge** in production.

---

## 1. Routine Operational Commands

### 1.1 Management Commands
```bash
# Enter Django interactive shell in production container
docker compose exec backend python manage.py shell

# Sync default roles and permissions
docker compose exec backend python manage.py shell -c "from apps.authorization.services import sync_default_roles_and_permissions; sync_default_roles_and_permissions()"

# Initialize / verify store settings
docker compose exec backend python manage.py shell -c "from apps.store.services import get_active_store; print(get_active_store().name)"

# Inspect active Celery workers and queued tasks
docker compose exec backend celery -A config inspect active
docker compose exec backend celery -A config inspect ping
```

### 1.2 Cache Management
```bash
# Connect to Redis CLI
docker compose exec redis redis-cli

# Flush specific cache key patterns (e.g. store configuration or catalog)
docker compose exec backend python manage.py shell -c "from django.core.cache import cache; cache.delete_pattern('store_config:*')"

# Complete cache eviction (Use caution in peak traffic)
docker compose exec redis redis-cli FLUSHDB
```

---

## 2. Secrets & Certificate Rotation Runbook

### 2.1 Rotating JWT Secret Keys
1. Generate new 64-character random string:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(64))"
   ```
2. Update `SECRET_KEY` in environment manager (e.g. AWS Secrets Manager, Vault, or `.env.production`).
3. Note: Existing user JWT access tokens will expire naturally within 60 minutes. To force immediate token invalidation across all active sessions, purge the token blacklist table:
   ```bash
   docker compose exec backend python manage.py flushexpiredtokens
   ```

### 2.2 Rotating Payment Gateway Webhook Secrets
1. In the Paystack/Stripe Merchant Dashboard, create the new webhook signing secret.
2. Update `PAYSTACK_SECRET_KEY` or `STRIPE_WEBHOOK_SECRET` in production configuration.
3. Restart backend web and worker instances:
   ```bash
   docker compose restart backend celery-worker
   ```
4. Verify webhook signature receipt in `WebhookEventLog`:
   ```bash
   docker compose exec backend python manage.py shell -c "from apps.payments.models import WebhookEvent; print(WebhookEvent.objects.order_by('-created_at')[:5].values('provider', 'event_type', 'status', 'created_at'))"
   ```

---

## 3. Incident Management & Disaster Runbooks

### 3.1 High Database Connection Utilization
- **Symptom:** API returns 500 errors; logs show `django.db.utils.OperationalError: FATAL: remaining connection slots are reserved`.
- **Mitigation:**
  1. Verify `CONN_MAX_AGE=60` is enabled in `production.py` to prevent connection churn.
  2. Inspect running long transactions:
     ```sql
     SELECT pid, age(clock_timestamp(), query_start), usename, query, state 
     FROM pg_stat_activity 
     WHERE state != 'idle' AND query_start < now() - interval '30 seconds';
     ```
  3. Terminate runaway locked transactions:
     ```sql
     SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid = <RUNAWAY_PID>;
     ```

### 3.2 Celery Worker Task Queue Backlog
- **Symptom:** WhatsApp and email notifications delayed; order confirmation emails take minutes to arrive.
- **Mitigation:**
  1. Inspect queue length:
     ```bash
     docker compose exec redis redis-cli LLEN celery
     ```
  2. Scale worker processes horizontally:
     ```bash
     docker compose up -d --scale celery-worker=4 celery-worker
     ```
  3. Purge failed task dead letters if necessary.

### 3.3 Payment Gateway Webhook Down / Ingestion Failure
- **Symptom:** Orders remain in `PAYMENT_PENDING` after customer completed payment at checkout.
- **Mitigation:**
  1. Check incoming webhook audit logs:
     ```bash
     docker compose exec backend python manage.py shell -c "from apps.payments.models import WebhookEvent; print(WebhookEvent.objects.filter(status='FAILED')[:10].values('event_id', 'processing_error'))"
     ```
  2. For orders with confirmed payments at gateway, trigger authoritative server-to-server reconciliation:
     ```bash
     docker compose exec backend python manage.py shell -c "from apps.payments.services import verify_and_confirm_payment; verify_and_confirm_payment(reference='<PAYMENT_REFERENCE>')"
     ```
