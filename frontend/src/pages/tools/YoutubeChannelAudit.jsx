import { createElement, useEffect, useState, useRef } from 'react'
import {
  CalendarDays, TrendingUp, Users, Heart, Zap, Tags, Search, ListChecks, Gauge,
  Eye, Lock, BookOpen, Telescope, Wrench, Map as MapIcon, ScanSearch, ArrowRight,
  Check, Clock, ExternalLink, Lightbulb, Copy, Target, Trophy, Smartphone, ArrowUpRight,
} from 'lucide-react'
import LandingFooter from '../../components/LandingFooter'
import { NewsletterCaptureTimed } from '../../components/NewsletterCapture'
import SiteHeader from '../../components/SiteHeader'
import FaqSchema from '../../components/FaqSchema'
import EstimateTag from '../../components/EstimateTag'
import DataFromYouTube from '../../components/DataFromYouTube'
import { CHANNEL_AUDIT_CSS } from './channelAuditStyles'

/* ─── Free SEO tool: YouTube Channel Audit ────────────────────────────────
   /tools/youtube-channel-audit. Free, no login, NO AI: the backend
   (routers/channel_audit_routes.py) reads public YouTube Data API fields and
   scores them with fixed rules (routers/channel_audit_score.py) against
   YTGrowth's own published benchmark studies. 3 quota units per fresh audit,
   raw data cached 24h, so re-scoring by niche and share links are free.

   Share links are ?c=@handle: the server marks them noindex, the canonical
   stays on the bare URL.

   Design: the Vendli seller dashboard's markup and CSS (Overview + Mission),
   ported class for class into channelAuditStyles.js, with every Vendli
   colour swapped for a ytgrowth home page colour. */

const SANS = "'Plus Jakarta Sans', system-ui, sans-serif"
const PAGE_URL = 'https://ytgrowth.io/tools/youtube-channel-audit'

/* Home page tokens (Landing.jsx ED_*). */
const INK = '#14130f'
const SOFT = '#5c574e'
const MUT = '#8a8378'
const CREAM = '#f6f4ef'
const PAPER = '#faf9f6'
const ACCENT = '#e5302a'
const ACCENT_TEXT = '#c22b25'
const GOLD = '#e6b35c'
const GOOD = '#16a34a'
const GOOD_TEXT = GOOD
const WARN = GOLD
const WARN_TEXT = INK
const T_RED = 'rgba(229,48,42,0.07)'
const T_GOOD = 'rgba(22,163,74,0.12)'
const T_WARN = 'rgba(230,179,92,0.2)'
const T_INK = '#efece4'
const D_HI = '#4ade80'
const D_MID = GOLD
const D_LO = ACCENT

function useGlobalStyles() {
  useEffect(() => {
    if (document.getElementById('ytg-ov-styles')) return
    const style = document.createElement('style')
    style.id = 'ytg-ov-styles'
    style.textContent = `
      :root { --yte-bg: ${PAPER}; --yte-surface: #ffffff; --yte-ink: ${INK}; --yte-soft: ${SOFT}; --yte-muted: ${MUT}; --yte-accent: ${ACCENT}; }
      *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
      html { scroll-behavior: smooth; scroll-padding-top: 84px; }
      body { background: ${PAPER}; color: ${INK}; font-family: ${SANS}; overflow-x: hidden; -webkit-font-smoothing: antialiased; }
      ${CHANNEL_AUDIT_CSS}
    `
    document.head.appendChild(style)
  }, [])
}

