from sqlalchemy import Column, String, Integer, BigInteger, Float, Date, DateTime, Text, Boolean, UniqueConstraint, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime

def _now():
    return datetime.datetime.now(datetime.timezone.utc)

Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True)
    google_token = Column(String)
    channel_id = Column(String)
    channel_name = Column(String)
    created_at = Column(DateTime, default=_now)

class ChannelMetrics(Base):
    __tablename__ = "channel_metrics"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    subscribers = Column(Integer)
    total_views = Column(Integer)
    video_count = Column(Integer)
    avg_views_per_video = Column(Float)
    upload_frequency = Column(Float)
    avg_ctr = Column(Float)
    avg_watch_time = Column(Float)
    fetched_at = Column(DateTime, default=_now)

class UserSession(Base):
    __tablename__ = "user_sessions"
    session_id = Column(String, primary_key=True)
    creds_json = Column(Text, nullable=False)
    user_data_json = Column(Text, nullable=False)
    updated_at = Column(DateTime, default=_now, onupdate=_now)
    # Backfilled on every /callback login (routers/auth.py). Was previously only
    # added via the raw-SQL migration below without a matching Column here, so
    # SQLAlchemy silently never persisted writes to it — added 2026-08 so
    # account deletion can actually find every session a user owns.
    owner_email = Column(String, nullable=True)

class VideoOptimizeCache(Base):
    __tablename__ = "video_optimize_cache"
    id          = Column(Integer, primary_key=True)
    channel_id  = Column(String, nullable=False, index=True)
    video_id    = Column(String, nullable=False, index=True)
    result_json = Column(Text, nullable=False)
    updated_at  = Column(DateTime, default=_now, onupdate=_now)

class UserSubscription(Base):
    __tablename__ = "user_subscriptions"
    channel_id        = Column(String, primary_key=True)
    email             = Column(String, nullable=True, index=True)
    plan              = Column(String,  default="free")   # free|solo|growth|agency|lifetime_solo|lifetime_growth|lifetime_agency
    billing_cycle     = Column(String,  default="none")   # monthly|annual|lifetime|none
    monthly_allowance = Column(Integer, default=0)          # no free trial (2026-07-26): new users start at 0, must load credits
    monthly_used      = Column(Integer, default=0)        # paid: resets on reset_date; free: never resets
    pack_balance      = Column(Integer, default=0)        # never expires, stacks
    reset_date        = Column(DateTime, nullable=True)   # next monthly reset (set for free + paid)
    is_lifetime       = Column(Boolean,  default=False)
    paddle_subscription_id = Column(String, nullable=True)
    paddle_customer_id     = Column(String, nullable=True)
    channels_allowed  = Column(Integer, default=1)
    status            = Column(String,  default="free")   # free|active|canceled|past_due
    # AI Coach chat allowance — separate bucket from analyses. Resets monthly
    # on the same anniversary as monthly_used. Defaults to 10 (free).
    # Paid plans get set in billing._activate. See plan caps:
    #   Free=10, Solo=30, Growth=100, Agency=300.
    chat_allowance    = Column(Integer, default=10)
    chat_used         = Column(Integer, default=0)
    updated_at        = Column(DateTime, default=_now, onupdate=_now)


class ChatConversation(Base):
    """One conversation thread in the AI Coach. A channel can have many
    conversations; the user can switch between them via the sidebar rail.
    Title is auto-generated via Haiku from the first user message."""
    __tablename__ = "chat_conversations"
    id              = Column(Integer,  primary_key=True, autoincrement=True)
    channel_id      = Column(String,   nullable=False, index=True)
    title           = Column(String,   nullable=True)
    created_at      = Column(DateTime, default=_now, index=True)
    last_message_at = Column(DateTime, default=_now, index=True)


class ChatMessage(Base):
    """One row per turn in the AI Coach. Each message belongs to a
    conversation. Role is 'user' or 'assistant'."""
    __tablename__ = "chat_messages"
    id              = Column(Integer, primary_key=True, autoincrement=True)
    channel_id      = Column(String,  nullable=False, index=True)
    conversation_id = Column(Integer, nullable=True, index=True)  # nullable for migration safety
    role            = Column(String,  nullable=False)   # 'user' | 'assistant'
    content         = Column(Text,    nullable=False)
    created_at      = Column(DateTime, default=_now, index=True)


class IdeaProofCache(Base):
    """Per-keyword cache of the top YouTube videos ranking for a given
    Video Idea keyword. Powers the "Top videos already ranking for
    this" evidence row inside each idea card. Cache key is keyword
    lowercased so different idea titles using the same keyword share
    one row. TTL 7 days."""
    __tablename__ = "idea_proof_cache"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    keyword_lower = Column(String,   nullable=False, unique=True, index=True)
    keyword       = Column(String,   nullable=False)
    result_json   = Column(Text,     nullable=False)
    refreshed_at  = Column(DateTime, default=_now, index=True)


class YoutubeSearchCache(Base):
    """Generic cross-user cache for raw YouTube search.list responses.

    Each row holds the processed search result for one (query, params) tuple
    so a search costing 100 quota units is paid once per 24h, not once per
    user. Used by SEO Studio's _search_youtube_once and (in future) Outliers,
    Keyword Research, and Competitor search.

    cache_key encodes the full query signature so different param sets don't
    collide (e.g. same query at maxResults=25 vs 50 are separate rows).

    `hit_count` + `last_hit_at` turn this table into a usage log too: the
    nightly warmer reads the top-N most-hit stale entries and refreshes
    those, so we pre-warm what users *actually* search, not a guess list.

    `original_query` stores the un-normalised user query so admin tools
    can show readable popularity reports."""
    __tablename__   = "youtube_search_cache"
    cache_key       = Column(String,   primary_key=True)
    original_query  = Column(String,   nullable=True)
    result_json     = Column(Text,     nullable=False)
    cached_at       = Column(DateTime, default=_now, index=True)
    hit_count       = Column(Integer,  default=0,    index=True)
    last_hit_at     = Column(DateTime, nullable=True, index=True)


class CompetitorVideoIdeas(Base):
    """Raw videoIdeas extracted from each competitor analysis run."""
    __tablename__ = "competitor_video_ideas"
    id            = Column(Integer, primary_key=True)
    channel_id    = Column(String, nullable=False, index=True)   # the user's channel
    competitor_id = Column(String, nullable=False)               # the competitor analyzed
    ideas_json    = Column(Text, nullable=False)                  # JSON array of idea objects
    created_at    = Column(DateTime, default=_now)


class ChannelVideoIdeas(Base):
    """Final merged/enriched video ideas per channel — single source of truth."""
    __tablename__ = "channel_video_ideas"
    channel_id   = Column(String, primary_key=True)
    ideas_json   = Column(Text, nullable=False)      # JSON array of idea objects
    source       = Column(String, default="competitor")  # "competitor"|"ai"|"mixed"
    last_updated = Column(DateTime, default=_now, onupdate=_now)


