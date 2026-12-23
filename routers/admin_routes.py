"""Internal admin: at-a-glance counts + recent signups + top users.

Gated by ADMIN_EMAILS (comma-separated env var). Returns 403 to anyone whose
session email isn't on that list. No state mutations — read-only summary.
"""

import os
import datetime
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from sqlalchemy import func, desc

from database.models import (
    SessionLocal,
    UserAccount,
    UserSubscription,
    ChannelRegistry,
)
from routers.auth import get_session

router = APIRouter()


def _admin_emails() -> set[str]:
    raw = os.environ.get("ADMIN_EMAILS", "")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def _is_admin(request: Request) -> tuple[bool, str]:
    session_id = request.session.get("session_id")
    user_data, _ = get_session(session_id)
    if not user_data:
        return False, ""
    email = (user_data.get("email") or "").lower()
    if not email:
        return False, ""
    return email in _admin_emails(), email


@router.get("/me")
def admin_me(request: Request):
    is_admin, _ = _is_admin(request)
    return JSONResponse({"is_admin": is_admin})


@router.get("/overview")
def admin_overview(request: Request):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)

    try:
        return _build_overview()
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[admin/overview] error: {e}\n{tb}")
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)


def _ensure_utm_columns():
    """Idempotently add the utm_* + country columns to user_accounts."""
    from sqlalchemy import text
    from database.models import engine
    cols = ("utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term", "country")
    try:
        with engine.connect() as conn:
            for c in cols:
                try:
                    conn.execute(text(f"ALTER TABLE user_accounts ADD COLUMN {c} TEXT"))
                    conn.commit()
                except Exception:
                    try: conn.rollback()
                    except Exception: pass
    except Exception as e:
        print(f"[admin] _ensure_utm_columns skipped: {e}")


