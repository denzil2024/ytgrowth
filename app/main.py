import os
import re
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from starlette.middleware.sessions import SessionMiddleware
from dotenv import load_dotenv
load_dotenv()

# Same list and same cf-ipcountry mechanism as the niche_website project
# (server.mjs) — Cloudflare sits in front of Railway here too and forwards
# the resolved country on every request. Owner's call 2026-09-23: block
# outright across the whole app (marketing pages, dashboard, API), no
# exceptions, confirmed no existing users/customers in these countries.
# 2026-10-09: switched from a blocklist to an allowlist of core markets,
# same list as workwithdenzil.com / savvyhomie.com.
ALLOWED_COUNTRIES = {
    "US", "GB", "CA", "AU",
    "DE", "FR", "NL", "IE", "CH", "SE", "NO", "DK", "FI",
    "KE",
}

_BOT_UA_RE = re.compile(
    r"googlebot|bingbot|duckduckbot|slurp|baiduspider|yandexbot|applebot|"
    r"facebookexternalhit|twitterbot|linkedinbot|slackbot|discordbot|gptbot|"
    r"claudebot|perplexitybot|ahrefsbot|semrushbot|mj12bot",
    re.IGNORECASE,
)


class HeadSafeHTMLResponse(HTMLResponse):
    """HTMLResponse that omits the body on HEAD requests, same as Starlette's
    FileResponse already does. FastAPI's APIRoute does not auto-register HEAD
    for @app.get like plain Starlette Route does, so the SPA catch-all route
    below explicitly allows GET and HEAD; this keeps every HTMLResponse it
    returns spec-correct for HEAD instead of sending a full body. Bing's
    crawler and URL Inspection tool issue HEAD requests to check accessibility
    before indexing, and a body-bearing (or previously: 405) HEAD response
    reads to Bing as the page being broken."""
    async def __call__(self, scope, receive, send):
        if scope.get("method", "").upper() == "HEAD":
            await send({"type": "http.response.start", "status": self.status_code, "headers": self.raw_headers})
            await send({"type": "http.response.body", "body": b""})
            if self.background is not None:
                await self.background()
            return
        await super().__call__(scope, receive, send)


@asynccontextmanager
async def lifespan(_):
    from app.scheduler import scheduler, backfill_existing_users
    from app.nurture_sequence import backfill_existing_free_users
    threading.Thread(target=backfill_existing_users, daemon=True).start()
    threading.Thread(target=backfill_existing_free_users, daemon=True).start()
    scheduler.start()
    print("[scheduler] Jobs started: monthly_resets + weekly_reports")
    yield
    scheduler.shutdown(wait=False)

from routers import auth
from routers import competitor_routes
from routers import seo_routes
from routers import keyword_routes
from routers import billing
from routers import video_ideas_routes
from routers import thumbnail_routes
from routers import email_routes
from routers import report_routes
from routers import channel_routes
from routers import public_routes
from routers import outliers_routes
from routers import autopsy_routes
from routers import affiliate_routes
from routers import admin_routes
from routers import feedback_routes
from routers import channel_stats_routes
from routers import channel_audit_routes
from routers import keyword_tool_routes
from routers import top_channels_routes
from routers import extension_routes
from routers import dashboard_routes
from routers import chat_routes
from routers import lead_routes

app = FastAPI(title="YTGrowth API", redirect_slashes=False, lifespan=lifespan)

# Session secret must be stable across all workers and restarts — if it isn't,
# the signed session cookie (which carries OAuth PKCE state) becomes unreadable
# on the callback hop and signups silently fail. Loud warning if the env var
# is missing in production so we catch a bad deploy fast.
_SESSION_SECRET = os.environ.get("SESSION_SECRET_KEY", "ytgrowth-secret-change-in-prod")
if _SESSION_SECRET == "ytgrowth-secret-change-in-prod" and os.environ.get("BASE_URL", "").startswith("https://"):
    print("[main] WARNING: SESSION_SECRET_KEY env var is unset in production — using dev fallback. Set it in your host's env config.")