class ThumbnailAnalysis(Base):
    """Per-user thumbnail analysis result. Never deleted — only soft-cleared."""
    __tablename__ = "thumbnail_analyses"
    id                 = Column(String, primary_key=True)   # UUID
    channel_id         = Column(String, nullable=False, index=True)
    thumbnail_hash     = Column(String, nullable=False, index=True)
    thumbnail_b64      = Column(Text,   nullable=False)
    video_title        = Column(String, nullable=True)
    confirmed_keyword  = Column(String, nullable=True)
    format             = Column(String, nullable=True)
    size_bracket       = Column(String, nullable=True)
    uploaded_at        = Column(DateTime, default=_now)
    last_analyzed_at   = Column(DateTime, nullable=True)
    layer1_scores      = Column(Text, nullable=True)    # JSON
    layer2_scores      = Column(Text, nullable=True)    # JSON (null until Layer 2 runs)
    benchmark_comparison = Column(Text, nullable=True)  # JSON
    algorithm_score    = Column(Integer, nullable=True)
    claude_score       = Column(Integer, nullable=True)  # null until Layer 2
    final_score        = Column(Integer, nullable=True)  # null until Layer 2
    niche_avg_score    = Column(Float,   nullable=True)
    user_percentile    = Column(Float,   nullable=True)
    cleared_at         = Column(DateTime, nullable=True)
    linked_video_idea  = Column(Text, nullable=True)    # JSON — full idea object if one was selected


class NicheBenchmarkPool(Base):
    """Shared benchmark pool cache — one entry per keyword+format+size_bracket combo."""
    __tablename__ = "niche_benchmark_pools"
    keyword        = Column(String, primary_key=True)
    format         = Column(String, primary_key=True)
    size_bracket   = Column(String, primary_key=True)
    videos         = Column(Text,   nullable=False)          # JSON array
    layer1_averages = Column(Text,  nullable=True)           # JSON
    created_at     = Column(DateTime, default=_now)
    expires_at     = Column(DateTime, nullable=False)


class CompetitorThumbnailScore(Base):
    """Cached Layer 1 scores for benchmark thumbnails — never recalculated."""
    __tablename__ = "competitor_thumbnail_scores"
    video_id       = Column(String,  primary_key=True)
    thumbnail_url  = Column(String,  nullable=True)
    layer1_scores  = Column(Text,    nullable=True)    # JSON
    algorithm_score = Column(Integer, nullable=True)
    scored_at      = Column(DateTime, default=_now)


class WeeklyReport(Base):
    """One report per channel per week. Never deleted."""
    __tablename__ = "weekly_reports"
    id             = Column(String, primary_key=True)   # UUID
    channel_id     = Column(String, nullable=False, index=True)
    email          = Column(String, nullable=False)
    week_start     = Column(String, nullable=False)     # YYYY-MM-DD (Monday)
    week_end       = Column(String, nullable=False)     # YYYY-MM-DD (Sunday)
    report_data    = Column(Text,   nullable=False)     # JSON
    email_sent     = Column(Boolean, default=False)
    email_sent_at  = Column(DateTime, nullable=True)
    created_at     = Column(DateTime, default=_now)
    opened         = Column(Boolean, default=False)
    unsubscribed   = Column(Boolean, default=False)


class UserEmailPreferences(Base):
    """Per-channel email preferences. Created on first report send."""
    __tablename__ = "user_email_preferences"
    channel_id        = Column(String, primary_key=True)
    email             = Column(String, nullable=False)
    weekly_report     = Column(Boolean, default=True)
    unsubscribe_token = Column(String, nullable=True, unique=True, index=True)
    unsubscribed_at   = Column(DateTime, nullable=True)
    resubscribed_at   = Column(DateTime, nullable=True)
    # Lifecycle email state — null = never sent. Set on successful Resend
    # delivery so the same channel never gets two welcomes / two re-engagements.
    welcome_email_sent_at      = Column(DateTime, nullable=True)
    reengagement_email_sent_at = Column(DateTime, nullable=True)
    # One-off 2026-05-18 free-plan-change announcement. Null = not sent;
    # set on successful Resend delivery so the broadcast is idempotent and
    # a crash mid-run can resume without double-emailing anyone.
    plan_change_email_sent_at  = Column(DateTime, nullable=True)
    created_at        = Column(DateTime, default=_now)


class EmailSequence(Base):
    """Free-to-paid nurture sequence. One row per (user, email_number).

    Seven rows are inserted when a new free user signs up, each with a
    scheduled_at computed from signup time (see app/email_templates/nurture.py
    OFFSET_DAYS). An hourly scheduler job sends whatever is due. Keyed by email
    because that is the account identity in this app (UserAccount.email is the
    PK) and the address we actually send to. channel_id is carried so the send
    loop can honour the existing unsubscribe flag and build unsubscribe links.
    """
    __tablename__ = "email_sequences"
    id           = Column(Integer, primary_key=True, autoincrement=True)
    user_email   = Column(String, nullable=False, index=True)
    channel_id   = Column(String, nullable=True)
    email_number = Column(Integer, nullable=False)   # 1..7
    scheduled_at = Column(DateTime, nullable=False, index=True)
    sent_at      = Column(DateTime, nullable=True)
    status       = Column(String,  default="pending")  # pending|sent|failed|skipped
    attempts     = Column(Integer, default=0)           # send tries; give up after MAX_ATTEMPTS
    created_at   = Column(DateTime, default=_now)
    __table_args__ = (
        UniqueConstraint("user_email", "email_number", name="uq_email_sequence_user_num"),
    )


class UserAccount(Base):
    """One Google account (email). One account can own multiple channels."""
    __tablename__ = "user_accounts"
    email           = Column(String, primary_key=True)
    google_id       = Column(String, nullable=True)
    display_name    = Column(String, nullable=True)
    profile_picture = Column(String, nullable=True)
    created_at      = Column(DateTime, default=_now)
    # Acquisition attribution — captured from URL on the visit that produced the
    # signup, persisted only on first account creation. Never overwritten.
    utm_source      = Column(String, nullable=True)
    utm_medium      = Column(String, nullable=True)
    utm_campaign    = Column(String, nullable=True)
    utm_content     = Column(String, nullable=True)
    utm_term        = Column(String, nullable=True)
    # Geographic data — resolved from signup IP via ip-api.com in background
    country         = Column(String, nullable=True)
    # One-shot tracking for the TOPUP30 campaign so we never double-send
    topup_offer_sent_at = Column(DateTime, nullable=True)


class ChannelRegistry(Base):
    """Every channel ever connected to YTGrowth. Rows are never deleted."""
    __tablename__ = "channel_registry"
    id                 = Column(Integer, primary_key=True, autoincrement=True)
    owner_email        = Column(String, nullable=False, index=True)
    channel_id         = Column(String, nullable=False, index=True)
    channel_name       = Column(String, nullable=True)
    channel_thumbnail  = Column(String, nullable=True)
    subscribers        = Column(Integer, nullable=True)
    connected_at       = Column(DateTime, default=_now)
    disconnected_at    = Column(DateTime, nullable=True)
    is_active          = Column(Boolean, default=True)
    last_audit_at      = Column(DateTime, nullable=True)


class PendingPurchase(Base):
    """A Paddle payment completed before any YouTube channel was connected
    (pay-before-signup flow, 2026-08). Redeemed onto the new channel's
    UserSubscription the first time that email completes Google OAuth."""
    __tablename__ = "pending_purchases"
    id                      = Column(Integer, primary_key=True, autoincrement=True)
    email                   = Column(String, nullable=False, index=True)
    plan                    = Column(String, nullable=False)
    billing_cycle           = Column(String, nullable=True)
    analyses                = Column(Integer, default=0)
    channels                = Column(Integer, default=1)
    is_lifetime             = Column(Boolean, default=False)
    bonus                   = Column(Integer, default=0)
    paddle_customer_id      = Column(String, nullable=True)
    paddle_subscription_id  = Column(String, nullable=True)
    source_id               = Column(String, nullable=True, unique=True)
    redeemed_at             = Column(DateTime, nullable=True)
    redeemed_channel_id     = Column(String, nullable=True)
    created_at              = Column(DateTime, default=_now)


