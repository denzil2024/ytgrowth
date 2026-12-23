"""Unit tests for routers/channel_audit_score.py (the free channel audit).

Run: python -m unittest tests.test_channel_audit_score
No network, no database: the scorer is pure.
"""

import datetime
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routers import channel_audit_score as s  # noqa: E402

NOW = datetime.datetime(2026, 12, 23, 14, 0, tzinfo=datetime.timezone.utc)
CHAPTERS = "0:00 Intro\n1:30 Part one\n5:00 Part two\n" + "x" * 200


def vid(days_ago, views=1000, likes=40, comments=5, duration_s=600, title="A video",
        description=CHAPTERS, tags=3, category="20", vid_id=None):
    return {
        "id": vid_id or f"v{days_ago}-{views}",
        "title": title,
        "description": description,
        "tag_count": tags,
        "category_id": category,
        "published_at": (NOW - datetime.timedelta(days=days_ago)).isoformat(),
        "duration_s": duration_s,
        "views": views,
        "likes": likes,
        "comments": comments,
    }


def norm(videos):
    out = [s.normalise_video(v, NOW) for v in videos]
    out.sort(key=lambda v: v["published"], reverse=True)
    return out


def long_aged(videos):
    return [v for v in norm(videos) if v["age_days"] >= s.MIN_AGE_DAYS and not s.is_short(v)]


CHANNEL = {"subscribers": 100_000, "subscriberHidden": False, "total_views": 5_000_000,
           "video_count": 200, "published_at": "2020-01-01T00:00:00Z"}


class Helpers(unittest.TestCase):
    def test_parse_duration(self):
        self.assertEqual(s.parse_duration("PT1H2M3S"), 3723)
        self.assertEqual(s.parse_duration("PT45S"), 45)
        self.assertEqual(s.parse_duration("P1DT1H"), 90000)
        self.assertEqual(s.parse_duration("P0D"), 0)
        self.assertEqual(s.parse_duration(""), 0)

    def test_short_is_three_minutes_or_less(self):
        self.assertTrue(s.is_short({"duration_s": 180}))
        self.assertFalse(s.is_short({"duration_s": 181}))

    def test_chapters(self):
        self.assertTrue(s.has_chapters(CHAPTERS))
        self.assertTrue(s.has_chapters("00:00 a\n01:00 b\n1:02:00 c"))
        self.assertFalse(s.has_chapters("1:00 a\n2:00 b\n3:00 c"))   # no 0:00
        self.assertFalse(s.has_chapters("0:00 a\n2:00 b"))            # only two
        self.assertFalse(s.has_chapters("no stamps"))

    def test_reach_benchmark_log_interpolation(self):
        self.assertAlmostEqual(s.reach_benchmark(5_000), 10.58)
        self.assertAlmostEqual(s.reach_benchmark(10_000), 10.58)
        self.assertAlmostEqual(s.reach_benchmark(100_000), 5.29)
        self.assertAlmostEqual(s.reach_benchmark(1_000_000), 2.93)
        self.assertAlmostEqual(s.reach_benchmark(5_000_000), 2.93)
        # sqrt(10K * 100K) is the log midpoint
        self.assertAlmostEqual(s.reach_benchmark(31_622.7766), (10.58 + 5.29) / 2, places=3)

    def test_engagement_benchmark(self):
        self.assertEqual(s.engagement_benchmark("beauty", 50_000)[0], 4.659)
        self.assertEqual(s.engagement_benchmark("vlogs", 5_000)[0], 3.289)
        self.assertEqual(s.engagement_benchmark("vlogs", 50_000)[0], 3.289)
        self.assertEqual(s.engagement_benchmark("all", 500_000)[0], 3.106)
        self.assertEqual(s.engagement_benchmark("comedy", 2_000_000)[0], 2.866)
        self.assertEqual(s.engagement_benchmark("sports", 9_000_000)[0], 2.359)

    def test_detect_niche(self):
        self.assertEqual(s.detect_niche(norm([vid(1, category="28"), vid(2, category="28"), vid(3)])), "tech")
        self.assertEqual(s.detect_niche(norm([vid(1, category="1")])), "entertainment")
        self.assertEqual(s.detect_niche(norm([vid(1, category="15")])), "all")

    def test_score_bands(self):
        self.assertEqual(s.score_band(80), "Strong")
        self.assertEqual(s.score_band(79), "Solid")
        self.assertEqual(s.score_band(60), "Solid")
        self.assertEqual(s.score_band(59), "Needs work")
        self.assertEqual(s.score_band(40), "Needs work")
        self.assertEqual(s.score_band(39), "At risk")


