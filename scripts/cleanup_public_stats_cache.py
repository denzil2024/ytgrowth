"""One-off: delete expired rows from public_channel_stats_cache and
public_channel_audit_cache (the free /tools/youtube-channel-audit cache,
routers/channel_audit_routes.py, same 24h TTL and same shape).

This table is DB-persisted cache for the anonymous /tools/youtube-channel-stats-
checker endpoint (routers/channel_stats_routes.py), TTL 24h
(_CACHE_TTL_SECONDS). Expired rows are already treated as a cache miss on
read (age >= TTL falls through to a fresh fetch) but nothing ever deletes
them, so the table only grows. It's currently the single largest table on
disk (160MB of ~309MB total DB size).

Deletes rows older than 24 hours. Safe: a deleted row just means the next
lookup for that channel re-fetches from YouTube (3 units: channels.list +
playlistItems.list + videos.list) instead of hitting cache, identical to
what already happens for any row past its TTL today.

Run where DATABASE_URL is set (Render shell):

    python scripts/cleanup_public_stats_cache.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from database.models import SessionLocal

TTL_HOURS = 24
BATCH_SIZE = 2000

TABLES = ("public_channel_stats_cache", "public_channel_audit_cache")


def _queries(table):
    count = text(
        f"SELECT COUNT(*) FROM {table} "
        "WHERE cached_at < NOW() - make_interval(hours => :ttl_hours)"
    )
    # Batched delete: deletes BATCH_SIZE rows per transaction instead of all at
    # once. A single DELETE across 100K+ rows on an already-full disk can fail
    # mid-transaction (SSL EOF / connection drop), confirmed on the stats table
    # 2026-10-06. Small batches keep each transaction's WAL footprint small.
    delete = text(
        f"DELETE FROM {table} "
        "WHERE cache_key IN ("
        f"  SELECT cache_key FROM {table} "
        "  WHERE cached_at < NOW() - make_interval(hours => :ttl_hours) "
        "  LIMIT :batch_size"
        ")"
    )
    return count, delete


def clean(db, table):
    count_q, delete_q = _queries(table)
    total = db.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
    expired = db.execute(count_q, {"ttl_hours": TTL_HOURS}).scalar()
    print(f"[{table}] total rows: {total}, expired (older than {TTL_HOURS}h): {expired}")
    if expired == 0:
        print("  nothing to delete.")
        return
    deleted_total = 0
    while True:
        result = db.execute(delete_q, {"ttl_hours": TTL_HOURS, "batch_size": BATCH_SIZE})
        db.commit()
        n = result.rowcount
        deleted_total += n
        print(f"  deleted batch of {n} (running total: {deleted_total})")
        if n == 0:
            break
    remaining = db.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
    print(f"  deleted {deleted_total}; remaining rows: {remaining}")


def main():
    db = SessionLocal()
    try:
        for table in TABLES:
            try:
                clean(db, table)
            except Exception as e:
                # e.g. the audit table doesn't exist yet on an old database
                db.rollback()
                print(f"[{table}] skipped: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