class TopChannelCache(Base):
    """Daily-refreshed cache of top YouTube channels per category. Curated
    handle seed lives in app/top_channels.py; the scheduler refreshes the
    public stats once a day via the YouTube Data API.

    BigInteger on the count columns: a popular channel can easily have
    10B+ total views (PostgreSQL INT maxes at ~2.1B → overflow). Sub
    counts already pushing past INT range for top YouTube channels."""
    __tablename__ = "top_channel_cache"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    category      = Column(String, nullable=False, index=True)
    # `region` is the YouTube search regionCode the discovery query ran
    # against ('global' = no regionCode, otherwise 'US', 'GB', 'CA', etc).
    # Same channel can appear in multiple regions, so the unique index is
    # (category, region, channel_id), not (category, channel_id).
    region        = Column(String, nullable=False, default='global', index=True)
    channel_id    = Column(String, nullable=False, index=True)
    title         = Column(String, nullable=True)
    handle        = Column(String, nullable=True)
    thumbnail     = Column(String, nullable=True)
    # `country` is the channel's own declared country from snippet.country
    # (often null, set by the channel owner). Distinct from `region` above.
    country       = Column(String, nullable=True)
    subscribers   = Column(BigInteger, nullable=True)
    total_views   = Column(BigInteger, nullable=True)
    video_count   = Column(Integer, nullable=True)
    rank          = Column(Integer, nullable=True)
    fetched_at    = Column(DateTime, default=_now, index=True)


class CompetitorAnalysisCache(Base):
    """Full analyze_competitor_with_ai() result per channel+competitor pair."""
    __tablename__ = "competitor_analysis_cache"
    id            = Column(Integer, primary_key=True)
    channel_id    = Column(String, nullable=False, index=True)
    competitor_id = Column(String, nullable=False)
    result_json   = Column(Text,   nullable=False)
    analyzed_at   = Column(DateTime, default=_now)


class CompetitorActivityCache(Base):
    """Dashboard 'recent competitor uploads' feed per user. One row per
    user channel. Persisted to DB (was in-memory) so the 24h TTL survives
    Railway restarts and active dev deploys. Without persistence, every
    redeploy wiped the cache and the next dashboard load paid full price.
    """
    __tablename__ = "competitor_activity_cache"
    channel_id  = Column(String,   primary_key=True)
    result_json = Column(Text,     nullable=False)
    cached_at   = Column(DateTime, default=_now, index=True)


class RelatedTrafficCache(Base):
    """Dashboard 'New traffic from related videos' Feed card. Per-channel
    snapshot of which OTHER YouTube videos sent views to this creator's
    channel in the last N days, via YouTube Analytics
    insightTrafficSourceDetail. 24h TTL. Analytics quota is separate from
    the Data API budget, and the videos.list resolve costs one Data API
    unit per refresh per channel."""
    __tablename__ = "related_traffic_cache"
    channel_id  = Column(String,   primary_key=True)
    result_json = Column(Text,     nullable=False)
    cached_at   = Column(DateTime, default=_now, index=True)


class SearchTermsCache(Base):
    """Dashboard 'Top Search Terms' Feed card. Per-channel snapshot of the
    search queries viewers actually typed to find this creator's videos
    in the last N days, via YouTube Analytics insightTrafficSourceDetail
    filtered to YT_SEARCH. 24h TTL. Analytics quota is separate from the
    Data API budget, so this is free against the 10K daily quota."""
    __tablename__ = "search_terms_cache"
    channel_id  = Column(String,   primary_key=True)
    result_json = Column(Text,     nullable=False)
    cached_at   = Column(DateTime, default=_now, index=True)


class UnansweredCommentCache(Base):
    """Dashboard 'Unanswered Comment' Feed card. Per-channel snapshot of
    one picked unanswered comment (with AI reply drafts) for the user to
    action. 12h TTL — comments are dynamic, but the picker is expensive
    enough (up to 3 commentThreads.list calls = 3 quota units cold) that
    we don't want to re-pick on every Feed load. Invalidated when the user
    actually posts a reply, so the next Feed load picks a different one."""
    __tablename__ = "unanswered_comment_cache"
    channel_id  = Column(String,   primary_key=True)
    result_json = Column(Text,     nullable=False)
    cached_at   = Column(DateTime, default=_now, index=True)


class AIOutputCache(Base):
    """Cross-user cache for Claude / Haiku outputs, keyed by input
    fingerprint (SHA-256 of function name + sorted JSON of relevant
    inputs). Two users feeding identical input to a Claude analysis
    pay once: the first user fires the call and writes the row; every
    subsequent user reads from this table at zero AI cost.

    function_name is stored alongside the hash so we can debug, audit
    spend per function, and invalidate by function family if a prompt
    template changes."""
    __tablename__ = "ai_output_cache"
    input_hash    = Column(String,   primary_key=True)
    function_name = Column(String,   nullable=False, index=True)
    output_json   = Column(Text,     nullable=False)
    cached_at     = Column(DateTime, default=_now, index=True)
    hit_count     = Column(Integer,  default=0)


class CacheHitSnapshot(Base):
    """Daily snapshot of cache hit counts — moat item #3 (see DATA-STUDIES.md).

    One row per (date, source, cache_key): a nightly scheduler job copies the
    current hit_count of every non-zero row in youtube_search_cache (source
    'search') and ai_output_cache (source 'ai') so demand becomes a time
    series instead of a single overwritten total. Costs zero YouTube quota;
    it is a pure DB copy.

    `label` preserves the human-readable identity (original_query for search
    rows, function_name for AI rows) because the weekly cache cleanup deletes
    low-hit cache rows, and without the label here the snapshot would decay
    into unreadable hashes. No user identities are stored — the caches are
    cross-user by design, so this logs aggregate demand from both logged-in
    users and the anonymous free tools."""
    __tablename__ = "cache_hit_snapshots"
    snapshot_date = Column(Date,    primary_key=True)
    source        = Column(String,  primary_key=True)   # 'search' | 'ai'
    cache_key     = Column(String,  primary_key=True)
    label         = Column(String,  nullable=True)
    hit_count     = Column(Integer, nullable=False)


class ChannelMetricSnapshot(Base):
    """Weekly snapshot of channel-level public stats — moat item #3b (see
    DATA-STUDIES.md). One row per (date, channel_id). A weekly scheduler job
    collects every channel id we know about (ChannelRegistry, TopChannelCache,
    and id-keyed PublicChannelStatsCache rows) and saves subscribers, total
    views, and video count instead of overwriting them, so channel growth
    becomes measurable over time ("how fast do finance channels grow").

    Cost: batched channels.list at 1 unit per 50 channels, so even 10,000
    channels is 200 units/week. `category` carries the TopChannelCache
    category when known, else null. Only public stats are stored, never
    owner identities."""
    __tablename__ = "channel_metric_snapshots"
    snapshot_date = Column(Date,       primary_key=True)
    channel_id    = Column(String,     primary_key=True)
    subscribers   = Column(BigInteger, nullable=True)
    total_views   = Column(BigInteger, nullable=True)
    video_count   = Column(Integer,    nullable=True)
    category      = Column(String,     nullable=True)


