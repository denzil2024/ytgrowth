"""Scoring for the free /tools/youtube-channel-audit page.

Pure functions only: no network, no database, no AI. Everything here works on
public YouTube Data API fields and fixed rules, so the same input always gives
the same score. Unit tests: tests/test_channel_audit_score.py.

Benchmarks come from YTGrowth's own published studies:
  - Views per subscriber: /blog/youtube-views-per-sub-tier
    (1,152 channels, 55,964 videos): 10.58% at 10K, 5.29% at 100K, 2.93% at 1M.
  - Engagement rate, long-form: /blog/youtube-engagement-rate, by niche.
    Niches the study did not publish (vlogs, sports, comedy, entertainment,
    all) use the subscriber-tier median from the same study instead.
  - Breakouts: /blog/youtube-outlier-video (~8% of videos reach 5x).
"""

import datetime
import math
import re
from collections import Counter
from statistics import median

SHORT_MAX_SECONDS = 180          # approximation: YouTube's API has no Shorts flag
MIN_AGE_DAYS = 7                 # views on younger videos are still settling
MIN_SAMPLE = 5                   # fewer than this -> "Not enough data"
MIN_UPLOADS_TO_SCORE = 5         # fewer public uploads -> "Too new to score"

WEIGHTS = {
    "consistency": 20,
    "momentum":    20,
    "reach":       20,
    "engagement":  15,
    "breakouts":   10,
    "metadata":    15,
}

# categoryId -> niche key. Finance, fitness and cooking have no YouTube
# category of their own, so they only come from the dropdown.
CATEGORY_TO_NICHE = {
    "20": "gaming", "28": "tech", "27": "education", "26": "beauty",
    "25": "news", "17": "sports", "10": "music", "23": "comedy",
    "24": "entertainment", "1": "entertainment", "22": "vlogs", "19": "travel",
}

NICHE_LABELS = {
    "all": "All niches", "beauty": "Beauty", "comedy": "Comedy",
    "cooking": "Cooking", "education": "Education", "entertainment": "Entertainment",
    "finance": "Finance", "fitness": "Fitness", "gaming": "Gaming", "music": "Music",
    "news": "News", "sports": "Sports", "tech": "Tech", "travel": "Travel",
    "vlogs": "Vlogs",
}

# Median (likes + comments) / views, long-form, in percent.
NICHE_ENGAGEMENT = {
    "beauty": 4.659, "education": 4.037, "gaming": 3.809, "finance": 3.646,
    "fitness": 3.348, "travel": 3.248, "tech": 3.031, "music": 2.887,
    "cooking": 2.467, "news": 2.290,
}

# Subscriber-tier medians from the same study. The under-10K tier was left out
# of the study as unreliable, so under 10K uses the 10K-100K figure.
TIER_ENGAGEMENT = [
    (100_000, 3.289),
    (1_000_000, 3.106),
    (5_000_000, 2.866),
    (math.inf, 2.359),
]

# (subscribers, median long-form views as % of subscribers)
REACH_POINTS = [(10_000, 10.58), (100_000, 5.29), (1_000_000, 2.93)]

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


# ── helpers ──────────────────────────────────────────────────────────────

def parse_duration(iso):
    """ISO 8601 duration (PT1H2M3S, P1DT2H) -> seconds. Unknown -> 0."""
    m = re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def parse_time(iso):
    if not iso:
        return None
    try:
        return datetime.datetime.fromisoformat(iso.replace("Z", "+00:00"))
    except ValueError:
        return None


def is_short(v):
    return 0 < v["duration_s"] <= SHORT_MAX_SECONDS


def has_chapters(description):
    """YouTube makes chapters from at least 3 timestamps, the first at 0:00."""
    stamps = re.findall(r"(?m)(?:^|\s)((?:\d{1,2}:)?\d{1,2}:\d{2})(?=\s|$)", description or "")
    if len(stamps) < 3:
        return False
    return any(re.fullmatch(r"(?:0{1,2}:)?0{1,2}:00", s) for s in stamps)