@app.middleware("http")
async def redirect_render_host(request: Request, call_next):
    # The Render service answers on <name>.onrender.com as well as
    # ytgrowth.io. Google indexed the onrender.com copy as a duplicate of the
    # site, so send every GET/HEAD there to the same path on ytgrowth.io with a
    # 301. /health stays answering on both hosts: the uptime ping that keeps
    # the free Render instance awake calls it. Other methods pass through so a
    # POST is never turned into a GET by a redirect.
    host = request.headers.get("host", "").split(":")[0].lower()
    if (
        host.endswith(".onrender.com")
        and request.method in ("GET", "HEAD")
        and request.url.path != "/health"
    ):
        target = "https://ytgrowth.io" + request.url.path
        if request.url.query:
            target += "?" + request.url.query
        return RedirectResponse(target, status_code=301)
    return await call_next(request)


@app.middleware("http")
async def block_low_tier_countries(request: Request, call_next):
    # Paddle's webhook is signature-verified (HMAC, see routers/billing.py)
    # and is server-to-server, not a visitor — geo-blocking it would silently
    # drop real payment/subscription events since Paddle's servers don't sit
    # in our allowed countries.
    if request.url.path == "/billing/webhook":
        return await call_next(request)

    if _BOT_UA_RE.search(request.headers.get("user-agent", "")):
        return await call_next(request)

    country = request.headers.get("cf-ipcountry", "").upper()
    if country and country not in ALLOWED_COUNTRIES:
        return PlainTextResponse("Access denied", status_code=403)
    return await call_next(request)


# SessionMiddleware must be added before CORS so the session cookie is available
# on every request, including the OAuth callback redirect.
app.add_middleware(
    SessionMiddleware,
    secret_key=_SESSION_SECRET,
    session_cookie="ytg_session",
    max_age=60 * 60 * 24 * 7,  # 7 days
    same_site="lax",
    https_only=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "https://ytgrowth.io",
        "https://channelbrain.online",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router,             prefix="/auth")
app.include_router(competitor_routes.router, prefix="/competitors")
app.include_router(seo_routes.router,        prefix="/seo")
app.include_router(keyword_routes.router,    prefix="/keywords")
app.include_router(billing.router,           prefix="/billing")
app.include_router(video_ideas_routes.router, prefix="/video-ideas")
app.include_router(thumbnail_routes.router,  prefix="/thumbnail")
app.include_router(email_routes.router)                          # /unsubscribe, /resubscribe
app.include_router(email_routes.router, prefix="/email")         # /email/unsubscribe — every email's link uses this path; mount both so it resolves
app.include_router(report_routes.router,     prefix="/api/reports")
app.include_router(channel_routes.router,    prefix="/channels")
app.include_router(public_routes.router,     prefix="/api/public")
app.include_router(outliers_routes.router,   prefix="/outliers")
app.include_router(autopsy_routes.router,    prefix="/autopsy")
app.include_router(affiliate_routes.router,  prefix="/api/affiliate")
app.include_router(admin_routes.router,      prefix="/admin")
# /feedback (share link, no prefix) + /feedback/* (submit, mine, admin)
app.include_router(feedback_routes.router,    prefix="/feedback")
app.include_router(channel_stats_routes.router, prefix="/api/channel-stats")
app.include_router(channel_audit_routes.router, prefix="/api/channel-audit")  # free no-login audit, no AI
app.include_router(keyword_tool_routes.router, prefix="/api/keyword-tool")  # public cache-only keyword lookup
app.include_router(top_channels_routes.router)   # /api/top-channels
app.include_router(extension_routes.router,  prefix="/api/extension")
app.include_router(dashboard_routes.router,  prefix="/dashboard")
app.include_router(chat_routes.router,        prefix="/chat")
app.include_router(lead_routes.router,        prefix="/leads")