def _build_overview():
    _ensure_utm_columns()
    db = SessionLocal()
    try:
        now             = datetime.datetime.utcnow()
        week_ago        = now - datetime.timedelta(days=7)
        prev_week_start = now - datetime.timedelta(days=14)

        # ── Headline counts ──────────────────────────────────────────────
        total_users = db.query(func.count(UserAccount.email)).scalar() or 0

        signups_7d = db.query(func.count(UserAccount.email)).filter(
            UserAccount.created_at >= week_ago,
        ).scalar() or 0

        signups_prev_7d = db.query(func.count(UserAccount.email)).filter(
            UserAccount.created_at >= prev_week_start,
            UserAccount.created_at <  week_ago,
        ).scalar() or 0

        # Paid = any subscription whose plan isn't free / pack / null. Count distinct
        # owner emails so multi-channel paid users aren't double-counted.
        paid_subs = db.query(UserSubscription).filter(
            UserSubscription.plan.notin_(["free", "pack", None]),
            UserSubscription.status == "active",
        ).all()
        paid_emails: set[str] = set()
        for sub in paid_subs:
            ch = db.query(ChannelRegistry).filter_by(channel_id=sub.channel_id).first()
            if ch and ch.owner_email:
                paid_emails.add(ch.owner_email.lower())
        paid_users = len(paid_emails)
        free_users = max(0, total_users - paid_users)
        conv_pct   = round(paid_users / total_users * 100, 1) if total_users else 0.0

        # Active = channels with last_audit_at in the last 7 days. Counts
        # distinct owner emails to match the user-centric framing.
        active_channels = db.query(ChannelRegistry).filter(
            ChannelRegistry.last_audit_at >= week_ago,
            ChannelRegistry.is_active == True,  # noqa: E712
        ).all()
        active_emails = {c.owner_email.lower() for c in active_channels if c.owner_email}
        active_7d     = len(active_emails)

        # ── Plan breakdown (subscriptions table) ─────────────────────────
        plan_rows = (
            db.query(UserSubscription.plan, func.count(UserSubscription.channel_id))
              .group_by(UserSubscription.plan)
              .all()
        )
        plan_breakdown = [{"plan": p or "free", "count": int(c)} for p, c in plan_rows]
        plan_breakdown.sort(key=lambda r: -r["count"])

        # ── UTM source breakdown (account-level) ─────────────────────────
        utm_rows = (
            db.query(UserAccount.utm_source, func.count(UserAccount.email))
              .filter(UserAccount.utm_source.isnot(None))
              .filter(UserAccount.utm_source != "")
              .group_by(UserAccount.utm_source)
              .all()
        )
        utm_breakdown = [{"source": s, "count": int(c)} for s, c in utm_rows]
        utm_breakdown.sort(key=lambda r: -r["count"])

        direct_count = db.query(func.count(UserAccount.email)).filter(
            (UserAccount.utm_source.is_(None)) | (UserAccount.utm_source == "")
        ).scalar() or 0
        if direct_count:
            utm_breakdown.append({"source": "(direct)", "count": int(direct_count)})

        # ── Country breakdown ────────────────────────────────────────────
        country_rows = (
            db.query(UserAccount.country, func.count(UserAccount.email))
              .filter(UserAccount.country.isnot(None))
              .filter(UserAccount.country != "")
              .group_by(UserAccount.country)
              .all()
        )
        country_breakdown = [{"country": c, "count": int(n)} for c, n in country_rows]
        country_breakdown.sort(key=lambda r: -r["count"])
        known_country_count = sum(r["count"] for r in country_breakdown)
        unknown_country_count = max(0, int(total_users) - known_country_count)

        # ── Recent signups ───────────────────────────────────────────────
        recent_rows = (
            db.query(UserAccount)
              .order_by(desc(UserAccount.created_at))
              .limit(40)
              .all()
        )
        recent_signups = []
        for ua in recent_rows:
            ch = db.query(ChannelRegistry).filter_by(
                owner_email=ua.email, is_active=True,
            ).order_by(ChannelRegistry.connected_at.asc()).first()
            sub = None
            if ch:
                sub = db.query(UserSubscription).filter_by(channel_id=ch.channel_id).first()
            recent_signups.append({
                "email":             ua.email,
                "display_name":      ua.display_name or "",
                "profile_picture":   ua.profile_picture or "",
                "channel_name":      ch.channel_name      if ch else "",
                "channel_thumbnail": ch.channel_thumbnail if ch else "",
                "subscribers":       int(ch.subscribers or 0) if ch else 0,
                "plan":              (sub.plan if sub else "free") or "free",
                "monthly_used":      int(sub.monthly_used or 0)      if sub else 0,
                "monthly_allowance": int(sub.monthly_allowance or 0) if sub else 0,
                "utm_source":        ua.utm_source or "",
                "utm_medium":        ua.utm_medium or "",
                "utm_campaign":      ua.utm_campaign or "",
                "created_at":        ua.created_at.isoformat() if ua.created_at else None,
            })

        # ── Top users by current-month usage ─────────────────────────────
        top_subs = (
            db.query(UserSubscription)
              .filter(UserSubscription.monthly_used > 0)
              .order_by(desc(UserSubscription.monthly_used))
              .limit(10)
              .all()
        )
        top_users = []
        for sub in top_subs:
            ch = db.query(ChannelRegistry).filter_by(channel_id=sub.channel_id).first()
            if not ch:
                continue
            top_users.append({
                "channel_id":        sub.channel_id,
                "channel_name":      ch.channel_name      or "",
                "channel_thumbnail": ch.channel_thumbnail or "",
                "subscribers":       int(ch.subscribers or 0),
                "owner_email":       ch.owner_email       or "",
                "plan":              sub.plan or "free",
                "monthly_used":      int(sub.monthly_used or 0),
                "monthly_allowance": int(sub.monthly_allowance or 0),
                "last_audit_at":     ch.last_audit_at.isoformat() if ch.last_audit_at else None,
            })

        # ── Monthly signups, full history ─────────────────────────────────
        # Powers the growth-rate view external reporting asks for (e.g. an
        # acquisition listing). Grouped in Python, not SQL date functions,
        # so it works identically on SQLite (dev) and Postgres (prod).
        all_created = (
            db.query(UserAccount.created_at)
              .filter(UserAccount.created_at.isnot(None))
              .order_by(UserAccount.created_at.asc())
              .all()
        )
        month_counts: dict[str, int] = {}
        for (created,) in all_created:
            key = created.strftime("%Y-%m")
            month_counts[key] = month_counts.get(key, 0) + 1
        monthly_signups = []
        cumulative = 0
        for month in sorted(month_counts.keys()):
            cumulative += month_counts[month]
            monthly_signups.append({
                "month":      month,
                "signups":    month_counts[month],
                "cumulative": cumulative,
            })

        return JSONResponse({
            "stats": {
                "total_users":      int(total_users),
                "paid_users":       int(paid_users),
                "free_users":       int(free_users),
                "conversion_pct":   conv_pct,
                "signups_7d":       int(signups_7d),
                "signups_prev_7d":  int(signups_prev_7d),
                "signups_trend":    int(signups_7d) - int(signups_prev_7d),
                "active_7d":        int(active_7d),
            },
            "plan_breakdown":    plan_breakdown,
            "utm_breakdown":     utm_breakdown,
            "country_breakdown":         country_breakdown,
            "unknown_country_count":     unknown_country_count,
            "recent_signups":    recent_signups,
            "top_users":         top_users,
            "monthly_signups":   monthly_signups,
            "generated_at":      now.isoformat(),
        })
    finally:
        db.close()