class Consistency(unittest.TestCase):
    def run_with(self, days):
        return s.check_consistency(norm([vid(d) for d in days]), NOW)

    def test_bands(self):
        self.assertEqual(self.run_with(range(0, 84, 7))["points"], 100)          # 12 uploads
        self.assertEqual(self.run_with(range(0, 84, 14))["points"], 75)          # 6
        self.assertEqual(self.run_with([1, 20, 40])["points"], 50)               # 3
        self.assertEqual(self.run_with([10, 200])["points"], 25)                 # 1
        self.assertEqual(self.run_with([100, 200])["points"], 0)                 # 0

    def test_gap_over_30_days_caps_at_40_and_names_gap(self):
        c = self.run_with([31, 35, 40, 45, 50, 55, 60])                          # 7 in 90d -> 75
        self.assertEqual(c["points"], 40)
        self.assertIn("31 days ago", c["fix"])

    def test_gap_cap_does_not_raise_low_bands(self):
        self.assertEqual(self.run_with([45, 200])["points"], 25)


class Momentum(unittest.TestCase):
    def run_with(self, recent_views, base_views=1000):
        videos = [vid(8 + i, views=recent_views) for i in range(10)]
        videos += [vid(30 + i, views=base_views) for i in range(20)]
        return s.check_momentum(long_aged(videos))

    def test_bands(self):
        self.assertEqual(self.run_with(1200)["points"], 100)
        self.assertEqual(self.run_with(800)["points"], 70)
        self.assertEqual(self.run_with(1199)["points"], 70)
        self.assertEqual(self.run_with(500)["points"], 40)
        self.assertEqual(self.run_with(499)["points"], 15)

    def test_low_bands_link_to_help(self):
        hrefs = [l["href"] for l in self.run_with(300)["links"]]
        self.assertIn("/blog/youtube-views-dropped-suddenly", hrefs)
        self.assertIn("/blog/youtube-channel-plateau", hrefs)
        self.assertEqual(self.run_with(1500)["links"], [])

    def test_not_enough_data(self):
        c = s.check_momentum(long_aged([vid(10 + i) for i in range(12)]))
        self.assertFalse(c["scored"])

    def test_excludes_videos_under_7_days(self):
        videos = [vid(1, views=1)] * 5 + [vid(8 + i, views=1000) for i in range(30)]
        self.assertEqual(s.check_momentum(long_aged(videos))["points"], 70)


class Reach(unittest.TestCase):
    def run_with(self, views, subs=100_000, hidden=False):
        return s.check_reach(long_aged([vid(10 + i, views=views) for i in range(10)]), subs, hidden)

    def test_bands_at_100k(self):                       # benchmark 5.29% = 5,290 views
        self.assertEqual(self.run_with(6613)["points"], 100)    # 1.25x
        self.assertEqual(self.run_with(4232)["points"], 75)     # 0.8x
        self.assertEqual(self.run_with(2645)["points"], 45)     # 0.5x
        self.assertEqual(self.run_with(2600)["points"], 20)

    def test_small_channel_uses_10k_benchmark(self):
        c = self.run_with(1058, subs=5_000)             # 21% vs 10.58% -> above
        self.assertEqual(c["points"], 100)
        self.assertIn("10K-subscriber", c["detail"])

    def test_hidden_subs(self):
        self.assertFalse(self.run_with(1000, hidden=True)["scored"])

    def test_not_enough_data(self):
        self.assertFalse(s.check_reach(long_aged([vid(10)] * 4), 100_000, False)["scored"])


class Engagement(unittest.TestCase):
    def run_with(self, likes, niche="gaming", subs=100_000, n=10, hidden_extra=0):
        videos = [vid(10 + i, views=10_000, likes=likes, comments=0) for i in range(n)]
        videos += [vid(40 + i, views=10_000, likes=None) for i in range(hidden_extra)]
        return s.check_engagement(long_aged(videos), niche, subs)

    def test_bands_gaming(self):                       # benchmark 3.809%
        self.assertEqual(self.run_with(477)["points"], 100)     # 4.77% >= 1.25x
        self.assertEqual(self.run_with(305)["points"], 75)
        self.assertEqual(self.run_with(191)["points"], 45)
        self.assertEqual(self.run_with(150)["points"], 20)

    def test_hidden_likes_dropped(self):
        c = self.run_with(400, n=5, hidden_extra=10)
        self.assertTrue(c["scored"])
        self.assertIn("Across 5", c["detail"])

    def test_fewer_than_5_with_likes(self):
        self.assertFalse(self.run_with(400, n=4, hidden_extra=10)["scored"])

    def test_niche_without_figure_uses_tier(self):
        self.assertEqual(self.run_with(400, niche="vlogs")["benchmark_pct"], 3.106)


class Breakouts(unittest.TestCase):
    def aged(self, views):
        return [v for v in norm([vid(10 + i, views=x) for i, x in enumerate(views)])]

    def test_bands(self):
        self.assertEqual(s.check_breakouts(self.aged([1000] * 9 + [5000]))["points"], 100)
        self.assertEqual(s.check_breakouts(self.aged([1000] * 8 + [2000, 2000]))["points"], 75)   # 20% at 2x
        self.assertEqual(s.check_breakouts(self.aged([1000] * 19 + [2500]))["points"], 50)        # 5% at 2x
        self.assertEqual(s.check_breakouts(self.aged([1000] * 10))["points"], 20)

    def test_top_breakout_reported(self):
        c = s.check_breakouts(self.aged([1000] * 9 + [7000]))
        self.assertEqual(c["top"]["views"], 7000)
        self.assertAlmostEqual(c["top"]["multiple"], 7.0)

    def test_shorts_compared_with_shorts(self):
        videos = [vid(10 + i, views=1000) for i in range(6)]
        videos += [vid(20 + i, views=50_000, duration_s=40) for i in range(6)]
        self.assertEqual(s.check_breakouts(norm(videos))["points"], 20)

    def test_not_enough_data(self):
        self.assertFalse(s.check_breakouts(self.aged([1000] * 4))["scored"])