@app.get("/health")
def health():
    from database.models import SessionLocal
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    try:
        db = SessionLocal()
        db.execute(__import__("sqlalchemy").text("SELECT 1"))
        db.close()
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {e}"
    # Deployed commit SHA. Railway injects RAILWAY_GIT_COMMIT_SHA on every
    # build, so curling /health tells you EXACTLY which commit is live —
    # no more inferring deploy status from served asset hashes.
    commit = (
        os.environ.get("RAILWAY_GIT_COMMIT_SHA")
        or os.environ.get("RAILWAY_GIT_COMMIT")
        or "unknown"
    )
    return {
        "status": "ok",
        "commit": commit[:12],
        "anthropic_key_prefix": key[:12] if key else "NOT SET",
        "db": db_status
    }

# Serve React frontend — must be after all API routes
DIST = Path(__file__).parent.parent / "frontend" / "dist"


# Vite hashes every file in /assets (e.g., index-CDvl2ezf.js). The hash
# changes on every build, which means we can safely tell browsers to cache
# the file forever. Without this, Lighthouse flags ~107 KiB of repeat-visit
# bandwidth and Railway's default 4h TTL keeps recurring users re-downloading
# the bundle every few hours. We override file_response on a StaticFiles
# subclass instead of using a middleware so the header is only applied to
# /assets, never to API responses or HTML.
class HashedStaticFiles(StaticFiles):
    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


app.mount("/assets", HashedStaticFiles(directory=DIST / "assets"), name="assets")

# Static files (logo for emails, etc.)
STATIC_DIR = Path(__file__).parent.parent / "static"
STATIC_DIR.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ── Milestone medal SVGs ─────────────────────────────────────────────────────
# The milestone email template references hosted SVGs via <img src> because
# Gmail strips inline <svg> tags but renders external SVG images fine.
# We generate the SVG on-demand per category so no build step is needed.
@app.get("/email-assets/medal-{category}.svg")
def medal_svg(category: str):
    from app.email_templates.milestone_unlock import _composite_ribbon_star_svg, CATEGORY_GRADIENT
    from fastapi.responses import Response
    if category not in CATEGORY_GRADIENT:
        category = "subs"
    svg = _composite_ribbon_star_svg(category, 1000)
    return Response(content=svg.strip(), media_type="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=86400"})


@app.get("/email-assets/date-ribbon.svg")
def date_ribbon_svg(date: str = ""):
    from app.email_templates.milestone_unlock import _date_ribbon_svg
    from fastapi.responses import Response
    svg = _date_ribbon_svg(date or "")
    return Response(content=svg.strip(), media_type="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=3600"})


@app.get("/email-assets/ytg-logo-mark.svg")
def ytg_logo_mark():
    from fastapi.responses import Response
    svg = (
        '<svg width="34" height="34" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect width="32" height="32" rx="9" fill="#ff3b30"/>'
        '<path d="M23.2 11.6a2.1 2.1 0 0 0-1.48-1.48C20.55 9.8 16 9.8 16 9.8s-4.55 0-5.72.32A2.1 2.1 0 0 0 8.8 11.6 22 22 0 0 0 8.5 16a22 22 0 0 0 .3 4.4 2.1 2.1 0 0 0 1.48 1.48C11.45 22.2 16 22.2 16 22.2s4.55 0 5.72-.32a2.1 2.1 0 0 0 1.48-1.48A22 22 0 0 0 23.5 16a22 22 0 0 0-.3-4.4z" fill="white"/>'
        '<polygon points="13.5,19 19.5,16 13.5,13" fill="#ff3b30"/>'
        '</svg>'
    )
    return Response(content=svg, media_type="image/svg+xml",
                    headers={"Cache-Control": "public, max-age=86400"})