# ── Niche pool warmer (admin-only) ──────────────────────────────────────────
# Manually fire the SEO Studio cache pre-warmer outside its nightly cron.
# Useful right after a quota bump lands so you can warm the pool immediately
# instead of waiting for 04:00 UTC.
#
#   GET /admin/warm-niches            — fires a single batch (~20 niches, ~2K units)
#
# The warmer itself respects YT_QUOTA_PAUSED — if the kill-switch is on,
# it logs and exits without spending quota.
@router.get("/warm-niches")
def admin_warm_niches(request: Request):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)
    try:
        from app.niche_warmer import warm_pool, WARM_PER_RUN
        import threading
        threading.Thread(target=warm_pool, daemon=True).start()
        return JSONResponse({
            "ok": True,
            "message": f"Niche warmer started in background. Up to {WARM_PER_RUN} niches will refresh (~{WARM_PER_RUN * 100} units). Check Railway logs for [niche_warmer] entries.",
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


# ── Search popularity report (admin-only) ───────────────────────────────────
# Show the top YouTube-search queries your users have actually run, ranked
# by hit_count. Read-only — useful for understanding which niches matter,
# and confirming the warmer is refreshing the right rows.
#
#   GET /admin/search-popularity?limit=50
@router.get("/search-popularity")
def admin_search_popularity(request: Request, limit: int = 50):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)

    from database.models import YoutubeSearchCache
    limit = max(1, min(int(limit or 50), 500))

    db = SessionLocal()
    try:
        rows = (
            db.query(YoutubeSearchCache)
              .filter(YoutubeSearchCache.cache_key.like("seo:%"))
              .order_by(YoutubeSearchCache.hit_count.desc())
              .limit(limit)
              .all()
        )
        out = []
        for r in rows:
            out.append({
                "query":        r.original_query or r.cache_key,
                "hit_count":    int(r.hit_count or 0),
                "last_hit_at":  r.last_hit_at.isoformat() if r.last_hit_at else None,
                "cached_at":    r.cached_at.isoformat() if r.cached_at else None,
            })
        return JSONResponse({
            "total_rows":     db.query(YoutubeSearchCache).count(),
            "showing":        len(out),
            "top_searches":   out,
        })
    finally:
        db.close()


# ── Plan toggle (admin-only) ────────────────────────────────────────────────
# Flip a user's subscription plan from the browser for one-off paywall QA
# without touching the database directly. Updates user_subscriptions.plan;
# Paddle billing is unaffected (the plan column is local state only).
#
#   GET /admin/set-plan?email=user@example.com&plan=free
#   GET /admin/set-plan?email=user@example.com&plan=pro
#
# Returns the row's previous and new plan so you can roll back.
@router.get("/set-plan")
def admin_set_plan(request: Request, email: str = "", plan: str = ""):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)
    email = (email or "").strip().lower()
    plan  = (plan or "").strip().lower()
    if not email or not plan:
        return JSONResponse({"error": "email and plan are required"}, status_code=400)

    db = SessionLocal()
    try:
        rows = db.query(UserSubscription).filter(
            func.lower(UserSubscription.email) == email,
        ).all()
        if not rows:
            return JSONResponse({"error": f"No subscription found for {email}"}, status_code=404)
        previous = [{"channel_id": r.channel_id, "plan": r.plan} for r in rows]
        for r in rows:
            r.plan = plan
        db.commit()
        return JSONResponse({
            "ok": True,
            "email": email,
            "new_plan": plan,
            "rows_updated": len(rows),
            "previous": previous,
        })
    except Exception as e:
        db.rollback()
        return JSONResponse({"error": str(e)}, status_code=500)
    finally:
        db.close()