class ChannelVideo(Base):
    """Upload history per tracked channel — moat item #3c (DATA-STUDIES.md).

    One row per discovered video, written once and never overwritten. The
    weekly video-snapshots job walks each tracked channel's uploads playlist
    (first page, 1 unit/channel) and inserts anything new, then fetches
    duration + initial stats for the new ids in batched videos.list calls.
    published_at + duration_seconds power the cadence, best-time-to-post,
    and Shorts-mix studies; is_short is derived (duration <= 62s)."""
    __tablename__ = "channel_videos"
    video_id         = Column(String,  primary_key=True)
    channel_id       = Column(String,  nullable=False, index=True)
    title            = Column(String,  nullable=True)
    published_at     = Column(DateTime, nullable=True, index=True)
    duration_seconds = Column(Integer, nullable=True)
    is_short         = Column(Boolean, nullable=True)
    discovered_at    = Column(DateTime, default=_now)


class VideoMetricSnapshot(Base):
    """Weekly view/like/comment counts per recent video — moat item #3d.

    One row per (date, video_id) for videos younger than TRACK_DAYS at run
    time, so we can measure how videos accumulate views over their first
    months ("how videos age" studies). Older videos stop being tracked
    automatically, which keeps the weekly quota cost flat."""
    __tablename__ = "video_metric_snapshots"
    snapshot_date = Column(Date,       primary_key=True)
    video_id      = Column(String,     primary_key=True)
    views         = Column(BigInteger, nullable=True)
    likes         = Column(BigInteger, nullable=True)
    comments      = Column(BigInteger, nullable=True)


class PublicChannelStatsCache(Base):
    """Public /tools/youtube-channel-stats-checker lookup cache.
    Anonymous, no-auth endpoint that costs 3 YouTube units per lookup
    (channels.list + playlistItems.list + videos.list). DB-persisted so
    bots/scrapers can't drain the quota by hammering the endpoint after
    each Railway restart wipes an in-memory cache.

    cache_key is "<kind>:<value>" — e.g. "handle:@mrbeast" or
    "id:UCxxx..."."""
    __tablename__ = "public_channel_stats_cache"
    cache_key   = Column(String,   primary_key=True)
    result_json = Column(Text,     nullable=False)
    cached_at   = Column(DateTime, default=_now, index=True)


class PublicChannelAuditCache(Base):
    """Public /tools/youtube-channel-audit cache: raw public channel data for
    24h, so the score (computed per request) never re-spends quota.

    cache_key is "id:UC..." (the data) or "handle:@name" (an alias row,
    {"channel_id": "UC..."}). Cleaned by scripts/cleanup_public_stats_cache.py."""
    __tablename__ = "public_channel_audit_cache"
    cache_key   = Column(String,   primary_key=True)
    result_json = Column(Text,     nullable=False)
    cached_at   = Column(DateTime, default=_now, index=True)


class OutliersSearchCache(Base):
    """
    One row per channel — the single most recent Outliers search the user ran.
    Results persist across refresh / logout / tab switch. The only way they
    clear is a new search (overwrites this row) or explicit user clear.
    """
    __tablename__ = "outliers_search_cache"
    channel_id        = Column(String, primary_key=True)
    query             = Column(Text,   nullable=False)   # the title the user typed
    confirmed_keyword = Column(Text,   default="")       # picked / manually-entered intent
    result_json       = Column(Text,   nullable=False)   # full search payload
    updated_at        = Column(DateTime, default=_now, onupdate=_now)


class SeoOptimization(Base):
    """
    One row per video the user optimized via SEO Optimizer (/seo/update-video).
    Snapshots the pre-update stats so we can compare against current stats later
    and prove the tool moved the numbers. Never deleted.
    """
    __tablename__ = "seo_optimizations"
    id                  = Column(Integer, primary_key=True, autoincrement=True)
    channel_id          = Column(String, nullable=False, index=True)
    video_id            = Column(String, nullable=False, index=True)
    thumbnail_url       = Column(Text,   nullable=True)
    # Before snapshot (captured the moment the user clicked Update)
    before_title        = Column(Text,   nullable=True)
    before_description  = Column(Text,   nullable=True)
    before_views        = Column(Integer, default=0)
    before_likes        = Column(Integer, default=0)
    before_comments     = Column(Integer, default=0)
    # What the user changed to
    after_title         = Column(Text,   nullable=True)
    after_description   = Column(Text,   nullable=True)
    optimized_at        = Column(DateTime, default=_now)
    # Latest refreshed stats (populated lazily)
    current_views       = Column(Integer, default=0)
    current_likes       = Column(Integer, default=0)
    current_comments    = Column(Integer, default=0)
    stats_refreshed_at  = Column(DateTime, default=_now)


class Milestone(Base):
    """One row per milestone tier a channel has crossed. (channel_id, category, tier) is unique."""
    __tablename__ = "milestones"
    id           = Column(Integer, primary_key=True, autoincrement=True)
    channel_id   = Column(String, nullable=False, index=True)
    category     = Column(String, nullable=False)   # 'subs' | 'views' | 'watch_hours' | 'uploads'
    tier         = Column(Integer, nullable=False)  # threshold crossed
    achieved_at  = Column(DateTime, default=_now)


class SeoAnalysisCache(Base):
    """
    One row per SEO Optimizer analysis a user has run. Lets the Reports
    tab show past reports (with the original title, intent, scores, and
    optional description output) and reopen any of them in the main
    editor. Dedup on (channel_id, title_lower) — re-running the same
    title updates the existing row instead of stacking duplicates.

    Fields mirror the client-side seoOptimizer_v1 localStorage shape
    so reopen is a straight rehydration.
    """
    __tablename__ = "seo_analysis_cache"
    id                = Column(Integer, primary_key=True, autoincrement=True)
    channel_id        = Column(String, nullable=False, index=True)
    title             = Column(Text, nullable=False)                 # original title typed by user
    title_lower       = Column(String, nullable=False, index=True)   # lowercased, trimmed — used for dedup
    confirmed_keyword = Column(Text, default="")                     # intent they picked (may be empty)
    result_json       = Column(Text, nullable=False)                 # full /seo/analyze response
    selected_title    = Column(Text, nullable=True)                  # suggestion they picked (if any)
    current_desc      = Column(Text, nullable=True)                  # description input when /seo/generate-description ran
    desc_result_json  = Column(Text, nullable=True)                  # /seo/generate-description output
    desc_keywords_json = Column(Text, nullable=True)                 # top_keywords from description run
    created_at        = Column(DateTime, default=_now)
    updated_at        = Column(DateTime, default=_now, onupdate=_now)


class KeywordsResearchCache(Base):
    """
    One row per Keywords research run a user has completed. Lets the Reports
    tab show past research (original keyword, confirmed intent, full result)
    and reopen any of them in the main editor. Dedup on
    (channel_id, keyword_lower) — re-running the same keyword updates the
    existing row instead of stacking duplicates.
    """
    __tablename__ = "keywords_research_cache"
    id                = Column(Integer, primary_key=True, autoincrement=True)
    channel_id        = Column(String, nullable=False, index=True)
    keyword           = Column(Text, nullable=False)
    keyword_lower     = Column(String, nullable=False, index=True)
    confirmed_keyword = Column(Text, default="")
    result_json       = Column(Text, nullable=False)
    created_at        = Column(DateTime, default=_now)
    updated_at        = Column(DateTime, default=_now, onupdate=_now)


