"""Free, no-login YouTube channel audit. Backs /tools/youtube-channel-audit.

No AI anywhere: public YouTube Data API v3 fields plus the fixed rules in
routers/channel_audit_score.py. Costs 3 quota units per fresh audit
(channels.list + playlistItems.list + videos.list for up to 50 uploads).

Raw channel data is cached for 24h by channel ID in PublicChannelAuditCache,
and the score is computed on every request (it's cheap and pure), so changing
the niche dropdown or opening a share link never costs quota. A handle is
cached as a small alias row pointing at its channel ID, so ?c=@handle share
links are served from cache too.

Fresh fetches are limited to 20 per hour per IP (in memory, per worker: it
blunts abuse of the quota, it is not a security boundary).
"""

import datetime
import json
import os
import threading
import time

from fastapi import APIRouter, Query, Request
from fastapi.responses import JSONResponse

from database.models import SessionLocal, PublicChannelAuditCache
from routers.channel_stats_routes import _parse_input
from routers.channel_audit_score import NICHE_LABELS, parse_duration, score_channel

router = APIRouter()

_CACHE_TTL_SECONDS = 24 * 3600
_RATE_WINDOW_SECONDS = 3600
_RATE_MAX = 20
_hits: dict[str, list[float]] = {}
_hits_lock = threading.Lock()

_BAD_INPUT = "Couldn't read that. Try a URL like youtube.com/@channel or youtube.com/channel/UC..."


def _client_ip(request: Request) -> str:
    cf = request.headers.get("cf-connecting-ip", "").strip()
    if cf:
        return cf
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _allow_fresh(ip: str) -> bool:
    now = time.time()
    with _hits_lock:
        hits = [t for t in _hits.get(ip, []) if now - t < _RATE_WINDOW_SECONDS]
        if len(hits) >= _RATE_MAX:
            _hits[ip] = hits
            return False
        hits.append(now)
        _hits[ip] = hits
        if len(_hits) > 10_000:          # keep memory bounded
            for k in [k for k, v in _hits.items() if not v or now - v[-1] >= _RATE_WINDOW_SECONDS]:
                _hits.pop(k, None)
        return True


def _cache_get(key: str):
    db = SessionLocal()
    try:
        row = db.query(PublicChannelAuditCache).filter_by(cache_key=key).first()
        if not row or not row.cached_at:
            return None
        cached_at = row.cached_at
        if cached_at.tzinfo is None:
            cached_at = cached_at.replace(tzinfo=datetime.timezone.utc)
        if (datetime.datetime.now(datetime.timezone.utc) - cached_at).total_seconds() >= _CACHE_TTL_SECONDS:
            return None
        return json.loads(row.result_json)
    except Exception as e:
        print(f"[channel_audit] cache read error: {e}")
        return None
    finally:
        db.close()


def _cache_put(key: str, payload: dict):
    db = SessionLocal()
    try:
        now = datetime.datetime.now(datetime.timezone.utc)
        body = json.dumps(payload)
        row = db.query(PublicChannelAuditCache).filter_by(cache_key=key).first()
        if row:
            row.result_json = body
            row.cached_at = now
        else:
            db.add(PublicChannelAuditCache(cache_key=key, result_json=body, cached_at=now))
        db.commit()
    except Exception as e:
        print(f"[channel_audit] cache write error: {e}")
        try:
            db.rollback()
        except Exception:
            pass
    finally:
        db.close()


def _cached_raw(kind: str, value: str):
    if kind == "id":
        return _cache_get(f"id:{value}")
    alias = _cache_get(f"handle:{value.lower()}")
    if alias and alias.get("channel_id"):
        return _cache_get(f"id:{alias['channel_id']}")
    return None