/* ── Helpers ────────────────────────────────────────────────────────────── */
function fmtNum(n) {
  if (n == null || !isFinite(n)) return '–'
  if (n >= 1e9) return (n / 1e9).toFixed(n >= 1e10 ? 0 : 1) + 'B'
  if (n >= 1e6) return (n / 1e6).toFixed(n >= 1e7 ? 0 : 1) + 'M'
  if (n >= 1e3) return (n / 1e3).toFixed(n >= 1e4 ? 0 : 1) + 'K'
  return Math.round(n).toLocaleString('en-US')
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
function fmtDataDate(epochSeconds) {
  if (!epochSeconds) return ''
  const d = new Date(epochSeconds * 1000)
  const hh = String(d.getUTCHours()).padStart(2, '0')
  const mm = String(d.getUTCMinutes()).padStart(2, '0')
  return `Public data as of ${d.getUTCDate()} ${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}, ${hh}:${mm} UTC`
}

/* A 0-100 value as a colour, light pages and the dark score card. */
function tone(points) {
  if (points == null) return { c: MUT, text: MUT, tint: T_INK, dark: 'rgba(255,255,255,0.4)' }
  if (points >= 75) return { c: GOOD, text: GOOD_TEXT, tint: T_GOOD, dark: D_HI }
  if (points >= 45) return { c: WARN, text: WARN_TEXT, tint: T_WARN, dark: D_MID }
  return { c: ACCENT, text: ACCENT_TEXT, tint: T_RED, dark: D_LO }
}
const BAND_TONE = {
  'Strong': { c: GOOD, text: GOOD_TEXT, tint: T_GOOD, dark: D_HI },
  'Solid': { c: 'rgba(22,163,74,0.45)', text: INK, tint: T_GOOD, dark: '#ffffff' },
  'Needs work': { c: WARN, text: WARN_TEXT, tint: T_WARN, dark: D_MID },
  'At risk': { c: ACCENT, text: ACCENT_TEXT, tint: T_RED, dark: D_LO },
}

function shareParam(ch) {
  if (!ch) return ''
  if (ch.handle) return ch.handle.startsWith('@') ? ch.handle : '@' + ch.handle
  return ch.id
}

/* ── Static content ─────────────────────────────────────────────────────── */
const CHECK_ORDER = ['consistency', 'momentum', 'reach', 'engagement', 'breakouts', 'metadata']
const CHECK_NAMES = {
  consistency: 'Consistency', momentum: 'Momentum', reach: 'Reach per sub',
  engagement: 'Engagement', breakouts: 'Breakouts', metadata: 'Metadata',
}
const CHECK_WEIGHTS = { consistency: 20, momentum: 20, reach: 20, engagement: 15, breakouts: 10, metadata: 15 }
const CHECK_ICONS = { consistency: CalendarDays, momentum: TrendingUp, reach: Users, engagement: Heart, breakouts: Zap, metadata: Tags }
/* One hue per check, for the weight bar. Home page tokens only. */
/* Neutral data (weights, sizes, shares) is drawn in ink tints. Colour is
   kept for meaning: green good, gold fair, red weak, red buttons for actions. */
const inkA = a => `rgba(20,19,15,${a})`
const CHECK_HUES = { consistency: inkA(1), momentum: inkA(0.78), reach: inkA(0.6), engagement: inkA(0.44), breakouts: inkA(0.3), metadata: inkA(0.18) }

const WEIGHTS = [
  { key: 'consistency', short: 'Uploads in the last 90 days', check: 'Upload consistency', measures: 'Public uploads in the last 90 days, capped at 40 points if the last upload is over 30 days old.' },
  { key: 'momentum', short: 'Last 10 videos vs the 40 before', check: 'Recent momentum', measures: 'Median views of your last 10 long-form videos against long-form uploads 11 to 50.' },
  { key: 'reach', short: 'Views as a share of subscribers', check: 'Reach per subscriber', measures: 'Median long-form views as a share of subscribers, against the benchmark for your channel size.' },
  { key: 'engagement', short: '(Likes + comments) / views', check: 'Engagement', measures: 'Median (likes + comments) / views on long-form videos, against your niche.' },
  { key: 'breakouts', short: 'Videos at 2x and 5x your median', check: 'Breakouts', measures: 'Videos reaching 2x and 5x your own median views.' },
  { key: 'metadata', short: 'Descriptions, tags, chapters, titles', check: 'Titles, descriptions and tags', measures: 'Descriptions of 200+ characters, tags, chapters on videos over 8 minutes, and titles of 70 characters or less (half weight).' },
]

const RULES = [
  { t: 'New videos wait a week', s: 'Under 7 days old is left out', d: 'Videos under 7 days old are left out of every views figure, because their views are still climbing.' },
  { t: 'Medians, never averages', s: 'One viral hit can\u2019t skew it', d: 'One viral video can\u2019t hide a slump, and one flop can\u2019t sink a good run.' },
  { t: 'Shorts judged apart', s: '3 minutes or less, scored separately', d: 'Shorts and long-form are scored separately. A Short here means 3 minutes or less, an approximation, because YouTube\u2019s API doesn\u2019t say which videos are Shorts.' },
  { t: 'Hidden likes dropped', s: 'Left out of engagement', d: 'If a channel hides likes on a video, that video is left out of the engagement check.' },
  { t: 'No guessing on thin data', s: 'Under 5 videos: no score', d: 'A check with fewer than 5 usable videos says "Not enough data" and leaves the score. Channels with fewer than 5 public uploads get stats and no score.' },
  { t: 'Same input, same score', s: 'Fixed rules, no AI', d: 'Every fix is written in advance, one per band of each check. Nothing here is generated by AI.' },
]

const BANDS = [
  { band: 'At risk', s: 'Post again on a fixed schedule', range: 'Under 40', from: 0, to: 40, what: 'Views or uploads have dropped a long way. Post again on a fixed schedule, then compare your newest videos with the ones that used to work.' },
  { band: 'Needs work', s: 'Fix upload consistency first', range: '40 to 59', from: 40, to: 60, what: 'Several checks are below benchmark. Fix upload consistency first if it is low, because the other checks need regular uploads to improve.' },
  { band: 'Solid', s: 'One or two weak spots', range: '60 to 79', from: 60, to: 80, what: 'A healthy channel with one or two weak spots. Start with the first fix in the list: it is the one worth the most points.' },
  { band: 'Strong', s: 'Study your breakouts', range: '80 to 100', from: 80, to: 100, what: 'The basics are working. Use the top fix to keep growing, and look at your breakouts for what to make more of.' },
]

const HAND_STEPS = [
  { t: 'Compare 90 days', where: 'Overview', s: 'Last 90 days against the 90 before', d: 'In YouTube Studio, open Analytics and set the range to the last 90 days. Note views, watch time and subscribers gained against the 90 days before.' },
  { t: 'Count your uploads', where: 'Content page', s: 'Sort by date, count the gaps', d: 'Open the Content tab and sort by date. Count your uploads in the last 90 days and the gaps between them.' },
  { t: 'Check click-through', where: 'Video › Reach', s: 'Open each of your last 10 videos', d: 'Under Reach, check impressions click-through rate for your last 10 videos. Low CTR usually means the title or thumbnail is the problem.' },
  { t: 'Read the retention graph', where: 'Video › Engagement', s: 'Per video, find where viewers leave', d: 'Under Engagement, check average view duration and the retention graph of your last 10 videos. Look for the point where most viewers leave.' },
  { t: 'Follow the traffic', where: 'Content', s: 'Browse, suggested and search', d: 'Check traffic sources: browse, suggested and search. A source that dropped tells you where the views went.' },
  { t: 'Study your best three', where: 'Content page', s: 'Sort by views: topic, title, thumbnail', d: 'Open your three best videos of all time and list what they share: topic, title shape, thumbnail style, length. That is your next video brief.' },
]

const FAQS = [
  { q: 'Is this YouTube channel audit free?',
    a: 'Yes. It is free with no login and no email. Each audit reads public data from the YouTube Data API and scores it with fixed rules, so there is nothing to pay for and no limit beyond 20 new audits an hour from one connection.' },
  { q: 'Do I need to connect my YouTube account?',
    a: 'No. The audit only uses public data that anyone can see on YouTube: subscribers, views, likes, comments, upload dates, titles, descriptions and tags. Paste a channel URL, @handle or channel ID and it runs.' },
  { q: 'What does the audit check?',
    a: 'Six things: upload consistency over the last 90 days, recent momentum (your last 10 long-form videos against the 40 before), reach per subscriber, engagement against your niche, breakout videos, and metadata basics like descriptions, tags and chapters. Each check has a weight, and the score is the weighted total out of 100.' },
  { q: "Can I audit a competitor's channel?",
    a: 'Yes. The audit works on any public channel, and the owner is not notified. Auditing a few channels in your niche is a quick way to see what a strong score looks like for channels your size.' },
  { q: 'What is a good YouTube channel audit score?',
    a: '80 or more is Strong, 60 to 79 is Solid, 40 to 59 Needs work and under 40 is At risk. The score is our estimate from public data, not a YouTube metric. A channel scoring 60 against benchmarks from tens of thousands of videos is doing better than most.' },
  { q: "Why doesn't the audit show CTR or retention?",
    a: "Because YouTube doesn't make them public. Click-through rate, retention, traffic sources and audience data only exist in YouTube Studio, for the channel owner. No free tool can see them without you connecting your channel, and any tool that claims to is guessing." },
  { q: 'How often should I audit my channel?',
    a: 'Once a month is enough. Most checks look at your last 10 to 50 uploads, so the score moves as you publish. Audit again after three or four new videos to see whether a fix worked. Results are cached for 24 hours, so running it twice in a day shows the same data.' },
  { q: 'How is this different from the full YTGrowth audit?',
    a: 'The full Channel Audit connects to your channel with your permission, so it can read the private numbers this page cannot: click-through rate, retention, traffic sources and audience. It covers 10 areas and gives a ranked action plan. Pay as you go from $5 with credits that never expire, or subscribe monthly or yearly.' },
]

const RELATED_ICONS = { 'Study': BookOpen, 'Feature': Telescope, 'Free tool': Wrench, 'Full audit': ScanSearch, 'Guide': MapIcon }
const RELATED = [
  { label: 'Study', title: 'Views per subscriber', body: '1,152 channels, 55,964 videos: the reach benchmark this audit uses.', href: '/blog/youtube-views-per-sub-tier' },
  { label: 'Study', title: 'Engagement rate', body: '49,802 videos: the niche engagement medians behind check four.', href: '/blog/youtube-engagement-rate' },
  { label: 'Study', title: 'What counts as viral', body: '54,880 videos: how often a video reaches 2x, 5x and 10x its channel.', href: '/blog/youtube-viral-views-multiple' },
  { label: 'Feature', title: 'Outliers', body: 'Find the videos beating their channel in your niche right now.', href: '/features/outliers' },
  { label: 'Free tool', title: 'Channel Stats Checker', body: 'Subscribers, views and recent uploads for any channel.', href: '/tools/youtube-channel-stats-checker' },
  { label: 'Full audit', title: 'Channel Audit', body: 'Adds CTR, retention, traffic sources and audience from your own channel.', href: '/features/channel-audit' },
  { label: 'Guide', title: 'How to audit a channel', body: 'The step-by-step version, by hand in YouTube Studio.', href: '/blog/youtube-channel-audit' },
  { label: 'Guide', title: 'Channel not growing?', body: 'The usual causes, and what to check first.', href: '/blog/youtube-channel-not-growing' },
]

const SCHEMA = [
  {
    '@context': 'https://schema.org',
    '@type': 'WebApplication',
    name: 'Free YouTube Channel Audit',
    url: PAGE_URL,
    applicationCategory: 'MultimediaApplication',
    operatingSystem: 'Web',
    description: 'Free YouTube channel audit, no login. Scores any channel on uploads, reach, engagement and breakouts against benchmarks from 49,802 videos.',
    offers: { '@type': 'Offer', price: '0', priceCurrency: 'USD' },
    publisher: { '@type': 'Organization', name: 'YTGrowth', url: 'https://ytgrowth.io' },
  },
  {
    '@context': 'https://schema.org',
    '@type': 'BreadcrumbList',
    itemListElement: [
      { '@type': 'ListItem', position: 1, name: 'Home', item: 'https://ytgrowth.io/' },
      { '@type': 'ListItem', position: 2, name: 'Tools', item: 'https://ytgrowth.io/tools' },
      { '@type': 'ListItem', position: 3, name: 'Free YouTube Channel Audit', item: PAGE_URL },
    ],
  },
]

const DEFAULT_NICHES = [
  ['all', 'All niches'], ['beauty', 'Beauty'], ['comedy', 'Comedy'], ['cooking', 'Cooking'],
  ['education', 'Education'], ['entertainment', 'Entertainment'], ['finance', 'Finance'],
  ['fitness', 'Fitness'], ['gaming', 'Gaming'], ['music', 'Music'], ['news', 'News'],
  ['sports', 'Sports'], ['tech', 'Tech'], ['travel', 'Travel'], ['vlogs', 'Vlogs'],
].map(([key, label]) => ({ key, label }))

const EXAMPLE = [
  { key: 'consistency', points: 100 }, { key: 'momentum', points: 70 }, { key: 'reach', points: 45 },
  { key: 'engagement', points: 75 }, { key: 'breakouts', points: 50 }, { key: 'metadata', points: 80 },
]
const TRY = ['@mkbhd', '@veritasium', '@aliabdaal']
const WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

/* ── Small components ───────────────────────────────────────────────────── */
function Ic(p) {
  return createElement(p.i, { size: p.size || 16, strokeWidth: p.stroke || 2.2, 'aria-hidden': 'true', color: p.color })
}

function SecHead({ n, kicker, title, lede }) {
  return (
    <div className="ov-sec-head">
      <span className="ov-eyebrow">{n} · {kicker}</span>
      <h2 className="ov-title">{title}</h2>
      {lede && <p className="ov-lede">{lede}</p>}
    </div>
  )
}

/* The score: a ring cut into six segments, one per check. A segment's length
   is the check's weight (they add up to 100), and how much of it is lit is
   the points that check earned. So the lit share of the ring is the score. */
function SegRing({ checks, size = 112 }) {
  const r = 84, C = 2 * Math.PI * r, gap = 5
  const segs = CHECK_ORDER.map((key, i) => {
    const c = checks.find(x => x.key === key) || { key, points: null }
    const before = CHECK_ORDER.slice(0, i).reduce((n, k) => n + CHECK_WEIGHTS[k], 0)
    return { key, len: (CHECK_WEIGHTS[key] / 100) * C - gap, start: (before / 100) * C, points: c.scored === false ? null : c.points }
  })
  return (
    <svg viewBox="0 0 200 200" width={size} height={size} aria-hidden="true" style={{ transform: 'rotate(-90deg)', flex: 'none' }}>
      {segs.map(s => (
        <g key={s.key}>
          <circle cx="100" cy="100" r={r} fill="none" stroke="rgba(255,255,255,0.12)" strokeWidth="22" strokeDasharray={`${s.len} ${C}`} strokeDashoffset={-s.start} />
          {s.points != null && (
            <circle key={s.points} cx="100" cy="100" r={r} fill="none" stroke={tone(s.points).dark} strokeWidth="22"
              strokeDasharray={`${(s.len * s.points) / 100} ${C}`} strokeDashoffset={-s.start}
              style={{ animation: 'ovDraw 1.1s cubic-bezier(.2,.7,.2,1) both' }} />
          )}
        </g>
      ))}
    </svg>
  )
}

/* Your number against the benchmark. */
function meterFor(c) {
  if (!c.scored) return null
  // The epsilon makes 1.275 read 1.28, matching the server's headline.
  const pct2 = x => `${(x + 1e-9).toFixed(2)}%`
  switch (c.key) {
    case 'consistency': return { v: c.uploads_90d, b: 12, max: Math.max(24, c.uploads_90d), fmt: x => `${x}`, you: 'uploads in 90 days', bench: '12' }
    case 'momentum': return { v: c.ratio, b: 1, max: 2, fmt: x => `${x.toFixed(2)}x`, you: 'vs your earlier videos', bench: '1.00x' }
    case 'reach': return { v: c.share_pct, b: c.benchmark_pct, max: c.benchmark_pct * 2, fmt: pct2, you: 'of subscribers', bench: pct2(c.benchmark_pct) }
    case 'engagement': return { v: c.rate_pct, b: c.benchmark_pct, max: c.benchmark_pct * 2, fmt: pct2, you: 'per view', bench: pct2(c.benchmark_pct) }
    case 'breakouts': return c.top ? { v: c.top.multiple, b: 5, max: 10, fmt: x => `${x.toFixed(1)}x`, you: 'best video vs median', bench: '5.0x' } : null
    case 'metadata': return { v: c.points, b: 100, max: 100, fmt: x => `${x}%`, you: 'of the basics', bench: '100%' }
    default: return null
  }
}

function Meter({ m, color }) {
  const pos = x => `${Math.max(0, Math.min(1, x / m.max)) * 100}%`
  return (
    <div className="tp-meter" title="Your value, and the benchmark tick">
      <span style={{ width: pos(m.v), background: color, transition: 'width .9s cubic-bezier(.2,.7,.2,1)' }} />
      <i style={{ left: pos(m.b) }} />
    </div>
  )
}

/* One check, as a Vendli "Today's products" item: a figure where the
   product photo goes, then name, a money-style dl and a full-width button. */
function CheckItem({ c }) {
  const p = c.scored ? c.points : null
  const t = tone(p)
  const m = meterFor(c)
  return (
    <li id={`check-${c.key}`} className="tp-item">
      <div className="tp-img tp-fig">
        <div className="tp-fig-top">
          <span className="tp-fig-ico"><Ic i={CHECK_ICONS[c.key] || Gauge} /></span>
          <span className={`ov-pill ${p == null ? '' : p >= 75 ? 'is-money' : p >= 45 ? 'is-fair' : 'is-stop'}`}>{p == null ? 'No data' : p >= 75 ? 'Strong' : p >= 45 ? 'Fair' : 'Weak'}</span>
        </div>
        <p className="tp-fig-v" style={{ color: p == null ? MUT : INK }}>{p ?? '–'}<small>{p == null ? 'not scored' : '/100'}</small></p>
        {m ? <Meter m={m} color={t.c} /> : <div className="tp-meter" />}
      </div>
      <div className="tp-main">
        <h3 className="tp-name">{c.title}</h3>
        <p className="tp-fix">{c.headline}</p>
        {m && (
          <dl className="tp-money">
            <div><dt>You</dt><dd className={p != null && p < 45 ? 'is-low' : p != null && p >= 75 ? 'is-keep' : ''}>{m.fmt(m.v)}</dd></div>
            <div><dt>Benchmark</dt><dd>{m.bench}</dd></div>
            <div><dt>Weight</dt><dd>{c.weight} pts</dd></div>
          </dl>
        )}
        {!m && <dl className="tp-money"><div><dt>Weight</dt><dd>{c.weight} pts</dd></div><div><dt>Points</dt><dd>Not scored</dd></div></dl>}
        {!c.scored && c.detail && <p className="tp-tip"><Clock aria-hidden="true" />{c.detail}</p>}
        {c.fix && <p className="tp-tip"><Lightbulb aria-hidden="true" />{c.fix}</p>}
        {c.links?.length > 0 && (
          <div style={{ display: 'grid', gap: '0.5rem', marginTop: 'auto' }}>
            {c.links.map(l => <a key={l.href} href={l.href} className="ov-btn is-ghost tp-btn">{l.label} <ArrowRight /></a>)}
          </div>
        )}
      </div>
    </li>
  )
}

/* Vendli's FirstSaleMission: a count, a bar, ticked steps, a next step. */
function Mission({ title, lede, steps, done, next, plain }) {
  return (
    <section className="ov-card ov-card-pad">
      <div className="ms-head">
        <div>
          <h2>{title}</h2>
          {lede && <p>{lede}</p>}
        </div>
        {!plain && <p className="ms-count"><strong>{done}</strong>/{steps.length}</p>}
      </div>
      {!plain && <div className="ms-bar"><span style={{ width: `${(done / steps.length) * 100}%` }} /></div>}
      <ol className="ms-steps">
        {steps.map(s => (
          <li key={s.key} className={`ms-step${s.state ? ' is-' + s.state : ''}`}>
            <span className="ms-mark" aria-hidden="true">
              {s.state === 'done' && <Check strokeWidth={3} />}
              {s.state === 'locked' && <Lock size={13} strokeWidth={2.4} />}
            </span>
            <span className="ms-step-main">
              <span className="ms-step-title">{s.title}</span>
              {s.note && <span className="ms-step-note">{s.note}</span>}
            </span>
            {s.tick && (s.href
              ? <a href={s.href} className={`ms-tick${s.tickTone ? ' is-' + s.tickTone : ''}`}>{s.tick}</a>
              : <span className={`ms-tick${s.tickTone ? ' is-' + s.tickTone : ''}`}>{s.tick}</span>)}
          </li>
        ))}
      </ol>
      {next && (
        <div className="ms-foot">
          <div>
            <span className="ms-next-k">Next step</span>
            <p style={{ fontWeight: 700, fontSize: 'var(--ov-base)' }}>{next.label}</p>
          </div>
          <a href={next.href} className="ms-btn">{next.cta} <ArrowRight /></a>
        </div>
      )}
    </section>
  )
}

/* Vendli's TaskList: outlined numerals, a pill, an amount and an Open button. */
function Tasks({ title, lede, link, rows, foot }) {
  return (
    <section className="ov-card ov-card-pad">
      <div className="ov-head">
        <div>
          <h2>{title}</h2>
          {lede && <p>{lede}</p>}
        </div>
        {link}
      </div>
      <ol className="ov-tasks-list">
        {rows.map((r, i) => (
          <li key={r.key} className={`ov-task${r.amt == null && !r.where ? ' is-plain' : ''}${i === 0 && r.amt != null ? ' is-stop' : ''}`}>
            <span className="ov-task-n" aria-hidden="true">{i + 1}</span>
            <div className="ov-task-main">
              <div className="ov-task-row">
                <h3 className="ov-task-do">{r.title}</h3>
                {r.pill && <span className={`ov-pill ${r.pillTone || ''}`}>{r.pill}</span>}
              </div>
              <p className="ov-task-why">{r.why}</p>
              {r.meta && <p className="ov-task-meta">{r.meta}</p>}
            </div>
            {r.where && (
              <div className="ov-task-end is-where">
                <div className="ov-amt">
                  <span className="ov-amt-k">Where</span>
                  <span className="ov-amt-v" style={{ color: INK, fontSize: 'var(--ov-md)' }}>{r.where}</span>
                </div>
              </div>
            )}
            {r.amt != null && (
              <div className="ov-task-end">
                <div className="ov-amt">
                  <span className="ov-amt-k">Worth</span>
                  <span className="ov-amt-v"><small>+</small>{r.amt} {r.amt === 1 ? 'pt' : 'pts'}</span>
                </div>
                <a href={r.href} className="ov-go">Open <ArrowRight /></a>
              </div>
            )}
          </li>
        ))}
      </ol>
      {foot && <div className="ov-tasks-foot">{foot}</div>}
    </section>
  )
}

/* Vendli's StageCard: a proportional bar, then the key. */
function Stages({ title, note, segs, rows, scale, foot, fill }) {
  return (
    <section className={`ov-stages${fill ? ' is-fill' : ''}`}>
      <div className="ov-head">
        <h2>{title}</h2>
        {note && <span className="ov-head-note">{note}</span>}
      </div>
      <div className="ov-bar" role="img" aria-label={title}>
        {segs.map(s => <span key={s.key} className="ov-bar-seg" style={{ width: `${s.w}%`, background: s.c }} />)}
      </div>
      {scale && <div className="ov-scale">{scale.map(v => <span key={v}>{v}</span>)}</div>}
      <ul className="ov-stage-list">
        {rows.map(r => (
          <li key={r.key} className={`ov-stage${r.zero ? ' is-zero' : ''}`}>
            <span className="ov-stage-key" style={{ background: r.c }} />
            <span className="ov-stage-l">{r.label}</span>
            <span className="ov-stage-n">{r.n}</span>
            {r.note && <span className="ov-stage-note">{r.note}</span>}
          </li>
        ))}
      </ul>
      {foot && <div className="ov-stages-foot">{foot}</div>}
    </section>
  )
}

/* Vendli's MoneyCard, holding the score. */
function ScoreCard({ score, band, checks, sub, split, label = 'YTGrowth score' }) {
  return (
    <section className="ov-money">
      <span className="ov-money-k">{label}</span>
      <div className="ov-money-row">
        <div>
          <p className="ov-money-v" style={{ color: score == null ? '#fff' : (BAND_TONE[band] || {}).dark || D_HI }}>{score ?? '–'}<small>/100</small></p>
          {band && <p style={{ marginTop: '0.55rem' }}><span className="ov-pill" style={{ background: 'rgba(255,255,255,0.12)', color: '#fff' }}>{band}</span></p>}
        </div>
        <SegRing checks={checks} size={108} />
      </div>
      {sub && <p className="ov-money-sub">{sub}</p>}
      {split && (
        <dl className="ov-money-split">
          {split.map(s => <div key={s.k}><dt>{s.k}</dt><dd>{s.v}</dd></div>)}
        </dl>
      )}
    </section>
  )
}

const SAMPLE_FIXES = [
  { key: 'reach', title: 'Reach per sub', why: 'Your median video reaches less of your audience than channels your size.', amt: 11 },
  { key: 'breakouts', title: 'Breakouts', why: 'One video in your last 50 reached 2x your median, none reached 5x.', amt: 5 },
]

/* ── Main component ─────────────────────────────────────────────────────── */
export default function YoutubeChannelAudit() {
  useGlobalStyles()

  const [inputUrl, setInputUrl] = useState('')
  const [niche, setNiche]       = useState('')
  const [data, setData]         = useState(null)
  const [loading, setLoading]   = useState(false)
  const [error, setError]       = useState('')
  const [copied, setCopied]     = useState(false)
  const [openFaq, setOpenFaq]   = useState(0)
  const resultsRef = useRef(null)

  function runAudit(q, nicheKey, { scroll = true } = {}) {
    if (!q) return
    setError('')
    setLoading(true)
    const params = new URLSearchParams({ q })
    if (nicheKey) params.set('niche', nicheKey)
    fetch(`/api/channel-audit/run?${params}`)
      .then(async r => {
        const body = await r.json().catch(() => ({}))
        if (!r.ok) throw new Error(body.error || `Audit failed (${r.status})`)
        return body
      })
      .then(d => {
        setData(d)
        setNiche(d.niche || '')
        setLoading(false)
        const c = shareParam(d.channel)
        if (c && typeof window !== 'undefined') {
          window.history.replaceState(null, '', `/tools/youtube-channel-audit?c=${encodeURIComponent(c)}`)
        }
        if (scroll) setTimeout(() => { resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' }) }, 80)
      })
      .catch(e => {
        setError(e.message || 'Something went wrong.')
        setLoading(false)
      })
  }

  // Share links: /tools/youtube-channel-audit?c=@handle runs from cache.
  useEffect(() => {
    const c = new URLSearchParams(window.location.search).get('c')
    if (c) {
      // Reading the share link once on mount; the prerendered HTML has no ?c=.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setInputUrl(c)
      runAudit(c, '')
    }
  }, [])

  function handleSubmit(e) {
    e.preventDefault()
    const q = inputUrl.trim()
    if (!q) return
    // A niche picked before the first audit applies; after that, a new
    // channel starts from its own detected niche.
    runAudit(q, data ? '' : niche)
    setData(null)
  }

  function tryHandle(h) {
    setInputUrl(h)
    runAudit(h, '')
    setData(null)
  }

  function changeNiche(key) {
    setNiche(key)
    if (data?.channel) runAudit(data.channel.id, key, { scroll: false })
  }

  function copyShare() {
    const url = `${PAGE_URL}?c=${encodeURIComponent(shareParam(data?.channel))}`
    navigator.clipboard?.writeText(url).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 1800)
    }).catch(() => {})
  }

  const ch = data?.channel
  const ex = data?.extras || {}
  const scored = data?.status === 'scored'
  const checks = data?.checks || []
  const fixes = data?.top_fixes || []
  const gain = Math.round(fixes.reduce((n, f) => n + (f.points_missing || 0), 0))
  const potential = scored ? Math.min(100, data.score + gain) : null
  const pts = f => Math.max(1, Math.round(f.points_missing))
  const handle = ch && shareParam(ch).startsWith('@') ? shareParam(ch) : null
  const cons = checks.find(x => x.key === 'consistency')
  const checkOf = key => checks.find(x => x.key === key) || {}
  const pointsOf = key => { const c = checkOf(key); return c.scored === false ? null : c.points }
  const strongCount = CHECK_ORDER.filter(k => (pointsOf(k) ?? -1) >= 75).length

  return (
    <div style={{ fontFamily: SANS, background: PAPER, color: INK, overflowX: 'clip' }}>
      <SiteHeader />
      <FaqSchema items={FAQS} />
      {SCHEMA.map((ld, i) => (
        <script key={i} type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld) }} />
      ))}

      <div className="ov">
        {/* ══ The greeting band ══ */}
        <header className="ov-top">
          <div className="ov-wrap">
            <span className="ov-eyebrow">Free · No login · No AI</span>
            {ch ? (
              <h1 className="ov-title" style={{ maxWidth: '26ch', overflowWrap: 'anywhere' }}>
                {ch.title} {scored ? <>scores <span className="ov-hl">{data.score}/100</span></> : <>is <span className="ov-hl">too new</span> to score</>}
              </h1>
            ) : (
              <h1 className="ov-title">Free YouTube <span className="ov-hl">Channel Audit</span></h1>
            )}
            <p className="ov-lede">
              {ch
                ? [handle, data.niche_label, ch.country, ex.channel_age_years != null ? `${ex.channel_age_years} years on YouTube` : null].filter(Boolean).join(' · ')
                : 'Paste any channel. Get a score out of 100 on six checks, measured against benchmarks from 49,802 real videos, with a fix for every weak spot.'}
            </p>

            <form onSubmit={handleSubmit} className="ov-search">
              <input
                type="text"
                value={inputUrl}
                onChange={e => setInputUrl(e.target.value)}
                placeholder="Channel URL or @handle"
                className="ov-input"
                aria-label="YouTube channel URL, handle or ID"
              />
              <button type="submit" className="ov-btn" disabled={loading || !inputUrl.trim()}>
                {loading ? 'Scanning' : <>Run audit <ArrowRight /></>}
              </button>
            </form>

            <div className="ov-tools">
              {!data && <>
                <span>Try</span>
                {TRY.map(h => <button key={h} type="button" className="ov-chip" onClick={() => tryHandle(h)} disabled={loading}>{h}</button>)}
                <span className="ov-sepv" />
              </>}
              <label htmlFor="ov-niche">Niche</label>
              <select id="ov-niche" className="ov-select" value={niche} onChange={e => changeNiche(e.target.value)}>
                {!data && <option value="">Detect from channel</option>}
                {(data?.niches || DEFAULT_NICHES).map(n => (
                  <option key={n.key} value={n.key}>
                    {n.label}{data && n.key === data.detected_niche ? ' (detected)' : ''}
                  </option>
                ))}
              </select>
            </div>

            {error && <p role="alert" className="ov-err">{error}</p>}
          </div>
        </header>

        {/* ══ Scanning ══ */}
        {loading && !data && (
          <div className="ov-body" ref={resultsRef}>
            <div className="ov-wrap">
              <section className="ov-card ov-card-pad" style={{ display: 'flex', alignItems: 'center', gap: '0.85rem' }}>
                <span className="ov-spin" />
                <p style={{ fontWeight: 700 }}>Reading the last 50 uploads from YouTube</p>
              </section>
            </div>
          </div>
        )}

        {/* ══ Idle: the same dashboard, filled with a sample channel ══ */}
        {!data && !loading && (
          <div className="ov-body">
            <div className="ov-wrap">
              <div className="ov-grid is-score-first">
                <div className="ov-col">
                  <Tasks
                    title="Fix these first"
                    lede="A sample audit: every weak check comes with a fix, ranked by the points it is worth."
                    link={<span className="ov-head-note">Sample</span>}
                    rows={SAMPLE_FIXES.map(f => ({ ...f, href: '#how-it-works', pill: f.key === 'reach' ? 'Biggest gain' : null, pillTone: 'is-money' }))}
                    foot={<span>Do both: <strong>71</strong> could reach <strong>87</strong></span>}
                  />
                  <Mission
                    title="Six checks"
                    lede="Checks at 75 or more are ticked. The rest get a fix."
                    done={EXAMPLE.filter(c => c.points >= 75).length}
                    steps={EXAMPLE.map(c => ({
                      key: c.key, title: CHECK_NAMES[c.key], note: WEIGHTS.find(w => w.key === c.key).short,
                      state: c.points >= 75 ? 'done' : c.key === 'reach' ? 'next' : null,
                      tick: String(c.points), tickTone: c.points >= 75 ? 'on' : c.points < 45 ? 'low' : null,
                    }))}
                  />
                </div>
                <aside className="ov-rail">
                  <ScoreCard
                    label="Sample score"
                    score={71} band="Solid" checks={EXAMPLE}
                    sub="A beauty channel with 73.4K subscribers."
                    split={[{ k: 'Checks', v: '6' }, { k: 'Videos read', v: 'Last 50' }, { k: 'Benchmarked on', v: '49,802' }, { k: 'Logins', v: '0' }]}
                  />
                  <Mission
                    title="What this can't see"
                    lede="Only in YouTube Studio, for the owner."
                    plain done={0}
                    steps={[['ctr', 'Click-through rate'], ['ret', 'Retention'], ['src', 'Traffic sources'], ['aud', 'Audience']].map(([key, title]) => ({ key, title, state: 'locked', note: 'Full audit only' }))}
                    next={{ label: 'Full Channel Audit', href: '/features/channel-audit', cta: 'See it' }}
                  />
                </aside>
              </div>
            </div>
          </div>
        )}

        {/* ══ Results ══ */}
        {ch && (
          <div className="ov-body" ref={resultsRef} style={{ opacity: loading ? 0.5 : 1, transition: 'opacity .2s', scrollMarginTop: 64 }}>
            <div className="ov-wrap">
              <div className="ov-grid is-score-first">

                {/* ── Main column ── */}
                <div className="ov-col">
                  {!scored ? (
                    <section className="ov-clear">
                      <h2>Too new to score</h2>
                      <p>This channel has {ex.sample_size || 'no'} public upload{ex.sample_size === 1 ? '' : 's'}. The audit needs at least 5 to compare videos with each other.</p>
                      <a href="/blog/youtube-channel-audit" className="ov-btn">Audit it by hand <ArrowRight /></a>
                    </section>
                  ) : fixes.length === 0 ? (
                    <section className="ov-clear">
                      <h2>Nothing to fix</h2>
                      <p>Every check is at full marks. Look at your breakouts for what to make more of.</p>
                      <a href="#check-breakouts" className="ov-btn">See breakouts <ArrowRight /></a>
                    </section>
                  ) : (
                    <Tasks
                      title="Fix these first"
                      lede={`${fixes.length} fix${fixes.length === 1 ? '' : 'es'}, ranked by the points each one is worth.`}
                      link={<a href="#checks" className="ov-link">All checks</a>}
                      rows={fixes.map((f, i) => ({
                        key: f.key, title: f.title, why: f.fix, amt: pts(f), href: `#check-${f.key}`,
                        pill: i === 0 ? 'Biggest gain' : null, pillTone: 'is-money',
                      }))}
                      foot={<span>Do all {fixes.length}: <strong>{data.score}</strong> could reach <strong>{potential}</strong></span>}
                    />
                  )}

                  {scored && (
                    <Mission
                      title="Six checks"
                      lede="Checks at 75 or more are ticked. Tap a score for the detail."
                      done={strongCount}
                      steps={CHECK_ORDER.map(key => {
                        const c = checkOf(key), p = pointsOf(key)
                        return {
                          key, title: CHECK_NAMES[key], note: c.headline,
                          state: p != null && p >= 75 ? 'done' : fixes[0]?.key === key ? 'next' : null,
                          tick: p == null ? 'n/a' : String(p), href: `#check-${key}`,
                          tickTone: p == null ? null : p >= 75 ? 'on' : p < 45 ? 'low' : null,
                        }
                      })}
                      next={fixes[0] ? { label: fixes[0].title, href: `#check-${fixes[0].key}`, cta: 'Open the fix' } : null}
                    />
                  )}

                </div>

                {/* ── Rail ── */}
                <aside className="ov-rail">
                  <ScoreCard
                    score={scored ? data.score : null}
                    band={scored ? data.band : null}
                    checks={checks}
                    sub={scored ? (fixes.length ? `Do all ${fixes.length} fixes and it could reach ${potential}.` : 'Every check is at full marks.') : 'Needs 5 public uploads to score.'}
                    split={[
                      { k: 'Subscribers', v: ch.subscriberHidden ? 'Hidden' : fmtNum(ch.subscribers) },
                      { k: 'Total views', v: fmtNum(ch.total_views) },
                      { k: 'Videos', v: fmtNum(ch.video_count) },
                      { k: 'Uploads, 90 days', v: ex.uploads_90d ?? '–' },
                    ]}
                  />

                  <section className="ov-store">
                    <span className="ov-store-k">Share this audit</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginTop: '0.75rem' }}>
                      {ch.thumbnail && <img src={ch.thumbnail} alt="" className="ov-avatar" referrerPolicy="no-referrer" />}
                      <div style={{ minWidth: 0 }}>
                        <p style={{ fontWeight: 700, overflowWrap: 'anywhere', lineHeight: 1.3 }}>{ch.title}</p>
                        {cons?.days_since_last != null && <p style={{ fontSize: 'var(--ov-xs)', color: SOFT }}>Last upload {cons.days_since_last === 0 ? 'today' : `${cons.days_since_last} day${cons.days_since_last === 1 ? '' : 's'} ago`}</p>}
                      </div>
                    </div>
                    <p className="ov-store-url">ytgrowth.io/tools/youtube-channel-audit?c={shareParam(ch)}</p>
                    <div className="ov-store-acts">
                      <button type="button" onClick={copyShare} className="ov-btn">{copied ? <><Check /> Copied</> : <><Copy /> Copy link</>}</button>
                      <a href={`https://www.youtube.com/channel/${ch.id}`} target="_blank" rel="noopener noreferrer" className="ov-btn is-ghost" aria-label="View on YouTube">YouTube <ExternalLink /></a>
                    </div>
                  </section>

                  <Mission
                    title="What this can't see"
                    lede="Only in YouTube Studio, for the owner."
                    plain done={0}
                    steps={[['ctr', 'Click-through rate'], ['ret', 'Retention'], ['src', 'Traffic sources'], ['aud', 'Audience']].map(([key, title]) => ({ key, title, state: 'locked', note: 'Full audit only' }))}
                    next={{ label: 'Full Channel Audit', href: '/features/channel-audit', cta: 'See it' }}
                  />
                </aside>
              </div>

              <div className="ov-col" style={{ marginTop: '1.5rem' }}>
                  {checks.length > 0 && (
                    <section className="ov-card ov-card-pad" id="checks" style={{ scrollMarginTop: 96 }}>
                      <div className="ov-head">
                        <div>
                          <h2>Check by check</h2>
                          <p>The tick on each bar is the benchmark.</p>
                        </div>
                        <span className="ov-head-note">{checks.length} checks</span>
                      </div>
                      <ul className="tp-list is-checks">
                        {checks.map(c => <CheckItem key={c.key} c={c} />)}
                      </ul>
                    </section>
                  )}

                  {ex.sample_size > 0 && (
                    <section className="ov-card ov-card-pad">
                      <div className="ov-head">
                        <div>
                          <h2>{ex.sample_size === 1 ? 'From the last upload' : `From the last ${ex.sample_size} uploads`}</h2>
                          <p>Context for the score, not scored itself.</p>
                        </div>
                      </div>
                      <ul className="tp-list">
                        <li className="tp-item is-row">
                          {ex.most_viewed?.thumbnail
                            ? <div className="tp-img is-video"><img src={ex.most_viewed.thumbnail} alt="" referrerPolicy="no-referrer" /></div>
                            : <div className="tp-img tp-fig"><span className="tp-fig-ico"><Ic i={Trophy} /></span></div>}
                          <div className="tp-main">
                            <span className="ms-next-k">Most viewed</span>
                            <h3 className="tp-name is-clamp">{ex.most_viewed?.title || '–'}</h3>
                            <dl className="tp-money"><div><dt>Views</dt><dd>{fmtNum(ex.most_viewed?.views)}</dd></div></dl>
                            {ex.most_viewed && <a href={`https://www.youtube.com/watch?v=${ex.most_viewed.id}`} target="_blank" rel="noopener noreferrer" className="ov-btn is-ghost tp-btn">Watch <ExternalLink /></a>}
                          </div>
                        </li>
                        <li className="tp-item">
                          <div className="tp-img tp-fig">
                            <div className="tp-fig-top"><span className="tp-fig-ico"><Ic i={Smartphone} /></span></div>
                            <p className="tp-fig-v">{Math.round((ex.shorts_share || 0) * 100)}%<small>Shorts</small></p>
                            <div className="tp-meter" style={{ background: inkA(0.18) }}><span style={{ width: `${(ex.shorts_share || 0) * 100}%`, background: INK }} /></div>
                          </div>
                          <div className="tp-main">
                            <h3 className="tp-name">Format mix</h3>
                            <dl className="tp-money">
                              <div><dt>Shorts</dt><dd>{ex.shorts_count}</dd></div>
                              <div><dt>Long-form</dt><dd>{ex.long_count}</dd></div>
                              <div><dt>Median, long-form</dt><dd>{fmtNum(ex.long_median_views)}</dd></div>
                              <div><dt>Median, Shorts</dt><dd>{fmtNum(ex.shorts_median_views)}</dd></div>
                            </dl>
                          </div>
                        </li>
                        <li className="tp-item">
                          <div className="tp-img tp-fig">
                            <div className="tp-fig-top"><span className="tp-fig-ico"><Ic i={Clock} /></span></div>
                            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(7, 1fr)', gap: 3 }}>
                              {WEEK.map(d => {
                                const on = d === ex.top_weekday
                                return <span key={d} style={{ height: 30, display: 'grid', placeItems: 'center', background: on ? INK : '#fff', color: on ? '#fff' : MUT, fontSize: 11, fontWeight: 800 }}>{d.charAt(0)}</span>
                              })}
                            </div>
                          </div>
                          <div className="tp-main">
                            <h3 className="tp-name">Usual upload</h3>
                            <dl className="tp-money">
                              <div><dt>Day</dt><dd>{ex.top_weekday || '–'}</dd></div>
                              <div><dt>Hour, UTC</dt><dd>{ex.top_weekday ? `${String(ex.top_hour_utc).padStart(2, '0')}:00` : '–'}</dd></div>
                            </dl>
                          </div>
                        </li>
                      </ul>
                      <p className="tp-note">A Short here means 3 minutes or less, an approximation: YouTube's API doesn't label Shorts.</p>
                    </section>
                  )}
                              </div>

              <div className="ov-foot-meta">
                {scored && <EstimateTag color={MUT} label="YTGrowth estimate, not a YouTube metric" />}
                <span>{fmtDataDate(data.fetched_at)}</span>
              </div>
              <div style={{ marginTop: 8 }}><DataFromYouTube /></div>
            </div>
          </div>
        )}

        {/* ══ 01 Method ══ */}
        <section className="ov-sec" id="how-it-works">
          <div className="ov-wrap">
            <SecHead n="01" kicker="Method" title="How the score works" lede="Three steps, about two seconds, and 3 units of our daily YouTube API quota per channel." />
            <ul className="tp-list" style={{ marginBottom: '1.5rem' }}>
              {[
                { I: Search, t: 'Read', d: 'The channel\u2019s public stats and its last 50 uploads: views, likes, comments, length, title, description and tags.' },
                { I: ListChecks, t: 'Check', d: 'Six checks run on that data. Each one scores 0 to 100 against a benchmark from our own studies.' },
                { I: Gauge, t: 'Score', d: 'A weighted total out of 100, so a weak upload schedule costs more than a missing tag. Plus the three fixes worth the most.' },
              ].map((s, i) => (
                <li key={s.t} className="tp-item">
                  <div className="tp-img tp-fig" style={{ minHeight: 0, flexDirection: 'row', alignItems: 'center' }}>
                    <span className="tp-fig-ico">{createElement(s.I, { size: 17, strokeWidth: 2.2, 'aria-hidden': 'true' })}</span>
                    <span className="ov-task-n" aria-hidden="true">{String(i + 1).padStart(2, '0')}</span>
                  </div>
                  <div className="tp-main">
                    <h3 className="tp-name" style={{ fontSize: 'var(--ov-md)' }}>{s.t}</h3>
                    <p className="ov-copy">{s.d}</p>
                  </div>
                </li>
              ))}
            </ul>
            <div className="ov-g2">
              <Stages
                title="Where the 100 points come from"
                note="Weights"
                segs={CHECK_ORDER.map(k => ({ key: k, c: CHECK_HUES[k], w: CHECK_WEIGHTS[k] }))}
                rows={WEIGHTS.map(w => ({ key: w.key, c: CHECK_HUES[w.key], label: w.check, n: `${CHECK_WEIGHTS[w.key]} pts`, note: w.short }))}
              />
              <Mission
                title="Rules that keep it honest"
                lede="Applied to every channel, every time."
                plain done={RULES.length}
                steps={RULES.map(r => ({ key: r.t, title: r.t, note: r.s, state: 'done' }))}
              />
            </div>
          </div>
        </section>

        {/* ══ 02 Benchmarks ══ */}
        <section className="ov-sec is-cream">
          <div className="ov-wrap">
            <SecHead n="02" kicker="Benchmarks" title="Where the benchmarks come from" lede="Every check compares you with a number from one of our own studies, not a rule of thumb." />
            <ul className="tp-list">
              <li className="tp-item">
                <div className="tp-img tp-fig" style={{ background: '#fff' }}>
                  <div className="tp-fig-top"><span className="tp-fig-ico"><Ic i={Users} /></span><span className="ov-pill">Views / subs</span></div>
                  <div style={{ display: 'flex', alignItems: 'flex-end', gap: 10, height: 96 }}>
                    {[['10K', 10.58], ['100K', 5.29], ['1M', 2.93]].map(([l, v]) => (
                      <div key={l} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 4, justifyContent: 'flex-end', height: '100%' }}>
                        <span style={{ fontSize: 'var(--ov-2xs)', fontWeight: 800 }}>{v}%</span>
                        <span style={{ width: '100%', height: `${(v / 10.58) * 64}px`, background: inkA(v > 10 ? 1 : v > 5 ? 0.6 : 0.3) }} />
                        <span style={{ fontSize: 'var(--ov-2xs)', fontWeight: 600, color: MUT }}>{l}</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="tp-main">
                  <h3 className="tp-name" style={{ fontSize: 'var(--ov-md)' }}>Reach per subscriber</h3>
                  <p className="ov-copy">1,152 channels and 55,964 videos, from our <a href="/blog/youtube-views-per-sub-tier">views per sub study</a>. Your benchmark is read off this curve for your size.</p>
                </div>
              </li>
              <li className="tp-item">
                <div className="tp-img tp-fig" style={{ background: '#fff' }}>
                  <div className="tp-fig-top"><span className="tp-fig-ico"><Ic i={Heart} /></span><span className="ov-pill">By niche</span></div>
                  <div style={{ display: 'grid', gap: 10 }}>
                    {[['Beauty, highest', 4.659], ['News, lowest', 2.29]].map(([l, v]) => (
                      <div key={l}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--ov-xs)', fontWeight: 700, marginBottom: 4 }}><span>{l}</span><span>{v.toFixed(2)}%</span></div>
                        <div className="tp-meter"><span style={{ width: `${(v / 5) * 100}%`, background: inkA(v > 4 ? 1 : 0.45) }} /></div>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="tp-main">
                  <h3 className="tp-name" style={{ fontSize: 'var(--ov-md)' }}>Engagement by niche</h3>
                  <p className="ov-copy">49,802 videos, from our <a href="/blog/youtube-engagement-rate">engagement rate study</a>. You are compared with your own niche.</p>
                </div>
              </li>
              <li className="tp-item">
                <div className="tp-img tp-fig" style={{ background: '#fff' }}>
                  <div className="tp-fig-top"><span className="tp-fig-ico"><Ic i={Zap} /></span><span className="ov-pill">Breakout odds</span></div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                    {[['reach 2x', 22.4], ['reach 5x', 8]].map(([l, v]) => (
                      <div key={l}>
                        <p className="tp-fig-v" style={{ fontSize: 'var(--ov-xl)' }}>{v}<small>%</small></p>
                        <p style={{ fontSize: 'var(--ov-2xs)', fontWeight: 700, color: MUT, marginTop: 4 }}>{l}</p>
                      </div>
                    ))}
                  </div>
                </div>
                <div className="tp-main">
                  <h3 className="tp-name" style={{ fontSize: 'var(--ov-md)' }}>Breakout odds</h3>
                  <p className="ov-copy">54,880 videos, from our <a href="/blog/youtube-viral-views-multiple">viral views study</a>, applied as an <a href="/blog/youtube-outlier-video">outlier score</a>.</p>
                </div>
              </li>
            </ul>
          </div>
        </section>

        {/* ══ 03 Limits ══ */}
        <section className="ov-sec">
          <div className="ov-wrap">
            <SecHead n="03" kicker="Limits" title="What a free audit can't see" lede="YouTube only shows click-through rate, retention, traffic sources and audience to the channel owner, in YouTube Studio. They explain most of why a video does or doesn't take off." />
            <div className="ov-g2" style={{ marginBottom: '1.5rem' }}>
              <Mission
                title="Public"
                lede="What this audit reads"
                plain done={3}
                steps={['Subscribers, views, upload dates', 'Likes and comments, last 50 uploads', 'Titles, descriptions, tags, chapters'].map(t => ({ key: t, title: t, state: 'done' }))}
              />
              <Mission
                title="Private"
                lede="Only in YouTube Studio"
                plain done={0}
                steps={['Click-through rate', 'Retention and drop-off', 'Traffic sources and audience'].map(t => ({ key: t, title: t, state: 'locked' }))}
              />
            </div>
            <section className="ov-store" style={{ display: 'flex', alignItems: 'center', gap: '1.25rem', flexWrap: 'wrap' }}>
              <p className="ov-copy" style={{ flex: '1 1 320px' }}>The score shows that views fell, not why. For clicks and retention, open Studio or run the full audit.</p>
              <a href="/features/channel-audit" className="ov-btn">Full Channel Audit <ArrowRight /></a>
            </section>
          </div>
        </section>

        {/* ══ 04 Reading the score ══ */}
        <section className="ov-sec is-cream">
          <div className="ov-wrap">
            <SecHead n="04" kicker="Reading it" title="How to read your score" />
            <div className="ov-g2" style={{ alignItems: 'stretch' }}>
              <Stages
                title="Score bands"
                note="0 to 100"
                segs={BANDS.map(b => ({ key: b.band, c: BAND_TONE[b.band].c, w: b.to - b.from }))}
                scale={[0, 40, 60, 80, 100]}
                rows={[...BANDS].reverse().map(b => ({ key: b.band, c: BAND_TONE[b.band].c, label: b.band, n: b.range, note: b.s }))}
              />
              <div className="ov-col">
              <section className="ov-card ov-card-pad">
                <div className="ov-head"><h2>How fixes are ranked</h2></div>
                <div className="fx-eq">
                  <div className="fx-t"><span>Weight</span><b>20</b></div>
                  <i>×</i>
                  <div className="fx-t"><span>Points missing</span><b>55%</b></div>
                  <i>=</i>
                  <div className="fx-t is-gain"><span>Fix worth</span><b>+11</b></div>
                </div>
              </section>
              <section className="ov-money" style={{ flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
                <span className="ov-money-k">Reading the ring</span>
                <div className="ov-money-row">
                  <p className="ov-money-sub" style={{ marginTop: 0, fontSize: 'var(--ov-sm)', maxWidth: '26ch' }}>One segment per check. Its length is the weight, the lit part is the points earned.</p>
                  <SegRing checks={EXAMPLE} size={108} />
                </div>
              </section>
              </div>
            </div>
          </div>
        </section>

        {/* ══ 05 By hand ══ */}
        <section className="ov-sec">
          <div className="ov-wrap">
            <SecHead n="05" kicker="By hand" title="How to audit a channel by hand" lede={<>If it's your channel, YouTube Studio has the private half of the picture. The full walkthrough is in our <a href="/blog/youtube-channel-audit" className="ov-link">channel audit guide</a>.</>} />
            <Tasks
              title="Six steps in YouTube Studio"
              lede="In Analytics, called Insights on newer desktop layouts. Advanced mode has the detailed numbers."
              link={<span className="ov-head-note">About 30 min</span>}
              rows={HAND_STEPS.map(s => ({ key: s.t, title: s.t, why: s.s, where: s.where }))}
              foot={<span>Views falling with no obvious cause? Read <a href="/blog/youtube-views-dropped-suddenly" className="ov-link">why views drop suddenly</a> and <a href="/blog/youtube-channel-plateau" className="ov-link">how to beat a plateau</a>.</span>}
            />
          </div>
        </section>

        {/* ══ 06 Go further ══ */}
        <section className="ov-sec is-cream">
          <div className="ov-wrap">
            <SecHead n="06" kicker="Go further" title="The studies and tools behind the audit" />
            <ul className="ws-list is-2">
              {RELATED.map(r => (
                <li key={r.href}>
                  <a href={r.href} className="ws-link is-tall">
                    <span style={{ display: 'flex', gap: '0.85rem', alignItems: 'flex-start', minWidth: 0 }}>
                      <span className="tp-fig-ico" style={{ flex: 'none' }}>{createElement(RELATED_ICONS[r.label] || BookOpen, { size: 17, strokeWidth: 2.2, 'aria-hidden': 'true' })}</span>
                      <span style={{ minWidth: 0 }}>
                        <small>{r.label}</small>
                        {r.title}
                        <span className="ws-body">{r.body}</span>
                      </span>
                    </span>
                    <ArrowUpRight />
                  </a>
                </li>
              ))}
            </ul>
          </div>
        </section>

        {/* ══ 07 FAQ ══ */}
        <section className="ov-sec">
          <div className="ov-wrap ov-faq">
            <div>
              <span className="ov-eyebrow">07 · FAQ</span>
              <h2 className="ov-title" style={{ fontSize: 'clamp(1.6rem, 3.2vw, 2.2rem)' }}>Audit, answered</h2>
              <p className="ov-lede">Still unsure? <a href="/contact" className="ov-link">Email us.</a></p>
            </div>
            <div className="ov-card ov-card-pad">
              {FAQS.map((item, i) => {
                const isOpen = openFaq === i
                return (
                  <div key={i} className={`fq-item${isOpen ? ' is-open' : ''}`}>
                    <button type="button" className="fq-q" aria-expanded={isOpen} onClick={() => setOpenFaq(isOpen ? null : i)}>
                      <h3>{item.q}</h3>
                      <span className="fq-sign" aria-hidden="true">+</span>
                    </button>
                    <div className="fq-a"><div><p>{item.a}</p></div></div>
                  </div>
                )
              })}
            </div>
          </div>
          <div className="ov-wrap" style={{ marginTop: '2rem' }}><DataFromYouTube /></div>
        </section>
      </div>

      <LandingFooter />
      <NewsletterCaptureTimed source="youtube-channel-audit" />
    </div>
  )
}