class Metadata(unittest.TestCase):
    def test_all_pass(self):
        c = s.check_metadata(norm([vid(i) for i in range(10)]))
        self.assertEqual(c["points"], 100)

    def test_missing_chapters_only_on_long_videos(self):
        c = s.check_metadata(norm([vid(i, description="y" * 250) for i in range(10)]))
        self.assertEqual(c["points"], round(25 / 35 * 100))
        self.assertIn("chapters", c["fix"])
        short_ones = s.check_metadata(norm([vid(i, description="y" * 250, duration_s=400) for i in range(10)]))
        self.assertEqual(short_ones["points"], 100)

    def test_short_descriptions_and_no_tags(self):
        c = s.check_metadata(norm([vid(i, description="hi", tags=0, duration_s=300) for i in range(10)]))
        self.assertEqual(c["points"], 20)                       # only the half-weight title passes
        self.assertIn("200 characters", c["fix"])

    def test_long_titles_are_a_soft_miss(self):
        c = s.check_metadata(norm([vid(i, title="t" * 90) for i in range(10)]))
        self.assertEqual(c["points"], round(30 / 35 * 100))
        self.assertIn("first 70 characters", c["fix"])
        self.assertIn("1%", c["fix"])

    def test_not_enough_data(self):
        self.assertFalse(s.check_metadata(norm([vid(1), vid(2)]))["scored"])


class ScoreChannel(unittest.TestCase):
    def test_too_new(self):
        r = s.score_channel(CHANNEL, [vid(i) for i in range(4)], now=NOW)
        self.assertEqual(r["status"], "too_new")
        self.assertIsNone(r["score"])
        self.assertEqual(r["extras"]["sample_size"], 4)

    def test_full_channel(self):
        videos = [vid(i * 5 + 1, views=6000) for i in range(30)]
        r = s.score_channel(CHANNEL, videos, now=NOW)
        self.assertEqual(r["status"], "scored")
        self.assertEqual(len(r["checks"]), 6)
        self.assertTrue(0 <= r["score"] <= 100)
        self.assertEqual(r["niche"], "gaming")
        self.assertLessEqual(len(r["top_fixes"]), 3)

    def test_unscored_check_drops_from_weighting(self):
        hidden = dict(CHANNEL, subscriberHidden=True)
        videos = [vid(i * 5 + 1, views=6000) for i in range(30)]
        r = s.score_channel(hidden, videos, now=NOW)
        reach = next(c for c in r["checks"] if c["key"] == "reach")
        self.assertFalse(reach["scored"])
        scored = [c for c in r["checks"] if c["scored"]]
        expect = round(sum(c["weight"] * c["points"] for c in scored) / sum(c["weight"] for c in scored))
        self.assertEqual(r["score"], expect)

    def test_top_fixes_ranked_by_weight_times_missing(self):
        videos = [vid(i * 5 + 95, views=6000, description="hi", tags=0) for i in range(30)]
        r = s.score_channel(CHANNEL, videos, now=NOW)
        lost = [f["points_missing"] for f in r["top_fixes"]]
        self.assertEqual(lost, sorted(lost, reverse=True))
        self.assertEqual(r["top_fixes"][0]["key"], "consistency")

    def test_niche_override(self):
        videos = [vid(i * 5 + 1) for i in range(10)]
        r = s.score_channel(CHANNEL, videos, niche="finance", now=NOW)
        self.assertEqual(r["niche"], "finance")
        self.assertEqual(r["detected_niche"], "gaming")
        bad = s.score_channel(CHANNEL, videos, niche="nonsense", now=NOW)
        self.assertEqual(bad["niche"], "gaming")

    def test_live_and_upcoming_dropped(self):
        videos = [vid(i + 1) for i in range(5)] + [vid(0, duration_s=0)]
        r = s.score_channel(CHANNEL, videos, now=NOW)
        self.assertEqual(r["extras"]["sample_size"], 5)

    def test_extras(self):
        videos = [vid(i + 8, views=1000) for i in range(6)] + [vid(i + 8, views=300, duration_s=50) for i in range(4)]
        e = s.score_channel(CHANNEL, videos, now=NOW)["extras"]
        self.assertEqual(e["shorts_count"], 4)
        self.assertEqual(e["long_median_views"], 1000)
        self.assertEqual(e["shorts_median_views"], 300)
        self.assertEqual(e["lifetime_views_per_video"], 25_000)
        self.assertEqual(e["top_hour_utc"], 14)


if __name__ == "__main__":
    unittest.main()