class OutliersReport(Base):
    """
    Persisted Outliers search reports — the paid-once pool the user can always
    come back to. One row per charged /outliers/search. Dedup on
    (channel_id, query_lower, confirmed_keyword_lower) so re-running the same
    query updates the existing row. Distinct from OutliersSearchCache which
    only holds the single most-recent search for the in-page restore.
    """
    __tablename__ = "outliers_reports"
    id                      = Column(Integer, primary_key=True, autoincrement=True)
    channel_id              = Column(String, nullable=False, index=True)
    query                   = Column(Text, nullable=False)
    query_lower             = Column(String, nullable=False, index=True)
    confirmed_keyword       = Column(Text, default="")
    confirmed_keyword_lower = Column(String, default="")
    result_json             = Column(Text, nullable=False)
    created_at              = Column(DateTime, default=_now)
    updated_at              = Column(DateTime, default=_now, onupdate=_now)


class VideoAutopsyCache(Base):
    """
    Persisted post-publish autopsy reports — one per (channel_id, video_id).
    Re-running an autopsy on the same video updates the existing row instead
    of stacking duplicates. The Autopsy page Reports tab reads from here.
    """
    __tablename__ = "video_autopsy_cache"
    id          = Column(Integer, primary_key=True, autoincrement=True)
    channel_id  = Column(String, nullable=False, index=True)
    video_id    = Column(String, nullable=False, index=True)
    video_title = Column(Text, nullable=False)
    result_json = Column(Text, nullable=False)
    created_at  = Column(DateTime, default=_now)
    updated_at  = Column(DateTime, default=_now, onupdate=_now)


class FreeTierFeatureUsage(Base):
    """
    Tracks one-run-per-cycle usage of the feature-level gate for free-tier
    users. Only the ONE_RUN features write here (thumbnail_score, keywords,
    competitors). A row means "this channel used this feature during the
    subscription cycle that ended at `cycle_reset`".

    `cycle_reset` is the subscription.reset_date at time of use — comparing
    it to the subscription's *current* reset_date tells us whether the
    usage falls inside the current cycle. Once reset_date moves forward,
    old rows no longer count.

    Distinct from the credit pool (user_subscriptions.monthly_used) — this
    is feature-level access control, not per-call credits.
    """
    __tablename__ = "free_tier_feature_usage"
    id            = Column(Integer, primary_key=True, autoincrement=True)
    channel_id    = Column(String, nullable=False, index=True)
    feature       = Column(String, nullable=False)   # 'thumbnail_score' | 'keywords' | 'competitors'
    cycle_reset   = Column(DateTime, nullable=False) # the sub's reset_date at time of use
    used_at       = Column(DateTime, default=_now)


class NicheOutlierCache(Base):
    """Legacy: one row per broad niche category — the previous "winning in your
    niche" pick. Kept so existing rows aren't orphaned, but no longer read in
    the hot path. Replaced by ChannelNicheOutlierCache (per-channel).
    """
    __tablename__ = "niche_outlier_cache"
    niche          = Column(String, primary_key=True)  # one of CATEGORIES
    video_id       = Column(String, nullable=False)
    title          = Column(Text, nullable=False)
    channel_title  = Column(String, nullable=False)
    channel_id     = Column(String, nullable=False)
    thumbnail_url  = Column(String, nullable=False)
    view_count     = Column(BigInteger, nullable=False)
    sub_ratio      = Column(Integer, nullable=False)   # views / channel subs, rounded
    published_at   = Column(DateTime, nullable=False)
    outlier_score  = Column(Integer, nullable=False)   # 0-100
    why_working    = Column(Text, nullable=False)      # JSON list of 3 bullet strings
    angle_template = Column(Text, nullable=False)      # Suggested title template
    angle_keyword  = Column(String, nullable=True)     # Search keyword to target
    refreshed_at   = Column(DateTime, default=_now, onupdate=_now)


class ChannelNicheOutlierCache(Base):
    """One row per creator. The home dashboard's niche outlier card.

    Runs the SAME app.outliers.search_outliers pipeline the paid Outliers
    feature uses, with the creator's real channel_id, real subscriber count,
    and niche keywords extracted from their own channel + recent titles
    (extract_niche_keywords). The output is the #1 outlier video relevant to
    this specific creator, not a shared "niche bucket" result.

    Refresh policy: TTL 7 days. After expiry, callers serve the stale row
    and kick a background refresh, so the UI never blocks once a creator
    has a cached pick.
    """
    __tablename__ = "channel_niche_outlier_cache"
    channel_id     = Column(String, primary_key=True)
    detected_niche = Column(String, nullable=True)     # display label (gaming, beauty, ...)
    niche_keywords = Column(Text, nullable=True)       # JSON list of the keywords used
    query_used     = Column(Text, nullable=True)       # the search_outliers query string

    video_id       = Column(String, nullable=False)
    title          = Column(Text, nullable=False)
    channel_title  = Column(String, nullable=False)
    src_channel_id = Column(String, nullable=False)    # the outlier video's channel
    thumbnail_url  = Column(String, nullable=False)
    view_count     = Column(BigInteger, nullable=False)
    sub_ratio      = Column(Integer, nullable=False)
    published_at   = Column(DateTime, nullable=False)
    outlier_score  = Column(Integer, nullable=False)   # 0-100
    why_working    = Column(Text, nullable=False)      # JSON list (+ optional __reasoning__: prefix)
    angle_template = Column(Text, nullable=False)
    angle_keyword  = Column(String, nullable=True)
    refreshed_at   = Column(DateTime, default=_now, onupdate=_now)


class FeatureRequest(Base):
    """User-submitted feature requests. Captured from Settings; surfaces in Admin
    for triage. Status cycles new → planned → shipped (or declined). Never deleted."""
    __tablename__ = "feature_requests"
    id           = Column(Integer, primary_key=True, autoincrement=True)
    email        = Column(String, nullable=False, index=True)
    display_name = Column(String, nullable=True)
    title        = Column(String, nullable=False)
    description  = Column(Text,   nullable=False)
    status       = Column(String, default="new")  # new | planned | shipped | declined
    admin_note   = Column(Text,   nullable=True)
    created_at   = Column(DateTime, default=_now)


class EmailLead(Base):
    """Anonymous blog-visitor email capture (NewsletterCapture.jsx). Not tied to
    a UserAccount — this is a pre-signup lead list, not a logged-in user's
    email preferences (see UserEmailPreferences for that). source holds the
    blog slug the capture fired on, for measuring which posts convert."""
    __tablename__ = "email_leads"
    id         = Column(Integer, primary_key=True, autoincrement=True)
    email      = Column(String, nullable=False, unique=True, index=True)
    source     = Column(String, nullable=True)
    created_at = Column(DateTime, default=_now)
    updated_at   = Column(DateTime, default=_now, onupdate=_now)


import os
DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///ytgrowth.db")
# Railway provides postgres:// but SQLAlchemy needs postgresql://
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Pin the dialect driver explicitly. A bare "postgresql://" leaves
# SQLAlchemy to pick a default DBAPI, and newer SQLAlchemy versions try
# psycopg (v3) before psycopg2, even though only psycopg2-binary is
# installed (requirements.txt). That mismatch crashed every request with
# "ModuleNotFoundError: No module named 'psycopg'" on 2026-09-25, taking
# the whole site down since nothing in the app boots without this engine.
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)

# Best-effort schema bootstrap. If Postgres is unreachable at boot (Railway host
# outage, network blip), do NOT crash the import — let the app start so the
# frontend, healthchecks, and non-DB endpoints stay up. DB-dependent endpoints
# will return their own errors when they try SessionLocal().
try:
    Base.metadata.create_all(engine)
