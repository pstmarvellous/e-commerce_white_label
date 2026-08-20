# CommerceForge: Backup, Disaster Recovery & Data Retention Policy

This document defines the automated backup strategy, recovery point objectives (RPO), recovery time objectives (RTO), and disaster recovery restore procedures for **CommerceForge**.

---

## 1. Objectives & SLAs

| Metric | Target SLA | Strategy / Tooling |
|---|---|---|
| **Recovery Point Objective (RPO)** | `< 1 Hour` (Continuous WAL archiving) | PostgreSQL Continuous Archiving (pg_wal) & Daily Snapshots |
| **Recovery Time Objective (RTO)** | `< 30 Minutes` | Automated containerized restore playbooks |
| **Snapshot Retention** | 30 Days daily, 12 Months monthly | AWS S3 Lifecycle Rules / GCS Coldline |
| **Media Assets Retention** | Permanent (Versioned) | Cloudflare R2 / AWS S3 with Object Versioning |

---

## 2. Automated PostgreSQL Backup Schedule

### 2.1 Daily Automated Dump Script (`scripts/backup_db.sh`)
```bash
#!/usr/bin/env bash
set -eo pipefail

BACKUP_DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="/var/backups/postgres"
BACKUP_FILE="${BACKUP_DIR}/commerceforge_backup_${BACKUP_DATE}.sql.gz"
S3_BUCKET="s3://commerceforge-backups-production/database"

mkdir -p "${BACKUP_DIR}"

echo "[$(date)] Starting PostgreSQL database dump..."
pg_dump -h postgres -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" \
  --format=custom \
  --no-owner \
  --no-privileges \
  | gzip > "${BACKUP_FILE}"

echo "[$(date)] Backup completed: ${BACKUP_FILE} ($(du -sh ${BACKUP_FILE} | cut -f1))"

# Upload to encrypted S3 storage with SSE-KMS
if command -v aws &> /dev/null; then
    echo "[$(date)] Uploading to offsite cloud storage: ${S3_BUCKET}"
    aws s3 cp "${BACKUP_FILE}" "${S3_BUCKET}/" --sse aws:kms
fi

# Clean up local backups older than 7 days
find "${BACKUP_DIR}" -type f -name "*.sql.gz" -mtime +7 -delete
echo "[$(date)] Backup process finished successfully."
```

---

## 3. Database Restore & Recovery Procedures

### 3.1 Restoring from Full Dump
```bash
# 1. Terminate active application traffic
docker compose stop backend celery-worker

# 2. Decompress backup archive
gunzip -k /var/backups/postgres/commerceforge_backup_YYYYMMDD_HHMMSS.sql.gz

# 3. Restore schema and data using pg_restore
docker compose exec -T postgres pg_restore \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  --clean \
  --if-exists \
  --no-owner \
  /var/backups/postgres/commerceforge_backup_YYYYMMDD_HHMMSS.sql

# 4. Run any pending database migrations
docker compose run --rm backend python manage.py migrate

# 5. Restart application services
docker compose start backend celery-worker

# 6. Verify health endpoint
curl -f https://store.example.com/api/v1/health/
```

### 3.2 Point-in-Time Recovery (PITR) Drill
To perform point-in-time recovery to an exact timestamp before an incident (e.g. before an accidental data truncation):
1. Stop the PostgreSQL instance.
2. Restore base physical backup to PostgreSQL data directory.
3. Configure `recovery.signal` and `postgresql.conf`:
   ```ini
   restore_command = 'cp /var/backups/postgres/wal/%f %p'
   recovery_target_time = '2026-08-21 14:30:00 UTC'
   recovery_target_action = 'promote'
   ```
4. Start PostgreSQL container and verify target transaction recovery in logs.
5. Remove `recovery.signal` once promoted to primary.

---

## 4. Media & Static Asset Disaster Recovery

User-uploaded media (product images, catalog asset files) are stored on S3-compatible cloud object storage with:
- **Object Versioning Enabled:** Protects against accidental overwrites or file deletions.
- **Cross-Region Replication (CRR):** Real-time replication across two geographic cloud zones.
- **Immediate Local Cache Fallback:** If primary object storage is temporarily unreachable, Nginx serves cached images with `Cache-Control: public, max-age=604800`.