# ── Per-route SEO meta tags ──────────────────────────────────────────────────
# The frontend is an SPA — every route serves the same index.html. For each
# feature page to rank for its own keyword, we rewrite <title> and the
# description / canonical / OG / Twitter tags in the served HTML based on the
# requested route. The replacement is a simple in-memory string swap done on
# every miss; cheap and avoids any build-time complexity.

DEFAULT_META = {
    "title":       "YTGrowth: VidIQ, TubeBuddy & Viewstats Alternative",
    "description": "YouTube channel audit, SEO, and competitor analysis. A VidIQ alternative, TubeBuddy alternative, and Viewstats alternative that prescribes what to fix next.",
    "path":        "/",
}

ROUTE_META: dict[str, dict[str, str]] = {
    "features/channel-audit": {
        "title":       "AI YouTube Channel Audit: Score and Priority Fixes",
        "description": "10-dimension AI YouTube channel audit covering traffic, retention, CTR, SEO, and thumbnails. Scored, benchmarked vs your niche, with priority fixes.",
    },
    "features/competitor-analysis": {
        "title":       "YouTube Competitor Analysis: Track Up to 10 Channels",
        "description": "Track up to 10 YouTube competitors. AI surfaces winning title patterns, content gaps, and posting times you can copy. Free to start.",
    },
    "features/seo-studio": {
        "title":       "YouTube SEO Tool: Title and Description Optimizer",
        "description": "Score every YouTube title against search demand, keyword fit, and competitor patterns. Optimize descriptions for discovery. Apply via YouTube API.",
    },
    "features/thumbnail-iq": {
        "title":       "YouTube Thumbnail Analyzer: AI Score + CTR Tips",
        "description": "Two-layer YouTube thumbnail scoring. Algorithmic CTR check plus vision AI compared against winning thumbnails in your niche.",
    },
    "features/keyword-research": {
        "title":       "Free YouTube Keyword Research Tool with Real Data",
        "description": "Find low-competition YouTube keywords with real ranking data. Score by competitor size, view ceiling, and content freshness. Free tier included.",
    },
    "features/outliers": {
        "title":       "YouTube Outlier Finder: Spot Viral Videos in Your Niche",
        "description": "Find YouTube videos that hit 5x, 10x, or 50x their channel's normal views in your niche. Outlier score, breakout channels, top thumbnails.",
    },
    "tools/youtube-channel-audit": {
        "title":       "Free YouTube Channel Audit Tool 2026: Score Any Channel",
        "description": "Free YouTube channel audit, no login. Score any channel on uploads, reach, engagement and breakouts against real benchmarks from 49,802 videos.",
    },
    "affiliate": {
        "title":       "YTGrowth Affiliate Program — 30% Recurring Commission",
        "description": "Earn 30% recurring commission on every payment for the lifetime of each customer you refer. 30-day cookie, $50 payout minimum, monthly via PayPal.",
    },
}