# ── Email send tester (admin-only) ──────────────────────────────────────────
# Hit this from a browser after logging in as an admin to send yourself a
# real welcome email through the live Resend integration. Useful for QA on
# template changes without needing to create a brand-new Google account each
# time.
#
#   GET /admin/test-welcome?to=you@example.com&kind=immediate
#   GET /admin/test-welcome?to=you@example.com&kind=audit
@router.get("/test-welcome")
def admin_test_welcome(request: Request, to: str = "", kind: str = "immediate"):
    is_admin, admin_email = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)

    target = (to or admin_email or "").strip()
    if not target or "@" not in target:
        return JSONResponse({"error": "missing or invalid 'to' query param"}, status_code=400)

    try:
        if kind == "immediate":
            from app.welcome_immediate import send_welcome_immediate
            send_welcome_immediate(
                email=target,
                display_name="Denzil Otieno",
                channel_id=None,
                channel_name="YTGrowth Test Channel",
            )
            return JSONResponse({"ok": True, "kind": "immediate", "to": target})

        if kind == "audit":
            # Inline send so we can use a synthetic top_action and bypass the
            # idempotency guard in app/welcome_email.py (which is tied to a
            # real channel_id). Mirrors the same sender for a faithful test.
            from app.email_templates.welcome import build_email
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            text, html = build_email(
                first_name="Denzil",
                channel_name="YTGrowth Test Channel",
                top_action="Move your Tuesday upload to before 10am - your last 3 best weeks all started that way.",
                dashboard_url=f"{base_url}/dashboard",
                unsubscribe_url=f"{base_url}/email/unsubscribe?token=test",
            )
            _resend.Emails.send({
                "from":     "Denzil from YTGrowth <hello@ytgrowth.io>",
                "to":       [target],
                "subject":  "Your YTGrowth audit is ready",
                "html":     html,
                "text":     text,
                "reply_to": "hello@ytgrowth.io",
            })
            return JSONResponse({"ok": True, "kind": "audit", "to": target})

        if kind == "weekly":
            from app.email_templates.weekly_report import build_email
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            sample = {
                "channelName":       "YTGrowth Test Channel",
                "reportTitle":       "Your week on YouTube — May 3",
                "weeklySummary":     "Views were up this week, driven mostly by your Tuesday upload which is trending in the top 10% of your niche. Posting cadence stayed consistent at 3 videos.",
                "biggestWin":        "Your tutorial on keyword research hit 8,200 views in 48 hours — 4x your weekly average. CTR was 6.1%, which is well above your channel baseline of 3.8%.",
                "watchOut":          "Subscriber growth slowed compared to last week despite higher views. This usually means your CTAs are being skipped. Worth reviewing the end screen on your last 3 uploads.",
                "priorityAction":    "Add a verbal CTA at the 40% mark of your next video. Your retention data shows viewers are dropping off at 38% before your current end-screen CTA appears.",
                "motivationalClose": "Solid week overall. The data is pointing in the right direction. Keep going.",
                "metrics": {
                    "subscribers": {"value": 12400, "delta": 320,  "direction": "up"},
                    "weeklyViews": {"value": 48200, "delta": 1200, "direction": "up"},
                    "avgCtr":      {"value": 4.2,   "delta": 0.3,  "direction": "up"},
                    "channelScore":{"value": 71,    "delta": 2,    "direction": "up"},
                },
            }
            text, html = build_email(
                sample, "test-token", base_url
            )
            _resend.Emails.send({
                "from":     "Denzil from YTGrowth <reports@ytgrowth.io>",
                "to":       [target],
                "subject":  sample["reportTitle"],
                "html":     html,
                "text":     text,
                "reply_to": "hello@ytgrowth.io",
            })
            return JSONResponse({"ok": True, "kind": "weekly", "to": target})

        if kind == "reengagement":
            from app.email_templates.reengagement import build_email
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            text, html = build_email(
                first_name="Denzil",
                channel_name="YTGrowth Test Channel",
                top_action="Move your Tuesday upload to before 10am - your last 3 best weeks all started that way.",
                priority_actions_count=5,
                dashboard_url=f"{base_url}/dashboard",
                unsubscribe_url=f"{base_url}/email/unsubscribe?token=test",
            )
            _resend.Emails.send({
                "from":     "Denzil from YTGrowth <hello@ytgrowth.io>",
                "to":       [target],
                "subject":  "Your channel insights are waiting",
                "html":     html,
                "text":     text,
                "reply_to": "hello@ytgrowth.io",
            })
            return JSONResponse({"ok": True, "kind": "reengagement", "to": target})

        if kind == "milestone":
            from app.email_templates.milestone_unlock import build_email_html, _fmt_num
            import resend as _resend
            import datetime
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            # Sample: 1,000 subscribers milestone
            category = request.query_params.get("category", "subs")
            tier     = int(request.query_params.get("tier", "1000"))
            today    = datetime.datetime.utcnow().strftime("%-d %B %Y") if hasattr(datetime.datetime, "strftime") else "3 May 2026"
            html = build_email_html(
                channel_name="YTGrowth Test Channel",
                channel_thumbnail=None,
                category=category,
                tier=tier,
                achieved_date=today,
                dashboard_url=f"{base_url}/dashboard",
                unsubscribe_url=f"{base_url}/email/unsubscribe?token=test",
                base_url=base_url,
            )
            verb_map = {"subs": "subscribers", "views": "total views", "watch_hours": "watch hours", "uploads": "uploads"}
            verb = verb_map.get(category, "milestones")
            _resend.Emails.send({
                "from":    "YTGrowth <milestones@ytgrowth.io>",
                "to":      [target],
                "subject": f"You just hit {_fmt_num(tier)} {verb} on YouTube",
                "html":    html,
            })
            return JSONResponse({"ok": True, "kind": "milestone", "category": category, "tier": tier, "to": target})

        if kind == "topup":
            from app.email_templates.topup_offer import build_email
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            # Allow overriding usage via query params for visual QA
            used      = int(request.query_params.get("used", "3"))
            allowance = int(request.query_params.get("allowance", "3"))
            text, html = build_email(
                first_name="Denzil",
                monthly_used=used,
                monthly_allowance=allowance,
                pricing_url=f"{base_url}/#pricing",
                unsubscribe_url=f"{base_url}/email/unsubscribe?token=test",
            )
            _resend.Emails.send({
                "from":     "Denzil from YTGrowth <hello@ytgrowth.io>",
                "to":       [target],
                "subject":  "30% off your first 2 months on YTGrowth",
                "html":     html,
                "text":     text,
                "reply_to": "hello@ytgrowth.io",
            })
            return JSONResponse({"ok": True, "kind": "topup", "to": target, "used": used, "allowance": allowance})

        if kind == "plan_change":
            from app.email_templates.plan_change import build_email
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            text, html = build_email(
                first_name="Denzil",
                dashboard_url=f"{base_url}/dashboard",
                unsubscribe_url=f"{base_url}/email/unsubscribe?token=test",
            )
            _resend.Emails.send({
                "from":     "Denzil from YTGrowth <hello@ytgrowth.io>",
                "to":       [target],
                "subject":  "A change to your free YTGrowth plan",
                "html":     html,
                "text":     text,
                "reply_to": "hello@ytgrowth.io",
            })
            return JSONResponse({"ok": True, "kind": "plan_change", "to": target})

        if kind == "nurture":
            # Free-to-paid nurture sequence. Sends all 7 by default; pass
            # ?n=<1-7> to send just one. Mirrors the live sender (denzil@).
            #   GET /admin/test-welcome?to=you@example.com&kind=nurture
            #   GET /admin/test-welcome?to=you@example.com&kind=nurture&n=6
            from app.email_templates.nurture import OFFSET_DAYS, build_email
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")
            n_param = request.query_params.get("n", "").strip()
            numbers = [int(n_param)] if n_param.isdigit() else sorted(OFFSET_DAYS.keys())
            sent = []
            for n in numbers:
                if n not in OFFSET_DAYS:
                    continue
                subject, text, html = build_email(
                    n,
                    first_name="Denzil",
                    pricing_url="https://ytgrowth.io/pricing",
                    dashboard_url=f"{base_url}/dashboard",
                    unsubscribe_url=f"{base_url}/email/unsubscribe?token=test",
                )
                _resend.Emails.send({
                    "from":     "Denzil from YTGrowth <denzil@ytgrowth.io>",
                    "to":       [target],
                    "subject":  f"[TEST] {subject}",
                    "html":     html,
                    "text":     text,
                    "reply_to": "denzil@ytgrowth.io",
                })
                sent.append(n)
            return JSONResponse({"ok": True, "kind": "nurture", "to": target, "sent": sent})

        return JSONResponse({"error": "kind must be 'immediate', 'audit', 'weekly', 'reengagement', 'milestone', 'topup', 'plan_change', or 'nurture'"}, status_code=400)
    except Exception as e:
        import traceback
        tb = traceback.format_exc()
        print(f"[admin/test-welcome] error: {e}\n{tb}")
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)