except Exception as _e:
    print(f"[boot] Base.metadata.create_all skipped (DB unreachable): {_e}")

# ── Incremental migrations (idempotent) ───────────────────────────────────────
from sqlalchemy import text as _text
try:
  with engine.connect() as _conn:
    for _stmt in [
        "ALTER TABLE thumbnail_analyses ADD COLUMN linked_video_idea TEXT",
        "ALTER TABLE weekly_reports ADD COLUMN opened BOOLEAN DEFAULT 0",
        "ALTER TABLE weekly_reports ADD COLUMN unsubscribed BOOLEAN DEFAULT 0",
        "ALTER TABLE user_email_preferences ADD COLUMN unsubscribe_token TEXT",
        # TIMESTAMP not DATETIME — Postgres has no DATETIME type, ALTERs fail
        # silently on prod and these columns never get created. SQLite accepts
        # TIMESTAMP via type affinity, so this works on both.
        "ALTER TABLE user_email_preferences ADD COLUMN resubscribed_at TIMESTAMP",
        "ALTER TABLE user_email_preferences ADD COLUMN welcome_email_sent_at TIMESTAMP",
        "ALTER TABLE user_email_preferences ADD COLUMN reengagement_email_sent_at TIMESTAMP",
        "ALTER TABLE user_email_preferences ADD COLUMN plan_change_email_sent_at TIMESTAMP",
        "ALTER TABLE user_sessions ADD COLUMN owner_email TEXT",
        # youtube_search_cache predates the last_hit_at column on prod; without
        # this ALTER every full-row ORM read/write of the table errors on
        # Postgres (caught 2026-07-17 when the keyword seed script's writes
        # failed with UndefinedColumn).
        "ALTER TABLE youtube_search_cache ADD COLUMN last_hit_at TIMESTAMP",
        "CREATE INDEX IF NOT EXISTS ix_youtube_search_cache_last_hit_at ON youtube_search_cache (last_hit_at)",
        "CREATE TABLE IF NOT EXISTS user_accounts (email TEXT PRIMARY KEY, google_id TEXT, display_name TEXT, profile_picture TEXT, created_at DATETIME)",
        "ALTER TABLE user_accounts ADD COLUMN utm_source TEXT",
        "ALTER TABLE user_accounts ADD COLUMN utm_medium TEXT",
        "ALTER TABLE user_accounts ADD COLUMN utm_campaign TEXT",
        "ALTER TABLE user_accounts ADD COLUMN utm_content TEXT",
        "ALTER TABLE user_accounts ADD COLUMN utm_term TEXT",
        "ALTER TABLE user_accounts ADD COLUMN topup_offer_sent_at TIMESTAMP",
        "CREATE TABLE IF NOT EXISTS channel_registry (id INTEGER PRIMARY KEY AUTOINCREMENT, owner_email TEXT NOT NULL, channel_id TEXT NOT NULL, channel_name TEXT, channel_thumbnail TEXT, subscribers INTEGER, connected_at DATETIME, disconnected_at DATETIME, is_active BOOLEAN DEFAULT 1, last_audit_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_channel_registry_channel_id ON channel_registry (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_channel_registry_owner_email ON channel_registry (owner_email)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_channel_registry_owner_channel ON channel_registry (owner_email, channel_id)",
        "CREATE TABLE IF NOT EXISTS competitor_analysis_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, competitor_id TEXT NOT NULL, result_json TEXT NOT NULL, analyzed_at DATETIME)",
        # Dashboard 'recent competitor uploads' feed — DB-persisted cache
        # so the 24h TTL survives Railway restarts. One row per user channel.
        "CREATE TABLE IF NOT EXISTS competitor_activity_cache (channel_id TEXT PRIMARY KEY, result_json TEXT NOT NULL, cached_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_competitor_activity_cache_cached_at ON competitor_activity_cache (cached_at)",
        # Dashboard 'new traffic from related videos' Feed card — per-channel
        # 24h cache of the YouTube Analytics traffic-source detail.
        "CREATE TABLE IF NOT EXISTS related_traffic_cache (channel_id TEXT PRIMARY KEY, result_json TEXT NOT NULL, cached_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_related_traffic_cache_cached_at ON related_traffic_cache (cached_at)",
        # Public channel stats lookup cache — anonymous tool, bot-vulnerable.
        # DB-backed so restarts don't wipe the cache and re-expose us to a
        # flood of fresh API calls on the next 500 unique lookups.
        "CREATE TABLE IF NOT EXISTS public_channel_stats_cache (cache_key TEXT PRIMARY KEY, result_json TEXT NOT NULL, cached_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_public_channel_stats_cache_cached_at ON public_channel_stats_cache (cached_at)",
        "CREATE TABLE IF NOT EXISTS public_channel_audit_cache (cache_key TEXT PRIMARY KEY, result_json TEXT NOT NULL, cached_at TIMESTAMP)",
        "CREATE INDEX IF NOT EXISTS ix_public_channel_audit_cache_cached_at ON public_channel_audit_cache (cached_at)",
        # Cross-user cache for Claude/Haiku outputs. One row per unique
        # input fingerprint. Saves Anthropic spend when two users feed
        # the same input to the same analysis (e.g. analyze_keywords on
        # a popular seed like 'fitness tips').
        "CREATE TABLE IF NOT EXISTS ai_output_cache (input_hash TEXT PRIMARY KEY, function_name TEXT NOT NULL, output_json TEXT NOT NULL, cached_at DATETIME, hit_count INTEGER DEFAULT 0)",
        "CREATE INDEX IF NOT EXISTS ix_ai_output_cache_function_name ON ai_output_cache (function_name)",
        "CREATE INDEX IF NOT EXISTS ix_ai_output_cache_cached_at ON ai_output_cache (cached_at)",
        # Top channels per category — daily-refreshed cache. Curated handle
        # seed lives in app/top_channels.py; the scheduler refreshes stats
        # via the YouTube Data API. BIGINT on count columns: top YouTube
        # channels routinely exceed PostgreSQL INT max (~2.1B) on views.
        "CREATE TABLE IF NOT EXISTS top_channel_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT NOT NULL, channel_id TEXT NOT NULL, title TEXT, handle TEXT, thumbnail TEXT, country TEXT, subscribers BIGINT, total_views BIGINT, video_count INTEGER, rank INTEGER, fetched_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_top_channel_cache_category ON top_channel_cache (category)",
        "CREATE INDEX IF NOT EXISTS ix_top_channel_cache_channel_id ON top_channel_cache (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_top_channel_cache_fetched_at ON top_channel_cache (fetched_at)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_top_channel_cache_cat_channel ON top_channel_cache (category, channel_id)",
        # Widen subscribers + total_views from INT to BIGINT for any
        # already-deployed table (PostgreSQL: INT capped at ~2.1B; top
        # channels easily exceed that on views). SQLite is lenient on
        # column types so the no-op there is fine.
        "ALTER TABLE top_channel_cache ALTER COLUMN subscribers TYPE BIGINT",
        "ALTER TABLE top_channel_cache ALTER COLUMN total_views TYPE BIGINT",
        # Phase 2b: per-country dimension. Same channel can show up in
        # multiple regions (a US-based MrBeast appears in global + US + UK
        # leaderboards), so add `region` and rebuild the unique index.
        "ALTER TABLE top_channel_cache ADD COLUMN region TEXT DEFAULT 'global' NOT NULL",
        "UPDATE top_channel_cache SET region='global' WHERE region IS NULL",
        "CREATE INDEX IF NOT EXISTS ix_top_channel_cache_region ON top_channel_cache (region)",
        # Replace the old unique (category, channel_id) — would now collide
        # across regions — with (category, region, channel_id).
        "DROP INDEX IF EXISTS uq_top_channel_cache_cat_channel",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_top_channel_cache_cat_region_channel ON top_channel_cache (category, region, channel_id)",
        "CREATE TABLE IF NOT EXISTS milestones (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, category TEXT NOT NULL, tier INTEGER NOT NULL, achieved_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_milestones_channel_id ON milestones (channel_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_milestones_channel_cat_tier ON milestones (channel_id, category, tier)",
        # Free-tier feature-level gate table (thumbnail_score / keywords / competitors one-run tracking)
        "CREATE TABLE IF NOT EXISTS free_tier_feature_usage (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, feature TEXT NOT NULL, cycle_reset DATETIME NOT NULL, used_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_free_tier_feature_usage_channel_id ON free_tier_feature_usage (channel_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_free_tier_feature_usage_cycle ON free_tier_feature_usage (channel_id, feature, cycle_reset)",
        # SEO Optimizer report history — every charged /seo/analyze run persisted
        # (dedup per channel+title) so users can reopen past reports in the editor.
        "CREATE TABLE IF NOT EXISTS seo_analysis_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, title TEXT NOT NULL, title_lower TEXT NOT NULL, confirmed_keyword TEXT DEFAULT '', result_json TEXT NOT NULL, selected_title TEXT, current_desc TEXT, desc_result_json TEXT, desc_keywords_json TEXT, created_at DATETIME, updated_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_seo_analysis_cache_channel_id ON seo_analysis_cache (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_seo_analysis_cache_title_lower ON seo_analysis_cache (title_lower)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_seo_analysis_cache_channel_title ON seo_analysis_cache (channel_id, title_lower)",
        # Keywords research report history — every charged /keywords/research run
        # persisted (dedup per channel+keyword) so users can reopen past reports.
        "CREATE TABLE IF NOT EXISTS keywords_research_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, keyword TEXT NOT NULL, keyword_lower TEXT NOT NULL, confirmed_keyword TEXT DEFAULT '', result_json TEXT NOT NULL, created_at DATETIME, updated_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_keywords_research_cache_channel_id ON keywords_research_cache (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_keywords_research_cache_keyword_lower ON keywords_research_cache (keyword_lower)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_keywords_research_cache_channel_keyword ON keywords_research_cache (channel_id, keyword_lower)",
        # Video autopsy reports — one per (channel_id, video_id), dedup so a
        # re-run overwrites. Read by the Autopsy page Reports tab.
        "CREATE TABLE IF NOT EXISTS video_autopsy_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, video_id TEXT NOT NULL, video_title TEXT NOT NULL, result_json TEXT NOT NULL, created_at DATETIME, updated_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_video_autopsy_cache_channel_id ON video_autopsy_cache (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_video_autopsy_cache_video_id ON video_autopsy_cache (video_id)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_video_autopsy_cache_channel_video ON video_autopsy_cache (channel_id, video_id)",
        # Outliers report history — every charged /outliers/search run persisted
        # (dedup per channel+query+intent) so users can reopen past reports.
        "CREATE TABLE IF NOT EXISTS outliers_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, query TEXT NOT NULL, query_lower TEXT NOT NULL, confirmed_keyword TEXT DEFAULT '', confirmed_keyword_lower TEXT DEFAULT '', result_json TEXT NOT NULL, created_at DATETIME, updated_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_outliers_reports_channel_id ON outliers_reports (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_outliers_reports_query_lower ON outliers_reports (query_lower)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_outliers_reports_channel_query_intent ON outliers_reports (channel_id, query_lower, confirmed_keyword_lower)",
        # RETIRED 2026-07-26. This ran unconditionally on every boot and set
        # monthly_allowance = 5 for every row under 20, which include brand
        # new signups (allowance = 0 as of the no-free-trial change). Left
        # running, it would silently re-grant 5 free credits to every new
        # signup on the very next deploy. It already did its one-time job
        # migrating the pre-2026-05-18 cohort; every existing account has
        # long since converged, so removing it changes nothing for them.
        # Do NOT re-add a blanket "allowance < N" backfill here again.
        # Clamp carried-over usage so a legacy heavy user (e.g. old 9999
        # allowance, used 8) can't show a negative remaining. Floors the
        # trial at "0 of 5 left", never below.
        "UPDATE user_subscriptions SET monthly_used = 5 WHERE monthly_allowance = 5 AND monthly_used > 5",
        # Rename paddle_* → lemonsqueezy_* (legacy; kept idempotent)
        "ALTER TABLE user_subscriptions RENAME COLUMN paddle_subscription_id TO lemonsqueezy_subscription_id",
        "ALTER TABLE user_subscriptions RENAME COLUMN paddle_customer_id TO lemonsqueezy_customer_id",
        # Rename lemonsqueezy_* → paddle_* (migrating back to Paddle)
        "ALTER TABLE user_subscriptions RENAME COLUMN lemonsqueezy_subscription_id TO paddle_subscription_id",
        "ALTER TABLE user_subscriptions RENAME COLUMN lemonsqueezy_customer_id TO paddle_customer_id",
        # AI Coach chat allowance bucket. Separate from analyses so chat
        # doesn't burn audit credits. Backfill defaults set per plan below.
        "ALTER TABLE user_subscriptions ADD COLUMN chat_allowance INTEGER DEFAULT 10",
        "ALTER TABLE user_subscriptions ADD COLUMN chat_used INTEGER DEFAULT 0",
        # Plan-specific defaults: backfill rows that still have the schema
        # default. Free=10 (already there), Solo=30, Growth=100, Agency=300.
        # Lifetime variants mirror their non-lifetime tier.
        "UPDATE user_subscriptions SET chat_allowance = 30  WHERE plan IN ('solo',   'lifetime_solo')   AND chat_allowance = 10",
        "UPDATE user_subscriptions SET chat_allowance = 100 WHERE plan IN ('growth', 'lifetime_growth') AND chat_allowance = 10",
        "UPDATE user_subscriptions SET chat_allowance = 300 WHERE plan IN ('agency', 'lifetime_agency') AND chat_allowance = 10",
        # AI Coach conversation history. One row per message turn.
        "CREATE TABLE IF NOT EXISTS chat_messages (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL, created_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_chat_messages_channel_id ON chat_messages (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_chat_messages_created_at ON chat_messages (created_at)",
        # Video Ideas proof cache. Top videos ranking for each idea keyword.
        "CREATE TABLE IF NOT EXISTS idea_proof_cache (id INTEGER PRIMARY KEY AUTOINCREMENT, keyword_lower TEXT NOT NULL, keyword TEXT NOT NULL, result_json TEXT NOT NULL, refreshed_at DATETIME)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_idea_proof_cache_keyword_lower ON idea_proof_cache (keyword_lower)",
        "CREATE INDEX IF NOT EXISTS ix_idea_proof_cache_refreshed_at ON idea_proof_cache (refreshed_at)",
        # Generic cross-user YouTube search cache. Keyed by full query
        # signature so SEO Studio + Outliers + Keyword Research share hits.
        # hit_count + last_hit_at let the nightly warmer pre-refresh the
        # queries users actually run instead of a hardcoded guess list.
        "CREATE TABLE IF NOT EXISTS youtube_search_cache (cache_key TEXT PRIMARY KEY, result_json TEXT NOT NULL, cached_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_youtube_search_cache_cached_at ON youtube_search_cache (cached_at)",
        # Backfill columns onto already-deployed tables. Each ALTER is
        # idempotently retried; failures (column already exists) are
        # silently swallowed by the migration runner below.
        "ALTER TABLE youtube_search_cache ADD COLUMN original_query TEXT",
        "ALTER TABLE youtube_search_cache ADD COLUMN hit_count INTEGER DEFAULT 0",
        "ALTER TABLE youtube_search_cache ADD COLUMN last_hit_at DATETIME",
        "CREATE INDEX IF NOT EXISTS ix_youtube_search_cache_hit_count ON youtube_search_cache (hit_count)",
        "CREATE INDEX IF NOT EXISTS ix_youtube_search_cache_last_hit_at ON youtube_search_cache (last_hit_at)",
        # Chat conversations — sidebar rail support. Each channel now has
        # many conversations instead of one rolling thread.
        "CREATE TABLE IF NOT EXISTS chat_conversations (id INTEGER PRIMARY KEY AUTOINCREMENT, channel_id TEXT NOT NULL, title TEXT, created_at DATETIME, last_message_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_chat_conversations_channel_id ON chat_conversations (channel_id)",
        "CREATE INDEX IF NOT EXISTS ix_chat_conversations_last_message_at ON chat_conversations (last_message_at)",
        "ALTER TABLE chat_messages ADD COLUMN conversation_id INTEGER",
        "CREATE INDEX IF NOT EXISTS ix_chat_messages_conversation_id ON chat_messages (conversation_id)",
        # Free-to-paid nurture sequence. Created by create_all too; this CREATE
        # is the belt-and-suspenders path, and the ALTER adds the retry counter
        # onto the table already deployed by the first nurture push.
        "CREATE TABLE IF NOT EXISTS email_sequences (id INTEGER PRIMARY KEY AUTOINCREMENT, user_email TEXT NOT NULL, channel_id TEXT, email_number INTEGER NOT NULL, scheduled_at DATETIME NOT NULL, sent_at DATETIME, status TEXT DEFAULT 'pending', created_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_email_sequences_user_email ON email_sequences (user_email)",
        "CREATE INDEX IF NOT EXISTS ix_email_sequences_scheduled_at ON email_sequences (scheduled_at)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_email_sequence_user_num ON email_sequences (user_email, email_number)",
        "ALTER TABLE email_sequences ADD COLUMN attempts INTEGER DEFAULT 0",
        # Pay-before-signup (2026-08): a Paddle purchase made before any
        # channel is connected. Redeemed onto the channel's UserSubscription
        # the first time that email completes Google OAuth.
        "CREATE TABLE IF NOT EXISTS pending_purchases (id INTEGER PRIMARY KEY AUTOINCREMENT, email TEXT NOT NULL, plan TEXT NOT NULL, billing_cycle TEXT, analyses INTEGER DEFAULT 0, channels INTEGER DEFAULT 1, is_lifetime BOOLEAN DEFAULT 0, bonus INTEGER DEFAULT 0, paddle_customer_id TEXT, paddle_subscription_id TEXT, source_id TEXT, redeemed_at DATETIME, redeemed_channel_id TEXT, created_at DATETIME)",
        "CREATE INDEX IF NOT EXISTS ix_pending_purchases_email ON pending_purchases (email)",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_pending_purchases_source_id ON pending_purchases (source_id)",
    ]:
        try:
            _conn.execute(_text(_stmt))
            _conn.commit()
        except Exception:
            # Column already exists or rename already done.
            # Postgres marks the whole transaction as aborted on any error and
            # refuses every subsequent statement until rollback — without this,
            # one early "column already exists" silently kills the rest of the
            # migration list. Rollback so the next statement starts fresh.
            try:
                _conn.rollback()
            except Exception:
                pass