def reach_benchmark(subs):
    """Expected median long-form views as % of subscribers, interpolated on a
    log scale between the study's three points; flat outside them."""
    pts = REACH_POINTS
    if subs <= pts[0][0]:
        return pts[0][1]
    if subs >= pts[-1][0]:
        return pts[-1][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= subs <= x1:
            t = (math.log10(subs) - math.log10(x0)) / (math.log10(x1) - math.log10(x0))
            return y0 + t * (y1 - y0)
    return pts[-1][1]


def engagement_benchmark(niche, subs):
    """(benchmark %, plain-words source)."""
    if niche in NICHE_ENGAGEMENT:
        return NICHE_ENGAGEMENT[niche], f"median for {NICHE_LABELS[niche]} long-form videos"
    if not subs or subs < 10_000:
        return TIER_ENGAGEMENT[0][1], "median for 10K to 100K channels (no niche figure; channels under 10K weren't measured)"
    for cap, value in TIER_ENGAGEMENT:
        if subs < cap:
            labels = {100_000: "10K to 100K", 1_000_000: "100K to 1M", 5_000_000: "1M to 5M"}
            return value, f"median for {labels.get(cap, '5M+')} channels (no niche figure)"
    return TIER_ENGAGEMENT[-1][1], "median for 5M+ channels (no niche figure)"


def ratio_band(ratio):
    """Shared bands for checks scored against a benchmark (reach, engagement)."""
    if ratio >= 1.25:
        return "above", 100
    if ratio >= 0.8:
        return "on_par", 75
    if ratio >= 0.5:
        return "below", 45
    return "far_below", 20


def detect_niche(videos):
    cats = Counter(v.get("category_id") for v in videos if v.get("category_id"))
    if not cats:
        return "all"
    top = cats.most_common(1)[0][0]
    return CATEGORY_TO_NICHE.get(top, "all")


def fmt_int(n):
    return f"{int(round(n)):,}"


def _not_enough(key, title, why):
    return {"key": key, "title": title, "weight": WEIGHTS[key], "scored": False,
            "points": None, "band": "not_enough_data", "headline": "Not enough data",
            "detail": why, "fix": None, "links": []}


def _check(key, title, points, band, headline, detail, fix, links=None, extra=None):
    out = {"key": key, "title": title, "weight": WEIGHTS[key], "scored": True,
           "points": points, "band": band, "headline": headline, "detail": detail,
           "fix": fix, "links": links or []}
    if extra:
        out.update(extra)
    return out


# ── the six checks ───────────────────────────────────────────────────────

def check_consistency(videos, now):
    title = "Upload consistency"
    dated = [v for v in videos if v["published"]]
    if not dated:
        return _not_enough("consistency", title, "No upload dates were returned.")
    n90 = sum(1 for v in dated if (now - v["published"]).days < 90)
    gap = (now - max(v["published"] for v in dated)).days
    if n90 >= 12:
        band, pts = "12_plus", 100
    elif n90 >= 6:
        band, pts = "6_11", 75
    elif n90 >= 3:
        band, pts = "3_5", 50
    elif n90 >= 1:
        band, pts = "1_2", 25
    else:
        band, pts = "none", 0
    fixes = {
        "12_plus": "Keep this pace. Batch-film a few videos ahead so a busy week doesn't break the run.",
        "6_11": "Go from every other week to weekly: a fixed upload day gives viewers and the algorithm a rhythm to expect.",
        "3_5": "Commit to at least one upload every two weeks for the next 90 days, on the same weekday.",
        "1_2": "Publish more often: one or two uploads in 90 days isn't enough for YouTube to learn who to show you to.",
        "none": "Upload again. There have been no public uploads in the last 90 days, so YouTube has nothing new to recommend.",
    }
    fix = fixes[band]
    capped = False
    if gap > 30 and pts > 40:
        pts, capped = 40, True
    if gap > 30:
        fix = (f"Your last upload was {gap} days ago. Channels that post weekly keep their place in "
               "subscriber feeds, so post one video this week and pick a fixed upload day.")
    headline = f"{n90} upload{'s' if n90 != 1 else ''} in the last 90 days"
    detail = f"Last upload {gap} day{'s' if gap != 1 else ''} ago."
    if capped:
        detail += " Capped at 40 points because the last upload is over 30 days old."
    return _check("consistency", title, pts, band, headline, detail, fix,
                  links=[{"href": "/blog/youtube-channel-not-growing", "label": "Why channels stop growing"}],
                  extra={"uploads_90d": n90, "days_since_last": gap})


def check_momentum(long_aged):
    title = "Recent momentum"
    recent, base = long_aged[:10], long_aged[10:50]
    if len(recent) < MIN_SAMPLE or len(base) < MIN_SAMPLE:
        return _not_enough("momentum", title,
                           "Needs at least 15 long-form videos older than 7 days to compare the latest 10 with the ones before.")
    m_recent = median(v["views"] for v in recent)
    m_base = median(v["views"] for v in base)
    if m_base <= 0:
        return _not_enough("momentum", title, "Older videos show no views to compare against.")
    ratio = m_recent / m_base
    if ratio >= 1.2:
        band, pts = "rising", 100
    elif ratio >= 0.8:
        band, pts = "steady", 70
    elif ratio >= 0.5:
        band, pts = "slipping", 40
    else:
        band, pts = "falling", 15
    fixes = {
        "rising": "Your latest videos beat your older ones. Look at what the newest 10 have in common and make more of it.",
        "steady": "Views are flat. Test one new format or topic in your next three uploads to find the next step up.",
        "slipping": "Recent videos get fewer views than your older ones. Compare titles and topics of your best older videos with the latest 10 and steer back toward what worked.",
        "falling": "Recent videos get under half the views of your older ones. Check whether the topic, format or thumbnail style changed, and return to what your audience came for.",
    }
    links = []
    if band in ("slipping", "falling"):
        links = [{"href": "/blog/youtube-views-dropped-suddenly", "label": "Why views drop suddenly"},
                 {"href": "/blog/youtube-channel-plateau", "label": "How to break a plateau"}]
    return _check("momentum", title, pts, band, f"{ratio:.2f}x your earlier videos",
                  f"Median views of the last 10 long-form videos: {fmt_int(m_recent)}. "
                  f"Median of long-form videos 11 to {10 + len(base)}: {fmt_int(m_base)}.",
                  fixes[band], links=links,
                  extra={"ratio": round(ratio, 3), "recent_median": m_recent, "base_median": m_base})


def check_reach(long_aged, subs, subs_hidden):
    title = "Reach per subscriber"
    if subs_hidden or not subs:
        return _not_enough("reach", title, "This channel hides its subscriber count.")
    if len(long_aged) < MIN_SAMPLE:
        return _not_enough("reach", title, "Needs at least 5 long-form videos older than 7 days.")
    med = median(v["views"] for v in long_aged)
    share = med / subs * 100
    bench = reach_benchmark(subs)
    ratio = share / bench
    band, pts = ratio_band(ratio)
    bench_note = ("benchmark for 10K-subscriber channels (the smallest tier measured)"
                  if subs < 10_000 else "benchmark for channels this size")
    fixes = {
        "above": "Your videos reach well beyond your subscribers. Keep the topics broad enough to keep pulling in new viewers.",
        "on_par": "Reach is about normal for your size. Stronger titles and thumbnails on your next uploads are the quickest way above it.",
        "below": "Fewer of your subscribers watch each video than usual. Check that recent topics still match what people subscribed for.",
        "far_below": "Most subscribers aren't watching new videos. This often follows a change of topic, or an old audience that has moved on. Make videos for the audience you want now.",
    }
    return _check("reach", title, pts, band,
                  f"{share:.2f}% of subscribers per video",
                  f"Median long-form video gets {fmt_int(med)} views from {fmt_int(subs)} subscribers. "
                  f"The {bench_note} is {bench:.2f}%.",
                  fixes[band],
                  links=[{"href": "/blog/youtube-views-per-sub-tier", "label": "Views per subscriber study"}],
                  extra={"share_pct": round(share, 3), "benchmark_pct": round(bench, 3), "ratio": round(ratio, 3)})


def check_engagement(long_aged, niche, subs):
    title = "Engagement"
    usable = [v for v in long_aged if v["likes"] is not None and v["views"] > 0]
    if len(usable) < MIN_SAMPLE:
        return _not_enough("engagement", title,
                           "Needs at least 5 long-form videos older than 7 days with public like counts.")
    rates = [(v["likes"] + (v["comments"] or 0)) / v["views"] * 100 for v in usable]
    med = median(rates)
    bench, source = engagement_benchmark(niche, subs)
    ratio = med / bench
    band, pts = ratio_band(ratio)
    fixes = {
        "above": "Viewers react more than usual. Pin a question in the comments to turn that into conversations.",
        "on_par": "Engagement is normal. Ask one specific question near the end of each video to lift comments.",
        "below": "Viewers like and comment less than usual for your niche. Give them a reason: a clear question, a poll, or a strong opinion to respond to.",
        "far_below": "Very few viewers like or comment. Check that videos deliver what the title promises, and ask for a reaction at the moment the video pays off.",
    }
    return _check("engagement", title, pts, band,
                  f"{med:.2f}% likes and comments per view",
                  f"Across {len(usable)} long-form videos. Benchmark: {bench:.2f}%, the {source}.",
                  fixes[band],
                  links=[{"href": "/blog/youtube-engagement-rate", "label": "Engagement rate study"}],
                  extra={"rate_pct": round(med, 3), "benchmark_pct": bench, "ratio": round(ratio, 3)})


def check_breakouts(aged):
    title = "Breakouts"
    # Compare each video with the median of its own format, so Shorts and
    # long-form views don't distort each other.
    pool = []
    for group in (
        [v for v in aged if not is_short(v)],
        [v for v in aged if is_short(v)],
    ):
        if len(group) < MIN_SAMPLE:
            continue
        med = median(v["views"] for v in group)
        if med <= 0:
            continue
        pool += [(v, v["views"] / med) for v in group]
    if len(pool) < MIN_SAMPLE:
        return _not_enough("breakouts", title, "Needs at least 5 videos older than 7 days.")
    top_v, top_mult = max(pool, key=lambda p: p[1])
    n2 = sum(1 for _, m in pool if m >= 2)
    share2 = n2 / len(pool)
    if top_mult >= 5:
        band, pts = "has_5x", 100
    elif share2 >= 0.15:
        band, pts = "many_2x", 75
    elif n2:
        band, pts = "some_2x", 50
    else:
        band, pts = "none", 20
    fixes = {
        "has_5x": "You have a breakout. Make a follow-up to it, and reuse its title and thumbnail pattern.",
        "many_2x": "Lots of videos double your usual views. Find the topic they share and give it a series.",
        "some_2x": "A few videos double your usual views. Study what made those work and repeat the topic or angle.",
        "none": "No video has reached twice your usual views. Try bigger, more searchable topics, and study outliers in your niche for ideas.",
    }
    return _check("breakouts", title, pts, band,
                  f"Top video: {top_mult:.1f}x your usual views",
                  f"{n2} of {len(pool)} recent videos reached 2x the channel's own median ({share2 * 100:.0f}%). "
                  "Across YouTube, about 8% of videos reach 5x.",
                  fixes[band],
                  links=[{"href": "/features/outliers", "label": "Find outliers in your niche"},
                         {"href": "/blog/youtube-outlier-video", "label": "Outlier video study"}],
                  extra={"top": {"id": top_v["id"], "title": top_v["title"], "views": top_v["views"],
                                 "multiple": round(top_mult, 2), "thumbnail": top_v.get("thumbnail", "")},
                         "share_2x": round(share2, 3)})


def check_metadata(long_all):
    title = "Titles, descriptions and tags"
    sample = long_all[:10]
    if len(sample) < 3:
        return _not_enough("metadata", title, "Needs at least 3 long-form videos.")
    passes = total = 0
    counts = {"title": 0, "description": 0, "tags": 0, "chapters": 0, "chapters_due": 0}
    for v in sample:
        # Soft rule, half weight: titles can't exceed 100 characters, and the
        # topic can't be read without guessing, so the check is "fits in 70",
        # where search results and suggested videos cut titles off.
        ok_title = len(v["title"]) <= 70
        ok_desc = len(v["description"] or "") >= 200
        ok_tags = v["tag_count"] > 0
        counts["title"] += ok_title
        counts["description"] += ok_desc
        counts["tags"] += ok_tags
        passes += 0.5 * ok_title + ok_desc + ok_tags
        total += 2.5
        if v["duration_s"] > 8 * 60:
            ok_ch = has_chapters(v["description"])
            counts["chapters_due"] += 1
            counts["chapters"] += ok_ch
            passes += ok_ch
            total += 1
    pts = round(passes / total * 100)
    n = len(sample)
    misses = []
    if counts["description"] < n:
        misses.append(("description", "Write descriptions of at least 200 characters: what the video covers, in the words people search."))
    if counts["chapters"] < counts["chapters_due"]:
        misses.append(("chapters", "Add chapters (timestamps starting at 0:00) to every video over 8 minutes."))
    if counts["tags"] < n:
        misses.append(("tags", "Add a few tags to every upload, including the main keyword and common misspellings."))
    if counts["title"] < n:
        misses.append(("title", "Put the topic in the first 70 characters of each title, where it won't be cut off. Our title study found length itself moves views by about 1%, so this one is a soft rule."))
    fix = misses[0][1] if misses else "Every recent video has a full description, tags and chapters. Keep it up."
    if pts >= 100:
        band = "all_pass"
    elif pts >= 75:
        band = "most_pass"
    elif pts >= 50:
        band = "half_pass"
    else:
        band = "few_pass"
    chapters_line = (f", {counts['chapters']} of {counts['chapters_due']} videos over 8 minutes have chapters"
                     if counts["chapters_due"] else "")
    return _check("metadata", title, pts, band, f"{pts}% of the basics in place",
                  f"Last {n} long-form videos: {counts['description']} have descriptions of 200+ characters, "
                  f"{counts['tags']} have tags{chapters_line}, {counts['title']} have titles of 70 characters or less "
                  "(a soft rule, counted at half weight).",
                  fix,
                  links=[{"href": "/blog/youtube-title-length", "label": "Title length study"}],
                  extra={"counts": counts})


# ── shown, not scored ────────────────────────────────────────────────────

def extras(channel, videos, now):
    aged = [v for v in videos if v["age_days"] >= MIN_AGE_DAYS]
    shorts = [v for v in videos if is_short(v)]
    longs = [v for v in videos if not is_short(v)]
    s_aged = [v["views"] for v in aged if is_short(v)]
    l_aged = [v["views"] for v in aged if not is_short(v)]
    dated = [v["published"] for v in videos if v["published"]]
    weekday = hour = None
    if dated:
        weekday = WEEKDAYS[Counter(d.weekday() for d in dated).most_common(1)[0][0]]
        hour = Counter(d.hour for d in dated).most_common(1)[0][0]
    created = parse_time(channel.get("published_at"))
    age_years = round((now - created).days / 365.25, 1) if created else None
    vc = channel.get("video_count") or 0
    top = max(videos, key=lambda v: v["views"]) if videos else None
    return {
        "sample_size": len(videos),
        "uploads_90d": sum(1 for d in dated if (now - d).days < 90),
        "shorts_count": len(shorts),
        "long_count": len(longs),
        "shorts_share": round(len(shorts) / len(videos), 3) if videos else 0,
        "shorts_median_views": median(s_aged) if s_aged else None,
        "long_median_views": median(l_aged) if l_aged else None,
        "top_weekday": weekday,
        "top_hour_utc": hour,
        "channel_age_years": age_years,
        "lifetime_views_per_video": round(channel.get("total_views", 0) / vc) if vc else None,
        "most_viewed": ({"id": top["id"], "title": top["title"], "views": top["views"],
                         "thumbnail": top.get("thumbnail", "")} if top else None),
    }


def score_band(score):
    if score >= 80:
        return "Strong"
    if score >= 60:
        return "Solid"
    if score >= 40:
        return "Needs work"
    return "At risk"


def normalise_video(v, now):
    published = parse_time(v.get("published_at"))
    likes = v.get("likes")
    return {
        "id": v.get("id", ""),
        "title": v.get("title", "") or "",
        "description": v.get("description", "") or "",
        "tag_count": int(v.get("tag_count", 0) or 0),
        "category_id": str(v.get("category_id") or ""),
        "thumbnail": v.get("thumbnail", ""),
        "published": published,
        "age_days": (now - published).days if published else 0,
        "duration_s": int(v.get("duration_s") or 0),
        "views": int(v.get("views") or 0),
        "likes": None if likes is None else int(likes),
        "comments": int(v.get("comments") or 0),
    }


def score_channel(channel, videos, niche=None, now=None):
    """Score a channel from its public data.

    channel: dict with subscribers, subscriberHidden, total_views, video_count,
             published_at.
    videos:  up to 50 most recent public uploads, newest first, each a dict
             with id, title, description, tag_count, category_id, thumbnail,
             published_at (ISO), duration_s, views, likes (None if hidden),
             comments.
    niche:   a key of NICHE_LABELS, or None to detect from categoryId.
    """
    now = now or datetime.datetime.now(datetime.timezone.utc)
    vids = [normalise_video(v, now) for v in videos]
    vids = [v for v in vids if v["duration_s"] > 0]      # drops live/upcoming streams
    vids.sort(key=lambda v: v["published"] or now, reverse=True)

    detected = detect_niche(vids)
    niche = niche if niche in NICHE_LABELS else detected
    subs = int(channel.get("subscribers") or 0)
    hidden = bool(channel.get("subscriberHidden"))

    result = {
        "niche": niche,
        "niche_label": NICHE_LABELS[niche],
        "detected_niche": detected,
        "extras": extras(channel, vids, now),
    }

    if len(vids) < MIN_UPLOADS_TO_SCORE:
        result.update({"status": "too_new", "score": None, "band": None, "checks": [], "top_fixes": []})
        return result

    aged = [v for v in vids if v["age_days"] >= MIN_AGE_DAYS]
    long_all = [v for v in vids if not is_short(v)]
    long_aged = [v for v in aged if not is_short(v)]

    checks = [
        check_consistency(vids, now),
        check_momentum(long_aged),
        check_reach(long_aged, subs, hidden),
        check_engagement(long_aged, niche, subs),
        check_breakouts(aged),
        check_metadata(long_all),
    ]
    scored = [c for c in checks if c["scored"]]
    weight = sum(c["weight"] for c in scored)
    score = round(sum(c["weight"] * c["points"] for c in scored) / weight) if weight else None

    fixes = sorted(
        (c for c in scored if c["points"] < 100),
        key=lambda c: c["weight"] * (100 - c["points"]),
        reverse=True,
    )[:3]
    result.update({
        "status": "scored" if score is not None else "too_new",
        "score": score,
        "band": score_band(score) if score is not None else None,
        "checks": checks,
        "top_fixes": [{"key": c["key"], "title": c["title"], "fix": c["fix"],
                       "points_missing": round(c["weight"] * (100 - c["points"]) / 100, 1)}
                      for c in fixes],
    })
    return result