@router.get("/broadcast-plan-change")
def broadcast_plan_change(request: Request, dry_run: int = 1, limit: int = 0):
    """One-off 2026-05-18 free-plan-change announcement.

    SAFE BY DEFAULT: dry_run=1 (the default) sends nothing — it only
    counts who would receive it. Pass dry_run=0 to actually send.

    Recipients: free-plan users only, deduped by email, excluding anyone
    unsubscribed or already sent (plan_change_email_sent_at). Idempotent —
    re-running after a crash resumes without double-emailing.
    """
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)

    import secrets
    from database.models import UserEmailPreferences
    base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")

    db = SessionLocal()
    sent = 0
    skipped_paid = 0
    skipped_unsub = 0
    skipped_already = 0
    skipped_dupe = 0
    failed = 0
    sample: list[str] = []
    seen_emails: set[str] = set()

    try:
        if not dry_run:
            import resend as _resend
            _resend.api_key = os.environ.get("RESEND_API_KEY", "")
            from app.email_templates.plan_change import build_email

        prefs = db.query(UserEmailPreferences).all()
        for pref in prefs:
            email = (pref.email or "").strip()
            if not email or "@" not in email:
                continue
            email_l = email.lower()

            # Plan gate — only users actually affected by the change.
            sub = db.query(UserSubscription).filter_by(channel_id=pref.channel_id).first()
            plan = (sub.plan if sub else "free") or "free"
            if plan != "free":
                skipped_paid += 1
                continue

            # Respect unsubscribe (unless they later resubscribed).
            if pref.unsubscribed_at and not (
                pref.resubscribed_at and pref.resubscribed_at > pref.unsubscribed_at
            ):
                skipped_unsub += 1
                continue

            # Idempotency — never send twice to the same person.
            if pref.plan_change_email_sent_at:
                skipped_already += 1
                seen_emails.add(email_l)
                continue
            if email_l in seen_emails:
                # Same person, another free channel — mark this row sent so
                # future runs skip it, but don't email them again.
                skipped_dupe += 1
                if not dry_run:
                    pref.plan_change_email_sent_at = datetime.datetime.utcnow()
                    db.commit()
                continue

            if dry_run:
                seen_emails.add(email_l)
                sent += 1
                if len(sample) < 10:
                    u = email.split("@")
                    sample.append((u[0][:3] + "***@" + u[1]) if len(u) == 2 else "***")
                if limit and sent >= limit:
                    break
                continue

            # ── real send ──
            try:
                if not pref.unsubscribe_token:
                    pref.unsubscribe_token = secrets.token_urlsafe(32)
                    db.commit()
                acct = db.query(UserAccount).filter_by(email=email).first()
                dn = (acct.display_name if acct else "") or ""
                first_name = dn.split()[0].strip() if dn else ""
                text, html = build_email(
                    first_name=first_name,
                    dashboard_url=f"{base_url}/dashboard",
                    unsubscribe_url=f"{base_url}/email/unsubscribe?token={pref.unsubscribe_token}",
                )
                _resend.Emails.send({
                    "from":     "Denzil from YTGrowth <hello@ytgrowth.io>",
                    "to":       [email],
                    "subject":  "A change to your free YTGrowth plan",
                    "html":     html,
                    "text":     text,
                    "reply_to": "hello@ytgrowth.io",
                })
                pref.plan_change_email_sent_at = datetime.datetime.utcnow()
                db.commit()
                seen_emails.add(email_l)
                sent += 1
                if limit and sent >= limit:
                    break
            except Exception as e:
                db.rollback()
                failed += 1
                print(f"[broadcast-plan-change] send failed for {email_l[:3]}***: {e}")
                continue

        return JSONResponse({
            "dry_run":          bool(dry_run),
            "would_send" if dry_run else "sent": sent,
            "skipped_paid":     skipped_paid,
            "skipped_unsub":    skipped_unsub,
            "skipped_already":  skipped_already,
            "skipped_dupe":     skipped_dupe,
            "failed":           failed,
            "sample":           sample if dry_run else [],
        })
    except Exception as e:
        db.rollback()
        import traceback
        print(f"[broadcast-plan-change] fatal: {e}\n{traceback.format_exc()}")
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=500)
    finally:
        db.close()