except Exception as _e:
    print(f"[boot] incremental migrations skipped (DB unreachable): {_e}")

# Sign-in schema safety net (2026-12-24). The tables the Google sign-in writes
# to must carry every column the models expect, or the upsert fails. Compare
# each model against the live table and add any missing column (always as
# nullable, with the model's own type). Idempotent; logs each column added.
def _add_missing_columns(tables):
    from sqlalchemy import inspect as _inspect
    try:
        _insp = _inspect(engine)
        with engine.connect() as _conn:
            for _model in tables:
                _t = _model.__table__
                if not _insp.has_table(_t.name):
                    continue
                _have = {c["name"] for c in _insp.get_columns(_t.name)}
                for _col in _t.columns:
                    if _col.name in _have:
                        continue
                    _type = _col.type.compile(dialect=engine.dialect)
                    try:
                        _conn.execute(_text(f'ALTER TABLE {_t.name} ADD COLUMN {_col.name} {_type}'))
                        _conn.commit()
                        print(f"[boot] added missing column {_t.name}.{_col.name} ({_type})")
                    except Exception as _e:
                        print(f"[boot] could not add {_t.name}.{_col.name}: {_e}")
                        try:
                            _conn.rollback()
                        except Exception:
                            pass
    except Exception as _e:
        print(f"[boot] column check skipped: {_e}")