def _render_index_with_meta(path: str) -> str:
    """Read index.html and rewrite the title + meta description + canonical
    + og:title + og:description + og:url + twitter:title + twitter:description
    for the requested route. Cached read to avoid hitting disk on every hit.
    """
    global _index_template_cache
    try:
        if "_index_template_cache" not in globals() or _index_template_cache is None:
            _index_template_cache = (DIST / "index.html").read_text(encoding="utf-8")
        html = _index_template_cache
    except Exception:
        return None

    norm = path.strip("/")
    meta = ROUTE_META.get(norm, DEFAULT_META)
    title       = meta["title"]
    description = meta["description"]
    canonical   = f"https://ytgrowth.io/{norm}" if norm else "https://ytgrowth.io/"

    # Replace <title> ... </title>
    import re as _re
    html = _re.sub(r"<title>.*?</title>", f"<title>{title}</title>", html, count=1, flags=_re.S)
    # name="description"
    html = _re.sub(
        r'<meta name="description" content="[^"]*"\s*/?>',
        f'<meta name="description" content="{description}" />',
        html, count=1,
    )
    # canonical
    html = _re.sub(
        r'<link rel="canonical" href="[^"]*"\s*/?>',
        f'<link rel="canonical" href="{canonical}" />',
        html, count=1,
    )
    # og:title / og:description / og:url
    html = _re.sub(
        r'<meta property="og:title"\s+content="[^"]*"\s*/?>',
        f'<meta property="og:title" content="{title}" />',
        html, count=1,
    )
    html = _re.sub(
        r'<meta property="og:description"\s+content="[^"]*"\s*/?>',
        f'<meta property="og:description" content="{description}" />',
        html, count=1,
    )
    html = _re.sub(
        r'<meta property="og:url"\s+content="[^"]*"\s*/?>',
        f'<meta property="og:url" content="{canonical}" />',
        html, count=1,
    )
    # twitter:title / twitter:description
    html = _re.sub(
        r'<meta name="twitter:title"\s+content="[^"]*"\s*/?>',
        f'<meta name="twitter:title" content="{title}" />',
        html, count=1,
    )
    html = _re.sub(
        r'<meta name="twitter:description"\s+content="[^"]*"\s*/?>',
        f'<meta name="twitter:description" content="{description}" />',
        html, count=1,
    )
    return html


_index_template_cache: str | None = None


# Pre-rendered pages whose React component sets only document.title, so the
# snapshot kept the home page's meta description. Each gets its own here,
# swapped in when the prerendered file is served (name="description",
# og:description and twitter:description).
PAGE_DESCRIPTIONS: dict[str, str] = {
    "affiliate": "Join the YTGrowth affiliate program: earn 30% recurring commission on every payment from customers you refer, with a 30-day cookie and monthly payouts from $50.",
    "contact":   "Contact the YTGrowth team about bugs, billing, or feature ideas. A real person reads every message and usually replies within a few hours.",
    "privacy":   "How YTGrowth collects, uses, and protects your data, including the YouTube account data you connect, the Google API scopes we request, and your rights.",
    "refund":    "YTGrowth's refund policy: credit purchases are final, with an exception for major technical failures, and how Paddle handles refunds as Merchant of Record.",
    "terms":     "The terms of service for using YTGrowth: accounts and eligibility, credits and usage, payments and billing, refunds, and acceptable use.",
}


def _with_description(html: str, description: str) -> str:
    html = re.sub(
        r'<meta name="description" content="[^"]*"\s*/?>',
        f'<meta name="description" content="{description}" />',
        html, count=1,
    )
    html = re.sub(
        r'<meta property="og:description"\s+content="[^"]*"\s*/?>',
        f'<meta property="og:description" content="{description}" />',
        html, count=1,
    )
    html = re.sub(
        r'<meta name="twitter:description"\s+content="[^"]*"\s*/?>',
        f'<meta name="twitter:description" content="{description}" />',
        html, count=1,
    )
    return html


# Long-lived cache TTLs for static binary assets served by the SPA catch-all.
# These files sit outside Vite's hashed /assets dir (fonts, blog covers,
# avatars) so Starlette's FileResponse would otherwise emit no Cache-Control
# and inherit Railway's 4h default, which Lighthouse flags as a repeat-visit
# waste. Fonts have stable filenames and never change → 1y immutable. Images
# may be replaced under the same name → 30d. Rotating crawler files
# (sitemap.xml, robots.txt, llms.txt) and HTML are intentionally left off this
# map so they keep the short default and new blog posts surface promptly.
_FONT_EXTS = {".woff2", ".woff", ".ttf", ".otf"}
_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".ico"}


def _static_cache_control(suffix: str) -> str | None:
    s = suffix.lower()
    if s in _FONT_EXTS:
        return "public, max-age=31536000, immutable"
    if s in _IMAGE_EXTS:
        return "public, max-age=2592000"
    return None