# ── TOPUP30 campaign ───────────────────────────────────────────────────────
# Targets free users at 2/3 or 3/3 monthly_used. Idempotent via
# UserAccount.topup_offer_sent_at — we never send the same campaign twice
# to the same email even if they bounce back to free later.
#
#   GET  /admin/topup-offer/preview          — count + sample of eligible users
#   POST /admin/topup-offer/send             — fires the campaign in a background
#                                              thread, returns the count we
#                                              attempted

def _topup_eligible(db) -> list:
    """Return UserAccount rows that should receive the TOPUP30 offer:
    on a free plan with monthly_used >= 2, and haven't been sent the offer."""
    # Owners of any free sub at 2+ used
    rows = (
        db.query(ChannelRegistry, UserSubscription)
          .join(UserSubscription, UserSubscription.channel_id == ChannelRegistry.channel_id)
          .filter(
              UserSubscription.plan == "free",
              UserSubscription.monthly_used >= 2,
              ChannelRegistry.is_active == True,  # noqa: E712
              ChannelRegistry.owner_email.isnot(None),
          )
          .all()
    )
    # Highest monthly_used per email (so we know whether to say "2 of 3" or "all 3")
    best_used: dict[str, int] = {}
    for ch, sub in rows:
        em = (ch.owner_email or "").lower()
        if not em:
            continue
        prev = best_used.get(em, 0)
        used = int(sub.monthly_used or 0)
        if used > prev:
            best_used[em] = used

    if not best_used:
        return []

    accounts = (
        db.query(UserAccount)
          .filter(
              UserAccount.email.in_(list(best_used.keys())),
              UserAccount.topup_offer_sent_at.is_(None),
          )
          .all()
    )
    out = []
    for acct in accounts:
        out.append({
            "account": acct,
            "used": best_used.get((acct.email or "").lower(), 2),
        })
    return out