_add_missing_columns([UserAccount, UserSubscription, UserEmailPreferences, PendingPurchase, ChannelRegistry])

# SQLite fallback: RENAME COLUMN is unsupported on older SQLite — add new columns and copy data
try:
  with engine.connect() as _conn:
    for _stmt in [
        "ALTER TABLE user_subscriptions ADD COLUMN paddle_subscription_id TEXT",
        "ALTER TABLE user_subscriptions ADD COLUMN paddle_customer_id TEXT",
    ]:
        try:
            _conn.execute(_text(_stmt))
            _conn.commit()
        except Exception:
            pass  # Column already exists (rename succeeded or already added)
    for _stmt in [
        "UPDATE user_subscriptions SET paddle_subscription_id = lemonsqueezy_subscription_id WHERE paddle_subscription_id IS NULL AND lemonsqueezy_subscription_id IS NOT NULL",
        "UPDATE user_subscriptions SET paddle_customer_id = lemonsqueezy_customer_id WHERE paddle_customer_id IS NULL AND lemonsqueezy_customer_id IS NOT NULL",
    ]:
        try:
            _conn.execute(_text(_stmt))
            _conn.commit()
        except Exception:
            pass  # lemonsqueezy_* columns don't exist (already renamed) — nothing to copy
except Exception as _e:
    print(f"[boot] paddle/lemonsqueezy backfill skipped (DB unreachable): {_e}")

# Free-plan reset_date backfill — portable across SQLite/Postgres via bound param.
# Runs once: any free user still on a lifetime model (reset_date IS NULL) gets
# a 30-day forward reset anchored on today.
import datetime as _dt
try:
  with engine.connect() as _conn:
    try:
        _conn.execute(
            _text("UPDATE user_subscriptions SET reset_date = :rd WHERE plan = 'free' AND reset_date IS NULL"),
            {"rd": _dt.datetime.now(_dt.timezone.utc) + _dt.timedelta(days=30)},
        )
        _conn.commit()
    except Exception as _e:
        print(f"[migration] free-plan reset_date backfill skipped: {_e}")
except Exception as _e:
    print(f"[boot] free-plan reset_date backfill skipped (DB unreachable): {_e}")