# ── ChannelBrain host rebrand ────────────────────────────────────────────────
# channelbrain.online is the OAuth-client / dashboard brand (Google reviews the
# consent screen, which must match the app's home page name). The SAME app
# serves both domains, so when the request Host is channelbrain.online we
# rebrand the served HTML from YTGrowth to ChannelBrain. This is HOST-GATED:
# ytgrowth.io responses are never touched and serve byte-identical HTML.
def _host_is_channelbrain(request: Request) -> bool:
    host = (
        request.headers.get("x-forwarded-host")
        or request.headers.get("host")
        or ""
    ).split(",")[0].strip().lower()
    return host == "channelbrain.online" or host.endswith(".channelbrain.online")


def _rebrand_channelbrain(html: str) -> str:
    """YTGrowth → ChannelBrain for the channelbrain.online host only.
    Satisfies Google's requirement that the OAuth app's home page identifies
    as 'ChannelBrain'. ytgrowth.io HTML never passes through here."""
    # Visible wordmark: BrandLockup bakes "yt | growth .io" as separate span
    # text nodes. Rewrite the text nodes so it reads "Channel | Brain".
    html = html.replace(">yt</span>", ">Channel</span>")
    html = html.replace(">growth</span>", ">Brain</span>")
    html = html.replace(">.io</span>", "></span>")
    # Product-name mentions in copy, FAQ, footer, alt text, JSON-LD.
    html = html.replace("YTGrowth", "ChannelBrain")
    # Canonical / OG / schema URLs point at the ChannelBrain host.
    html = html.replace("https://ytgrowth.io", "https://channelbrain.online")
    # Keep channelbrain.online OUT of Google's index — it mirrors ytgrowth.io
    # content and is the app/login domain, so indexing it would create duplicate
    # content. ChannelBrain's OAuth branding is already verified, and noindex
    # does not affect that (verification passed with this tag in place).
    html = html.replace('name="robots" content="index', 'name="robots" content="noindex')
    # Logo/home-link accessible name — Google reads this as the home page's app
    # name, so it must say ChannelBrain (lowercase, missed by the swaps above).
    html = html.replace('aria-label="ytgrowth home"', 'aria-label="ChannelBrain home"')
    # Visible browser-mockup URL labels on the landing ("ytgrowth.io / audit"…).
    # Leading ">" targets the span text only, never the isProd host check or the
    # external social links (facebook/x/producthunt stay on the real accounts).
    html = html.replace(">ytgrowth.io /", ">channelbrain.online /")
    # Favicon intentionally NOT swapped — ChannelBrain reuses the ytgrowth
    # growth mark (favicon.png), per the user's preference over the brain icon.
    return html


# ---------------------------------------------------------------------------
# Retired programmatic routes (cut 2026-07-09 by 1c494b37d / 56b574f74).
#
# Those two commits said the ~225 retired combo pages "redirect to their parent
# hub", but no redirect was ever wired. They fell through to the SPA fallback
# below, which served dist/index.html (the Landing page) with a 200 AND a
# self-referencing canonical injected by _render_index_with_meta(). Verified
# live 2026-10-14: /youtube-stats/country/india/travel returned the Landing
# hero, zero mentions of "india" or "travel", canonical pointing at itself,
# robots "index, follow".
#
# Google saw ~225 self-canonicalising duplicates of the homepage. Impressions
# went 1,118 (08-15) -> 77 (08-16) and sat at ~44/day through 10-11, i.e. 2.3%
# of the pre-cut baseline, and 168 of these URLs were still in Search Console
# earning clicks. Same soft-404 class as the /blog/* ghosts handled below, but
# worse: these also competed with "/" on canonical.
#
# Fix: resolve each retired URL to its surviving parent hub and 301. Where no
# hub survives (the non-tier-1 geos deliberately dropped for the tier-1 push:
# India, Pakistan, Indonesia, Philippines, Nigeria, Ukraine) return 410 Gone,
# which is the correct signal for "cut on purpose, do not re-crawl".
_STATS_CATEGORIES = {
    "beauty", "comedy", "cooking", "education", "entertainment", "finance",
    "fitness", "gaming", "music", "news", "sports", "tech", "travel", "vlogs",
}
# Geos still shipping a page. Stats kept US/UK/CA/AU; earnings kept those plus
# Germany (per 56b574f74's commit body).
_STATS_COUNTRIES = {"united-states", "united-kingdom", "canada", "australia"}
_EARNINGS_COUNTRIES = _STATS_COUNTRIES | {"germany"}