@router.get("/topup-offer/preview")
def topup_offer_preview(request: Request):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)

    db = SessionLocal()
    try:
        eligible = _topup_eligible(db)
        sample = [
            {
                "email":        e["account"].email,
                "display_name": e["account"].display_name or "",
                "used":         e["used"],
            }
            for e in eligible[:25]
        ]
        return JSONResponse({
            "eligible_count": len(eligible),
            "sample":         sample,
            "note":           "POST /admin/topup-offer/send to fire. Idempotent — already-sent users are excluded automatically.",
        })
    finally:
        db.close()


def _send_topup_offer_to_user(account, used: int):
    """Fire one email and mark UserAccount.topup_offer_sent_at on success."""
    import os, datetime
    try:
        from app.email_templates.topup_offer import build_email
        import resend as _resend
        api_key = os.environ.get("RESEND_API_KEY", "")
        if not api_key:
            print(f"[topup_offer] no RESEND_API_KEY — skipping {account.email}")
            return False
        _resend.api_key = api_key
        base_url = os.environ.get("BASE_URL", "https://ytgrowth.io")

        first_name = (account.display_name or "").split(" ")[0] if account.display_name else ""
        text, html = build_email(
            first_name=first_name,
            monthly_used=used,
            monthly_allowance=3,
            pricing_url=f"{base_url}/#pricing",
            unsubscribe_url=f"{base_url}/email/unsubscribe?token=topup-{account.email}",
        )
        _resend.Emails.send({
            "from":     "Denzil from YTGrowth <hello@ytgrowth.io>",
            "to":       [account.email],
            "subject":  "30% off your first 2 months on YTGrowth",
            "html":     html,
            "text":     text,
            "reply_to": "hello@ytgrowth.io",
        })

        # Mark sent so we never double-fire
        db = SessionLocal()
        try:
            row = db.query(UserAccount).filter_by(email=account.email).first()
            if row:
                row.topup_offer_sent_at = datetime.datetime.utcnow()
                db.commit()
        finally:
            db.close()
        return True
    except Exception as e:
        print(f"[topup_offer] send failed for {account.email}: {e}")
        return False


def _run_topup_campaign(targets: list):
    """Sequentially fire emails. Resend's API allows ~10 RPS by default;
    a small sleep keeps us comfortably under any rate limit."""
    import time
    sent, failed = 0, 0
    for t in targets:
        ok = _send_topup_offer_to_user(t["account"], t["used"])
        if ok:
            sent += 1
        else:
            failed += 1
        time.sleep(0.15)  # ~6/s — safe for Resend free tier
    print(f"[topup_offer] campaign done. sent={sent} failed={failed}")


@router.post("/topup-offer/send")
def topup_offer_send(request: Request):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)

    db = SessionLocal()
    try:
        # Snapshot eligibility now; the background thread sends in batches
        # using fresh DB sessions for each row.
        eligible = _topup_eligible(db)
    finally:
        db.close()

    if not eligible:
        return JSONResponse({"ok": True, "queued": 0, "message": "No eligible users right now."})

    # Detach SQLAlchemy objects we'll touch in the thread to avoid session issues
    targets = []
    for e in eligible:
        a = e["account"]
        targets.append({
            "account": type("Acct", (), {
                "email":        a.email,
                "display_name": a.display_name,
            })(),
            "used": e["used"],
        })

    import threading
    threading.Thread(target=_run_topup_campaign, args=(targets,), daemon=True).start()

    return JSONResponse({
        "ok":       True,
        "queued":   len(targets),
        "message":  f"Queued {len(targets)} emails. Sending in the background. Check Resend dashboard for delivery, or refresh /admin/topup-offer/preview to watch the count drop as recipients are marked sent.",
    })


# ── Paddle owners (read-only) ──────────────────────────────────────────────────
# Lists what Paddle says each customer has paid for: active subscriptions plus
# completed one-time purchases (lifetime plans, credit packs). Used to rebuild
# plans after the 2026-12 database move. GET requests to Paddle only, no DB
# reads or writes, and the API key never appears in the output.

def _paddle_get_all(path: str, max_pages: int = 50) -> list:
    import requests
    from routers.billing import PADDLE_API_KEY, PADDLE_API_BASE
    out, url = [], f"{PADDLE_API_BASE}{path}"
    for _ in range(max_pages):
        r = requests.get(url, headers={"Authorization": f"Bearer {PADDLE_API_KEY}"}, timeout=20)
        if r.status_code != 200:
            raise RuntimeError(f"Paddle GET {path.split('?')[0]} returned {r.status_code}")
        j = r.json()
        out.extend(j.get("data") or [])
        pag = (j.get("meta") or {}).get("pagination") or {}
        if not pag.get("has_more") or not pag.get("next"):
            break
        url = pag["next"]
    return out