def _fetch_raw(yt, kind: str, value: str):
    """Returns the raw public data dict, or None if no channel matches."""
    if kind == "id":
        resp = yt.channels().list(part="snippet,statistics,contentDetails", id=value).execute()
    else:
        resp = yt.channels().list(part="snippet,statistics,contentDetails", forHandle=value).execute()
    items = resp.get("items", [])
    if not items:
        return None
    ch = items[0]
    snip = ch.get("snippet", {})
    stats = ch.get("statistics", {})
    uploads_id = ch.get("contentDetails", {}).get("relatedPlaylists", {}).get("uploads", "")

    videos = []
    if uploads_id:
        try:
            pl = yt.playlistItems().list(part="contentDetails", playlistId=uploads_id, maxResults=50).execute()
            ids = [it["contentDetails"]["videoId"] for it in pl.get("items", [])
                   if it.get("contentDetails", {}).get("videoId")]
        except Exception as e:
            # A channel with no public uploads has no uploads playlist to read.
            # Anything else (quota, bad key) must not be cached as "no uploads".
            if "playlistNotFound" not in str(e) and "404" not in str(e):
                raise
            print(f"[channel_audit] playlist fetch failed: {e}")
            ids = []
        if ids:
            v_resp = yt.videos().list(part="snippet,statistics,contentDetails", id=",".join(ids)).execute()
            for v in v_resp.get("items", []):
                vs = v.get("snippet", {})
                st = v.get("statistics", {})
                if vs.get("liveBroadcastContent") in ("live", "upcoming"):
                    continue
                thumbs = vs.get("thumbnails", {})
                videos.append({
                    "id": v["id"],
                    "title": vs.get("title", ""),
                    "description": vs.get("description", ""),
                    "tag_count": len(vs.get("tags", []) or []),
                    "category_id": vs.get("categoryId", ""),
                    "thumbnail": (thumbs.get("medium") or thumbs.get("high") or thumbs.get("default") or {}).get("url", ""),
                    "published_at": vs.get("publishedAt", ""),
                    "duration_s": parse_duration(v.get("contentDetails", {}).get("duration", "")),
                    "views": int(st.get("viewCount", 0) or 0),
                    # Hidden likes: the field is missing, which is not the same as 0.
                    "likes": int(st["likeCount"]) if "likeCount" in st else None,
                    "comments": int(st.get("commentCount", 0) or 0),
                })

    thumbs = snip.get("thumbnails", {})
    return {
        "channel": {
            "id": ch.get("id", ""),
            "title": snip.get("title", ""),
            "handle": snip.get("customUrl", ""),
            "thumbnail": (thumbs.get("medium") or thumbs.get("default") or {}).get("url", ""),
            "country": snip.get("country", ""),
            "published_at": snip.get("publishedAt", ""),
            "subscribers": int(stats.get("subscriberCount", 0) or 0),
            "subscriberHidden": bool(stats.get("hiddenSubscriberCount", False)),
            "total_views": int(stats.get("viewCount", 0) or 0),
            "video_count": int(stats.get("videoCount", 0) or 0),
        },
        "videos": videos,
        "fetched_at": int(time.time()),
    }


def _response(raw: dict, niche):
    scored = score_channel(raw["channel"], raw["videos"], niche=niche)
    return {
        "channel": raw["channel"],
        "fetched_at": raw["fetched_at"],
        "niches": [{"key": k, "label": v} for k, v in NICHE_LABELS.items()],
        **scored,
    }


@router.get("/run")
def run_audit(request: Request,
              q: str = Query(..., min_length=1, max_length=200),
              niche: str = Query("", max_length=20)):
    """Audit a channel by URL, @handle or channel ID."""
    kind, value = _parse_input(q)
    if not kind:
        return JSONResponse({"error": _BAD_INPUT}, status_code=400)
    niche = niche.strip().lower() or None

    raw = _cached_raw(kind, value)
    if raw:
        return _response(raw, niche)

    api_key = os.getenv("YOUTUBE_API_KEY", "")
    if not api_key:
        return JSONResponse({"error": "YouTube API not configured"}, status_code=503)

    if not _allow_fresh(_client_ip(request)):
        return JSONResponse(
            {"error": "You've run 20 audits in the last hour. Try again in a little while."},
            status_code=429,
        )

    try:
        from googleapiclient.discovery import build
        yt = build("youtube", "v3", developerKey=api_key, cache_discovery=False)
        raw = _fetch_raw(yt, kind, value)
        if raw is None:
            return JSONResponse({"error": "No channel found at that URL or handle."}, status_code=404)
        _cache_put(f"id:{raw['channel']['id']}", raw)
        if kind == "handle":
            _cache_put(f"handle:{value.lower()}", {"channel_id": raw["channel"]["id"]})
        return _response(raw, niche)
    except Exception as e:
        msg = str(e)
        if "quotaExceeded" in msg or "quota" in msg.lower():
            return JSONResponse({"error": "Lookup quota reached for the day. Try again tomorrow."}, status_code=429)
        if "keyInvalid" in msg or "API key not valid" in msg:
            return JSONResponse({"error": "API misconfigured. Email support."}, status_code=503)
        print(f"[channel_audit] error: {e}")
        return JSONResponse({"error": "Couldn't audit that channel. Try a different URL or handle."}, status_code=500)