def _retired_route_target(norm: str):
    """Map a retired programmatic URL to (target_path_or_None, status).

    Returns None when `norm` is not a retired route, so the caller falls
    through to normal handling. A None target means 410 Gone.
    """
    parts = norm.split("/")

    # /youtube-stats/country/<geo>/<category>  (56 retired combos)
    if len(parts) == 4 and parts[0] == "youtube-stats" and parts[1] == "country":
        geo, category = parts[2], parts[3]
        if category not in _STATS_CATEGORIES:
            return None
        if geo in _STATS_COUNTRIES:
            # Tier-1 geo: the country hub survives, send the equity there.
            return (f"/youtube-stats/country/{geo}", 301)
        # Dropped geo: nothing survives to absorb it.
        return (None, 410)

    # /youtube-earnings/<category>/<geo>  (70 retired combos)
    if len(parts) == 3 and parts[0] == "youtube-earnings":
        category, geo = parts[1], parts[2]
        if category not in _STATS_CATEGORIES:
            return None
        if geo in _EARNINGS_COUNTRIES:
            # Category hub survives for every kept geo.
            return (f"/youtube-earnings/{category}", 301)
        return (None, 410)

    # /youtube-stats/country/<dropped geo>  (India + the low-tier geos)
    if len(parts) == 3 and parts[0] == "youtube-stats" and parts[1] == "country":
        geo = parts[2]
        if geo in _STATS_COUNTRIES:
            return None
        return (None, 410)

    return None