def _paddle_owner_rows() -> list[dict]:
    from routers.billing import PRICE_META
    subs = _paddle_get_all("/subscriptions?status=active,past_due,paused,trialing&per_page=200")
    txns = _paddle_get_all("/transactions?status=completed&origin=web,api&per_page=30&include=customer", max_pages=200)

    email_by_id = {}
    for t in txns:
        c = t.get("customer") or {}
        if c.get("id"):
            email_by_id[c["id"]] = c.get("email") or ""
    missing = sorted({s.get("customer_id") for s in subs if s.get("customer_id") and s.get("customer_id") not in email_by_id})
    for i in range(0, len(missing), 50):
        for c in _paddle_get_all(f"/customers?id={','.join(missing[i:i + 50])}&per_page=200"):
            email_by_id[c.get("id")] = c.get("email") or ""

    rows = []
    for s in subs:
        items = s.get("items") or [{}]
        pid = ((items[0] or {}).get("price") or {}).get("id") or ""
        meta = PRICE_META.get(pid)
        sched = s.get("scheduled_change") or {}
        rows.append({
            "kind": "subscription",
            "email": email_by_id.get(s.get("customer_id"), ""),
            "plan": meta["plan"] if meta else f"unknown price {pid}",
            "billing": meta["billing"] if meta else "",
            "status": s.get("status") or "",
            "renews": (s.get("next_billed_at") or "")[:10],
            "cancels": (sched.get("effective_at") or "")[:10] if sched.get("action") == "cancel" else "",
            "bought": (s.get("started_at") or s.get("created_at") or "")[:10],
            "credits": (meta["analyses"] if meta else ""),
            "customer_id": s.get("customer_id") or "",
            "paddle_id": s.get("id") or "",
        })
    for t in txns:
        if t.get("subscription_id"):
            continue  # subscription payments are covered by the subscription rows
        for it in t.get("items") or []:
            pid = (it.get("price") or {}).get("id") or it.get("price_id") or ""
            meta = PRICE_META.get(pid)
            if not meta or meta["billing"] in ("monthly", "annual"):
                continue
            qty = it.get("quantity") or 1
            rows.append({
                "kind": "pack" if meta["plan"] == "pack" else "lifetime",
                "email": (t.get("customer") or {}).get("email") or email_by_id.get(t.get("customer_id"), ""),
                "plan": meta["plan"],
                "billing": meta["billing"],
                "status": "completed",
                "renews": "",
                "cancels": "",
                "bought": (t.get("billed_at") or t.get("created_at") or "")[:10],
                "credits": meta["analyses"] * qty + meta["bonus"],
                "customer_id": t.get("customer_id") or "",
                "paddle_id": t.get("id") or "",
            })
    rows.sort(key=lambda r: (r["kind"], r["email"].lower(), r["bought"]))
    return rows


@router.get("/paddle-owners")
def admin_paddle_owners(request: Request, format: str = "html"):
    is_admin, _ = _is_admin(request)
    if not is_admin:
        return JSONResponse({"error": "Forbidden"}, status_code=403)
    from routers.billing import PADDLE_API_KEY
    if not PADDLE_API_KEY:
        return JSONResponse({"error": "PADDLE_API_KEY is not set"}, status_code=503)
    try:
        rows = _paddle_owner_rows()
    except Exception as e:
        print(f"[admin/paddle-owners] error: {type(e).__name__}: {e}")
        return JSONResponse({"error": f"{type(e).__name__}: {e}"}, status_code=502)

    if format == "json":
        return JSONResponse({"count": len(rows), "rows": rows})

    import html as _html
    from fastapi.responses import HTMLResponse
    cols = ["kind", "email", "plan", "billing", "status", "renews", "cancels", "bought", "credits", "customer_id", "paddle_id"]
    counts = {}
    for r in rows:
        counts[r["kind"]] = counts.get(r["kind"], 0) + 1
    summary = ", ".join(f"{v} {k}" for k, v in sorted(counts.items())) or "nothing found"
    head = "".join(f"<th>{c}</th>" for c in cols)
    body = "".join(
        "<tr>" + "".join(f"<td>{_html.escape(str(r[c]))}</td>" for c in cols) + "</tr>"
        for r in rows
    )
    page = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='robots' content='noindex'>"
        "<title>Paddle owners</title><style>"
        "body{font:13px system-ui,sans-serif;margin:24px;color:#14130f}"
        "table{border-collapse:collapse}th,td{border:1px solid #d6d1c7;padding:5px 8px;text-align:left;white-space:nowrap}"
        "th{background:#f6f4ef}</style></head><body>"
        f"<h1 style='font-size:18px'>Paddle: what customers have paid for</h1>"
        f"<p>{len(rows)} rows: {_html.escape(summary)}. Read-only, straight from Paddle. "
        "<a href='?format=json'>JSON</a></p>"
        f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></body></html>"
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})