@app.api_route("/{full_path:path}", methods=["GET", "HEAD"])
def serve_frontend(full_path: str, request: Request):
    file = DIST / full_path
    if file.is_file():
        cache = _static_cache_control(file.suffix)
        if cache:
            return FileResponse(file, headers={"Cache-Control": cache})
        return FileResponse(file)
    is_cb = _host_is_channelbrain(request)

    # Client-only app routes (/checkout, /dashboard) have NO prerendered HTML.
    # Without this, they fall through to the SPA fallback below, which serves the
    # baked Landing index.html — so a full-page load flashes the Landing page for
    # a moment before React routes to the real page (users saw this on the
    # cross-domain checkout handoff). Serve the BARE Vite shell (empty #root, no
    # prerender marker) instead: nothing paints until React renders the route.
    _APP_SHELL_ROUTES = ("checkout", "dashboard")
    _norm = full_path.strip("/")
    if _norm in _APP_SHELL_ROUTES or _norm.startswith(tuple(r + "/" for r in _APP_SHELL_ROUTES)):
        shell = DIST / "_shell.html"
        if shell.is_file():
            html = shell.read_text(encoding="utf-8")
            if is_cb:
                html = _rebrand_channelbrain(html)
            return HeadSafeHTMLResponse(content=html)

    # Pre-rendered route. scripts/prerender.js writes dist/<path>/index.html
    # for public, indexable pages (the landing page, /blog, every /blog/<slug>,
    # every /features/*, every /tools/*, plus the legal/contact pages). That
    # file already has fully-baked body content plus per-route canonical, OG,
    # and Twitter tags, so we serve it directly. Crawlers see real HTML
    # without needing to execute JS.
    prerendered = file / "index.html"
    if file.is_dir() and prerendered.is_file():
        # Free audit share links (?c=@handle) are one page per channel with the
        # same copy: keep them out of the index. The canonical tag already
        # points at the bare URL.
        if full_path.strip("/") == "tools/youtube-channel-audit" and request.query_params.get("c"):
            html = re.sub(
                r'<meta name="robots" content="[^"]*"\s*/?>',
                '<meta name="robots" content="noindex, follow" />',
                prerendered.read_text(encoding="utf-8"),
                count=1,
            )
            if is_cb:
                html = _rebrand_channelbrain(html)
            return HeadSafeHTMLResponse(content=html)
        own_description = PAGE_DESCRIPTIONS.get(full_path.strip("/"))
        if own_description:
            html = _with_description(prerendered.read_text(encoding="utf-8"), own_description)
            if is_cb:
                html = _rebrand_channelbrain(html)
            return HeadSafeHTMLResponse(content=html)
        if is_cb:
            return HeadSafeHTMLResponse(
                content=_rebrand_channelbrain(prerendered.read_text(encoding="utf-8"))
            )
        return FileResponse(prerendered)
    # Dead /blog/* URL. Every real post is prerendered to
    # dist/blog/<slug>/index.html and served above, so anything under blog/
    # that reaches this point doesn't exist — old WordPress ghosts that Google
    # found on this domain (/blog/hello-world, /blog/sample-page,
    # /blog/category/uncategorized, /blog/author/ytgrowth). Returning the SPA
    # shell with a 200 made these soft-404s that lingered in Search Console.
    # Return a real 404 so Google drops them. We still serve branded HTML;
    # BlogPost navigates back to /blog client-side, so users land somewhere.
    norm = full_path.strip("/")

    # Retired programmatic route: 301 to the surviving hub, or 410 if the geo
    # was deliberately dropped. Must run BEFORE the SPA fallback, which would
    # otherwise serve the Landing page under a self-canonical. See
    # _retired_route_target() above for the incident this fixes.
    retired = _retired_route_target(norm)
    if retired is not None:
        target, code = retired
        if target is not None:
            return RedirectResponse(target, status_code=code)
        # 410 body: branded HTML so a human lands somewhere, but the baked
        # index.html carries robots "index, follow", which contradicts the
        # status line. The status code is what crawlers act on, so this is
        # cosmetic for Google, but a page that 410s should not also ask to be
        # indexed. Force noindex on the body.
        gone = (DIST / "index.html").read_text(encoding="utf-8")
        gone = re.sub(
            r'<meta name="robots" content="[^"]*"\s*/?>',
            '<meta name="robots" content="noindex, follow" />',
            gone,
            count=1,
        )
        if is_cb:
            gone = _rebrand_channelbrain(gone)
        return HeadSafeHTMLResponse(content=gone, status_code=410)

    # /pricing has no page of its own; the plans live on the home page.
    if norm == "pricing":
        return RedirectResponse("/#pricing", status_code=301)

    # Anything that reaches this point has no file, no app-shell route and no
    # prerendered page: every real public page (all sitemap URLs) is
    # prerendered and served above. Serving the Landing page here with a 200
    # made made-up URLs (/tools/anything, typos) soft-404 duplicates of "/".
    # Return a real 404 with branded HTML marked noindex, the same treatment
    # dead /blog/* URLs already got.
    status = 404

    # SPA fallback — inject route-specific SEO meta tags.
    rendered = _render_index_with_meta(full_path)
    if rendered is not None:
        rendered = re.sub(
            r'<meta name="robots" content="[^"]*"\s*/?>',
            '<meta name="robots" content="noindex, follow" />',
            rendered,
            count=1,
        )
    if rendered is None:
        if is_cb:
            return HeadSafeHTMLResponse(
                content=_rebrand_channelbrain((DIST / "index.html").read_text(encoding="utf-8")),
                status_code=status,
            )
        return FileResponse(DIST / "index.html", status_code=status)
    if is_cb:
        rendered = _rebrand_channelbrain(rendered)
    return HeadSafeHTMLResponse(content=rendered, status_code=status)
