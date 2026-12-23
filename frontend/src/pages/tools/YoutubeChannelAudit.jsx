import { useEffect, useState, useRef } from 'react'
import LandingFooter from '../../components/LandingFooter'
import { NewsletterCaptureTimed } from '../../components/NewsletterCapture'
import SiteHeader from '../../components/SiteHeader'
import FaqSchema from '../../components/FaqSchema'
import EstimateTag from '../../components/EstimateTag'
import DataFromYouTube from '../../components/DataFromYouTube'

/* ─── Free SEO tool: YouTube Channel Audit ────────────────────────────────
   /tools/youtube-channel-audit. Free, no login, NO AI: the backend
   (routers/channel_audit_routes.py) reads public YouTube Data API fields and
   scores them with fixed rules (routers/channel_audit_score.py) against
   YTGrowth's own published benchmark studies. 3 quota units per fresh audit,
   raw data cached 24h, so re-scoring by niche and share links are free.

   Share links are ?c=@handle: the server marks them noindex, the canonical
   stays on the bare URL. Same editorial skin as the stats checker. */

const DISPLAY = "'Plus Jakarta Sans', system-ui, sans-serif"
const SANS  = "'Plus Jakarta Sans', system-ui, sans-serif"
const PAGE_URL = 'https://ytgrowth.io/tools/youtube-channel-audit'

function useBreakpoint() {
  const [width, setWidth] = useState(typeof window !== 'undefined' ? window.innerWidth : 1280)
  useEffect(() => {
    const handler = () => setWidth(window.innerWidth)
    window.addEventListener('resize', handler)
    return () => window.removeEventListener('resize', handler)
  }, [])
  return { isMobile: width <= 768, isTablet: width <= 1024 }
}

function useGlobalStyles() {
  useEffect(() => {
    if (document.getElementById('ytg-cau-styles')) return
    const style = document.createElement('style')
    style.id = 'ytg-cau-styles'
    style.textContent = `
      :root {
        --yte-bg: #f6f4ef; --yte-bg-2: #efece4; --yte-surface: #ffffff;
        --yte-ink: #14130f; --yte-soft: #5c574e; --yte-muted: #8a8378;
        --yte-line: rgba(20,19,15,0.12); --yte-line-2: rgba(20,19,15,0.22);
        --yte-accent: #e5302a; --yte-accent-soft: rgba(229,48,42,0.07); --yte-dark: #0d0d12;
        --yte-good: #0f7a43; --yte-warn: #a86200;
      }
      *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
      html { scroll-behavior: smooth; scroll-padding-top: 84px; }
      body { background: var(--yte-bg); color: var(--yte-ink); font-family: ${SANS}; overflow-x: hidden; -webkit-font-smoothing: antialiased; }
      @keyframes cauFadeUp { from { opacity:0; transform:translateY(16px) } to { opacity:1; transform:translateY(0) } }
      @keyframes cauSpin { to { transform: rotate(360deg) } }

      .cau-wrap { max-width: 1040px; margin: 0 auto; }
      .cau-eyebrow { display: inline-flex; align-items: center; gap: 12px; margin-bottom: 22px; }
      .cau-eyebrow-rule { width: 26px; height: 1px; background: var(--yte-accent); }
      .cau-eyebrow-text { font-family: ${SANS}; font-size: 11px; font-weight: 600; color: var(--yte-accent); text-transform: uppercase; letter-spacing: 0.18em; }
      .cau-h1 { font-family: ${DISPLAY}; font-weight: 600; letter-spacing: -0.025em; color: var(--yte-ink); line-height: 1.04; }
      .cau-h2 { font-family: ${DISPLAY}; font-weight: 600; letter-spacing: -0.025em; color: var(--yte-ink); line-height: 1.08; }
      .cau-h2 em { font-style: normal; font-weight: 800; color: var(--yte-accent); }
      .cau-lead { font-family: ${SANS}; color: var(--yte-soft); line-height: 1.75; }
      .cau-body p { font-family: ${SANS}; color: var(--yte-soft); line-height: 1.75; margin-bottom: 16px; }
      .cau-body a, .cau-link { color: var(--yte-accent); font-weight: 600; text-decoration: none; }
      .cau-body a:hover, .cau-link:hover { text-decoration: underline; }

      .cau-input, .cau-select { width: 100%; padding: 14px 16px; font-size: 15px; font-weight: 500; font-family: ${SANS}; color: var(--yte-ink); background: var(--yte-surface); border: 1px solid var(--yte-line); border-radius: 0; outline: none; transition: border-color 0.15s; -webkit-appearance: none; }
      .cau-input:focus, .cau-select:focus { border-color: var(--yte-accent); }
      .cau-input::placeholder { color: var(--yte-muted); }
      .cau-select { width: auto; padding: 10px 36px 10px 12px; font-size: 14px; background-image: linear-gradient(45deg, transparent 50%, var(--yte-soft) 50%), linear-gradient(135deg, var(--yte-soft) 50%, transparent 50%); background-position: calc(100% - 18px) 50%, calc(100% - 13px) 50%; background-size: 5px 5px; background-repeat: no-repeat; cursor: pointer; }

      .cau-btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; background: var(--yte-accent); color: #fff; font-family: ${SANS}; font-size: 12.5px; font-weight: 700; letter-spacing: 0.1em; text-transform: uppercase; padding: 14px 28px; border: none; border-radius: 0; cursor: pointer; text-decoration: none; transition: filter 0.18s, transform 0.18s; white-space: nowrap; }
      .cau-btn:hover:not(:disabled) { filter: brightness(1.06); transform: translateY(-1px); }
      .cau-btn:disabled { background: rgba(20,19,15,0.10); color: var(--yte-muted); cursor: not-allowed; transform: none; filter: none; }
      .cau-ghost { display: inline-flex; align-items: center; gap: 6px; padding: 10px 16px; font-family: ${SANS}; font-size: 11.5px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--yte-soft); text-decoration: none; background: var(--yte-bg); border: 1px solid var(--yte-line); white-space: nowrap; cursor: pointer; }
      .cau-ghost:hover { border-color: var(--yte-line-2); color: var(--yte-ink); }

      .cau-card { background: var(--yte-surface); border: 1px solid var(--yte-line); }
      .cau-stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--yte-line); border: 1px solid var(--yte-line); }
      @media (max-width: 1024px) { .cau-stat-grid { grid-template-columns: repeat(2, 1fr); } }
      .cau-check-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }
      @media (max-width: 760px) { .cau-check-grid { grid-template-columns: 1fr; } }
      .cau-bar { height: 6px; background: var(--yte-bg-2); position: relative; overflow: hidden; }
      .cau-bar > span { position: absolute; left: 0; top: 0; bottom: 0; }

      .cau-table { width: 100%; border-collapse: collapse; font-family: ${SANS}; font-size: 14.5px; background: var(--yte-surface); border: 1px solid var(--yte-line); }
      .cau-table th, .cau-table td { text-align: left; padding: 12px 16px; border-bottom: 1px solid var(--yte-line); vertical-align: top; color: var(--yte-soft); line-height: 1.55; }
      .cau-table th { font-size: 11px; font-weight: 700; letter-spacing: 0.12em; text-transform: uppercase; color: var(--yte-muted); background: var(--yte-bg); }
      .cau-table td:first-child { color: var(--yte-ink); font-weight: 600; }

      .cau-faq-answer { display: grid; grid-template-rows: 0fr; opacity: 0; transition: grid-template-rows 0.32s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.25s ease; }
      .cau-faq-answer.open { grid-template-rows: 1fr; opacity: 1; }
      .cau-faq-answer-inner { overflow: hidden; }

      .cau-grow-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; background: var(--yte-line); border: 1px solid var(--yte-line); }
      @media (max-width: 1024px) { .cau-grow-grid { grid-template-columns: repeat(2, 1fr); } }
      @media (max-width: 560px) { .cau-grow-grid { grid-template-columns: 1fr; } }
      .cau-grow-card { display: block; text-decoration: none; background: var(--yte-surface); padding: 24px; transition: background 0.15s; }
      .cau-grow-card:hover { background: var(--yte-bg-2); }

      @media (max-width: 768px) {
        .cau-section-pad { padding-left: 22px !important; padding-right: 22px !important; }
        .cau-table th, .cau-table td { padding: 10px 12px; font-size: 13.5px; }
      }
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

function bandColor(band) {
  if (band === 'Strong') return 'var(--yte-good)'
  if (band === 'Solid') return 'var(--yte-ink)'
  if (band === 'Needs work') return 'var(--yte-warn)'
  return 'var(--yte-accent)'
}

function pointsColor(points) {
  if (points == null) return 'var(--yte-muted)'
  if (points >= 75) return 'var(--yte-good)'
  if (points >= 45) return 'var(--yte-warn)'
  return 'var(--yte-accent)'
}

function shareParam(ch) {
  if (!ch) return ''
  if (ch.handle) return ch.handle.startsWith('@') ? ch.handle : '@' + ch.handle
  return ch.id
}

/* ── Static content ─────────────────────────────────────────────────────── */
const WEIGHTS = [
  { check: 'Upload consistency', weight: 20, measures: 'Public uploads in the last 90 days, capped at 40 points if the last upload is over 30 days old.' },
  { check: 'Recent momentum', weight: 20, measures: 'Median views of your last 10 long-form videos against long-form uploads 11 to 50.' },
  { check: 'Reach per subscriber', weight: 20, measures: 'Median long-form views as a share of subscribers, against the benchmark for your channel size.' },
  { check: 'Engagement', weight: 15, measures: 'Median (likes + comments) / views on long-form videos, against your niche.' },
  { check: 'Breakouts', weight: 10, measures: 'Videos reaching 2x and 5x your own median views.' },
  { check: 'Titles, descriptions and tags', weight: 15, measures: 'Descriptions of 200+ characters, tags, chapters on videos over 8 minutes, and titles of 70 characters or less (half weight).' },
]

const BANDS = [
  { band: 'Strong', range: '80 to 100', what: 'The basics are working. Use the top fix to keep growing, and look at your breakouts for what to make more of.' },
  { band: 'Solid', range: '60 to 79', what: 'A healthy channel with one or two weak spots. Start with the first fix in the list: it is the one worth the most points.' },
  { band: 'Needs work', range: '40 to 59', what: 'Several checks are below benchmark. Fix upload consistency first if it is low, because the other checks need regular uploads to improve.' },
  { band: 'At risk', range: 'Under 40', what: 'Views or uploads have dropped a long way. Post again on a fixed schedule, then compare your newest videos with the ones that used to work.' },
]

const HAND_STEPS = [
  'In YouTube Studio, open Analytics and set the range to the last 90 days. Note views, watch time and subscribers gained against the 90 days before.',
  'Open the Content tab and sort by date. Count your uploads in the last 90 days and the gaps between them.',
  'Under Reach, check impressions click-through rate for your last 10 videos. Low CTR usually means the title or thumbnail is the problem.',
  'Under Engagement, check average view duration and the retention graph of your last 10 videos. Look for the point where most viewers leave.',
  'Check traffic sources: browse, suggested and search. A source that dropped tells you where the views went.',
  'Open your three best videos of all time and list what they share: topic, title shape, thumbnail style, length. That is your next video brief.',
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

/* ── Small components ───────────────────────────────────────────────────── */
function Eyebrow({ children }) {
  return (
    <div className="cau-eyebrow">
      <span aria-hidden="true" className="cau-eyebrow-rule" />
      <span className="cau-eyebrow-text">{children}</span>
    </div>
  )
}

function StatTile({ label, value, sub }) {
  return (
    <div style={{ background: 'var(--yte-surface)', padding: '20px 22px' }}>
      <p style={{ fontFamily: SANS, fontSize: 11, fontWeight: 600, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--yte-muted)', marginBottom: 12 }}>{label}</p>
      <p style={{ fontFamily: DISPLAY, fontSize: 28, fontWeight: 700, letterSpacing: '-0.5px', color: 'var(--yte-ink)', lineHeight: 1 }}>{value}</p>
      {sub && <p style={{ fontFamily: SANS, fontSize: 12.5, color: 'var(--yte-soft)', marginTop: 8, lineHeight: 1.5 }}>{sub}</p>}
    </div>
  )
}

function SectionTitle({ eyebrow, children, size }) {
  return (
    <div style={{ marginBottom: 24, maxWidth: 760 }}>
      <Eyebrow>{eyebrow}</Eyebrow>
      <h2 className="cau-h2" style={{ fontSize: size, textWrap: 'balance' }}>{children}</h2>
    </div>
  )
}

function CheckCard({ c }) {
  const color = pointsColor(c.points)
  return (
    <div className="cau-card" style={{ padding: 24, display: 'flex', flexDirection: 'column', gap: 12 }}>
      <div style={{ display: 'flex', alignItems: 'baseline', justifyContent: 'space-between', gap: 12 }}>
        <h3 style={{ fontFamily: DISPLAY, fontSize: 19, fontWeight: 600, color: 'var(--yte-ink)', letterSpacing: '-0.2px' }}>{c.title}</h3>
        <span style={{ fontFamily: SANS, fontSize: 12, fontWeight: 600, color: 'var(--yte-muted)', whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }}>
          {c.scored ? `${c.points}/100` : 'Not scored'} · weight {c.weight}
        </span>
      </div>
      <div className="cau-bar"><span style={{ width: `${c.points || 0}%`, background: color }} /></div>
      <p style={{ fontFamily: DISPLAY, fontSize: 17, fontWeight: 700, color: c.scored ? color : 'var(--yte-muted)', letterSpacing: '-0.2px' }}>{c.headline}</p>
      <p style={{ fontFamily: SANS, fontSize: 13.5, color: 'var(--yte-soft)', lineHeight: 1.6 }}>{c.detail}</p>
      {c.fix && (
        <p style={{ fontFamily: SANS, fontSize: 14, color: 'var(--yte-ink)', lineHeight: 1.6, borderLeft: '2px solid var(--yte-line-2)', paddingLeft: 12 }}>{c.fix}</p>
      )}
      {c.links?.length > 0 && (
        <div style={{ display: 'flex', flexWrap: 'wrap', gap: '6px 16px', marginTop: 'auto' }}>
          {c.links.map(l => <a key={l.href} href={l.href} className="cau-link" style={{ fontFamily: SANS, fontSize: 13 }}>{l.label} →</a>)}
        </div>
      )}
    </div>
  )
}

/* ── Main component ─────────────────────────────────────────────────────── */
export default function YoutubeChannelAudit() {
  useGlobalStyles()
  const { isMobile, isTablet } = useBreakpoint()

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
  const H1 = isMobile ? 36 : isTablet ? 50 : 58
  const H2 = isMobile ? 28 : 40

  return (
    <div style={{ fontFamily: SANS, background: 'var(--yte-bg)', color: 'var(--yte-ink)', overflowX: 'clip' }}>
      <SiteHeader />
      <FaqSchema items={FAQS} />
      {SCHEMA.map((ld, i) => (
        <script key={i} type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(ld) }} />
      ))}

      {/* ══ HERO + INPUT ══ */}
      <section className="cau-section-pad" style={{ padding: isMobile ? '60px 22px 44px' : '104px 48px 60px' }}>
        <div className="cau-wrap" style={{ animation: 'cauFadeUp 0.5s ease both' }}>
          <Eyebrow>Free tool</Eyebrow>
          <h1 className="cau-h1" style={{ fontSize: H1, marginBottom: 22, maxWidth: 860 }}>Free YouTube Channel Audit</h1>
          <p className="cau-lead" style={{ fontSize: isMobile ? 16 : 17.5, marginBottom: 28, maxWidth: 680, textWrap: 'pretty' }}>
            Paste any channel and get a score out of 100 on six checks: upload consistency, recent momentum, reach per subscriber, engagement, breakouts and metadata. Each one is measured against real benchmarks from our own studies, with a fix for every weak spot.
          </p>

          <form onSubmit={handleSubmit} style={{ display: 'flex', gap: 10, maxWidth: 680, flexDirection: isMobile ? 'column' : 'row' }}>
            <input
              type="text"
              value={inputUrl}
              onChange={e => setInputUrl(e.target.value)}
              placeholder="youtube.com/@channel  or  @handle  or  UCxxxxx..."
              className="cau-input"
              aria-label="YouTube channel URL, handle or ID"
            />
            <button type="submit" className="cau-btn" disabled={loading || !inputUrl.trim()}>
              {loading ? 'Auditing…' : 'Audit channel'}
            </button>
          </form>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: 14, flexWrap: 'wrap' }}>
            <label htmlFor="cau-niche" style={{ fontFamily: SANS, fontSize: 13, fontWeight: 600, color: 'var(--yte-soft)' }}>Niche</label>
            <select id="cau-niche" className="cau-select" value={niche} onChange={e => changeNiche(e.target.value)}>
              {!data && <option value="">Detect from channel</option>}
              {(data?.niches || DEFAULT_NICHES).map(n => (
                <option key={n.key} value={n.key}>
                  {n.label}{data && n.key === data.detected_niche ? ' (detected)' : ''}
                </option>
              ))}
            </select>
            <span style={{ fontFamily: SANS, fontSize: 12.5, color: 'var(--yte-muted)' }}>Sets the engagement benchmark.</span>
          </div>

          {error && <p role="alert" style={{ fontFamily: SANS, fontSize: 13.5, color: 'var(--yte-accent)', marginTop: 14, fontWeight: 500 }}>{error}</p>}
          <p style={{ fontFamily: SANS, fontSize: 12.5, color: 'var(--yte-muted)', marginTop: 16, fontWeight: 600, letterSpacing: '0.04em' }}>
            No signup. No email. No AI: public data and fixed rules.
          </p>
        </div>
      </section>

      {loading && !data && (
        <section className="cau-section-pad" style={{ padding: '8px 48px 80px' }}>
          <div className="cau-wrap" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 14 }}>
            <div style={{ width: 30, height: 30, border: '2.5px solid var(--yte-line)', borderTop: '2.5px solid var(--yte-accent)', borderRadius: '50%', animation: 'cauSpin 0.7s linear infinite' }} />
            <p style={{ fontFamily: SANS, fontSize: 14, fontWeight: 500, color: 'var(--yte-soft)' }}>Reading the last 50 uploads from YouTube…</p>
          </div>
        </section>
      )}

      {/* ══ RESULTS ══ */}
      {ch && (
        <section ref={resultsRef} className="cau-section-pad" style={{ padding: isMobile ? '0 22px 72px' : '0 48px 88px', opacity: loading ? 0.55 : 1, transition: 'opacity 0.2s' }}>
          <div className="cau-wrap" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>

            {/* Channel card */}
            <div className="cau-card" style={{ padding: isMobile ? 22 : 28, display: 'flex', alignItems: 'center', gap: isMobile ? 16 : 22, flexWrap: 'wrap' }}>
              {ch.thumbnail
                ? <img src={ch.thumbnail} alt={ch.title} style={{ width: 72, height: 72, borderRadius: '50%', objectFit: 'cover', flexShrink: 0 }} />
                : <div style={{ width: 72, height: 72, borderRadius: '50%', background: 'var(--yte-bg-2)', flexShrink: 0, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: DISPLAY, fontSize: 28, fontWeight: 700, color: 'var(--yte-soft)' }}>{(ch.title || '?').charAt(0).toUpperCase()}</div>}
              <div style={{ flex: 1, minWidth: 200 }}>
                <h2 style={{ fontFamily: DISPLAY, fontSize: isMobile ? 23 : 28, fontWeight: 600, letterSpacing: '-0.4px', lineHeight: 1.12, marginBottom: 6 }}>{ch.title}</h2>
                <p style={{ fontFamily: SANS, fontSize: 13, color: 'var(--yte-muted)', fontWeight: 500 }}>
                  {[shareParam(ch).startsWith('@') ? shareParam(ch) : null, ch.country, ex.channel_age_years != null ? `${ex.channel_age_years} years on YouTube` : null].filter(Boolean).join(' · ')}
                </p>
              </div>
              <a href={`https://www.youtube.com/channel/${ch.id}`} target="_blank" rel="noopener noreferrer" className="cau-ghost">Open on YouTube ↗</a>
            </div>

            <div className="cau-stat-grid">
              <StatTile label="Subscribers" value={ch.subscriberHidden ? 'Hidden' : fmtNum(ch.subscribers)} />
              <StatTile label="Total views" value={fmtNum(ch.total_views)} sub={ex.lifetime_views_per_video ? `${fmtNum(ex.lifetime_views_per_video)} per video, lifetime` : null} />
              <StatTile label="Videos" value={fmtNum(ch.video_count)} />
              <StatTile label="Uploads, last 90 days" value={ex.uploads_90d ?? '–'} />
            </div>

            {/* Score or "too new" */}
            {data.status === 'scored' ? (
              <div className="cau-card" style={{ padding: isMobile ? 24 : 32, display: 'grid', gridTemplateColumns: isMobile ? '1fr' : '220px 1fr', gap: isMobile ? 20 : 36, alignItems: 'center' }}>
                <div>
                  <p style={{ fontFamily: DISPLAY, fontSize: 84, fontWeight: 800, lineHeight: 0.9, letterSpacing: '-2px', color: bandColor(data.band), fontVariantNumeric: 'tabular-nums' }}>{data.score}</p>
                  <p style={{ fontFamily: DISPLAY, fontSize: 20, fontWeight: 700, color: bandColor(data.band), marginTop: 10 }}>{data.band}</p>
                </div>
                <div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 10 }}>
                    <p style={{ fontFamily: SANS, fontSize: 14, fontWeight: 700, color: 'var(--yte-ink)' }}>YTGrowth score: our estimate from public data</p>
                    <EstimateTag color="var(--yte-muted)" />
                  </div>
                  <p style={{ fontFamily: SANS, fontSize: 14, color: 'var(--yte-soft)', lineHeight: 1.65, marginBottom: 14 }}>
                    Six checks on the last {ex.sample_size} public uploads, weighted to a total out of 100, against {data.niche_label === 'All niches' ? 'all-niche' : data.niche_label} benchmarks. 80+ Strong, 60 to 79 Solid, 40 to 59 Needs work, under 40 At risk.
                  </p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
                    <button type="button" onClick={copyShare} className="cau-ghost">{copied ? 'Link copied' : 'Copy share link'}</button>
                    <span style={{ fontFamily: SANS, fontSize: 12.5, color: 'var(--yte-muted)' }}>{fmtDataDate(data.fetched_at)}</span>
                  </div>
                </div>
              </div>
            ) : (
              <div className="cau-card" style={{ padding: isMobile ? 24 : 32 }}>
                <p style={{ fontFamily: DISPLAY, fontSize: 26, fontWeight: 700, marginBottom: 10 }}>Too new to score</p>
                <p style={{ fontFamily: SANS, fontSize: 14.5, color: 'var(--yte-soft)', lineHeight: 1.65, maxWidth: 640 }}>
                  This channel has {ex.sample_size || 'no'} public upload{ex.sample_size === 1 ? '' : 's'}. The audit needs at least 5 to compare videos with each other, so there's no score yet. The basic stats above are live from YouTube.
                </p>
                <p style={{ fontFamily: SANS, fontSize: 12.5, color: 'var(--yte-muted)', marginTop: 12 }}>{fmtDataDate(data.fetched_at)}</p>
              </div>
            )}

            {/* Top fixes */}
            {data.top_fixes?.length > 0 && (
              <div className="cau-card" style={{ padding: isMobile ? 22 : 28 }}>
                <h3 style={{ fontFamily: DISPLAY, fontSize: 21, fontWeight: 600, letterSpacing: '-0.3px', marginBottom: 6 }}>Your top {data.top_fixes.length} fixes</h3>
                <p style={{ fontFamily: SANS, fontSize: 13, color: 'var(--yte-muted)', marginBottom: 16 }}>Ranked by how many points each one could add.</p>
                <ol style={{ listStyle: 'none', display: 'flex', flexDirection: 'column', gap: 14 }}>
                  {data.top_fixes.map((f, i) => (
                    <li key={f.key} style={{ display: 'grid', gridTemplateColumns: '32px 1fr', gap: 12 }}>
                      <span style={{ fontFamily: DISPLAY, fontSize: 20, fontWeight: 800, color: 'var(--yte-accent)' }}>{i + 1}</span>
                      <div>
                        <p style={{ fontFamily: SANS, fontSize: 13, fontWeight: 700, color: 'var(--yte-ink)', marginBottom: 3 }}>{f.title} <span style={{ color: 'var(--yte-muted)', fontWeight: 600 }}>· up to {Math.round(f.points_missing)} points</span></p>
                        <p style={{ fontFamily: SANS, fontSize: 14.5, color: 'var(--yte-soft)', lineHeight: 1.6 }}>{f.fix}</p>
                      </div>
                    </li>
                  ))}
                </ol>
              </div>
            )}

            {/* Six checks */}
            {data.checks?.length > 0 && (
              <div className="cau-check-grid">
                {data.checks.map(c => <CheckCard key={c.key} c={c} />)}
              </div>
            )}

            {/* Shown, not scored */}
            {ex.sample_size > 0 && (
              <div className="cau-card" style={{ padding: isMobile ? 22 : 28 }}>
                <h3 style={{ fontFamily: DISPLAY, fontSize: 21, fontWeight: 600, letterSpacing: '-0.3px', marginBottom: 16 }}>More from the last {ex.sample_size} uploads <span style={{ fontFamily: SANS, fontSize: 13, color: 'var(--yte-muted)', fontWeight: 500 }}>(not scored)</span></h3>
                <div style={{ display: 'grid', gridTemplateColumns: isMobile ? '1fr' : 'repeat(3, 1fr)', gap: 18 }}>
                  <div>
                    <p style={{ fontFamily: SANS, fontSize: 11, fontWeight: 600, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--yte-muted)', marginBottom: 6 }}>Shorts vs long-form</p>
                    <p style={{ fontFamily: SANS, fontSize: 14, color: 'var(--yte-ink)', lineHeight: 1.6 }}>
                      {Math.round((ex.shorts_share || 0) * 100)}% Shorts ({ex.shorts_count}), {ex.long_count} long-form.<br />
                      Median views: Shorts {fmtNum(ex.shorts_median_views)}, long-form {fmtNum(ex.long_median_views)}.
                    </p>
                    <p style={{ fontFamily: SANS, fontSize: 12, color: 'var(--yte-muted)', marginTop: 4 }}>A Short here means 3 minutes or less, an approximation: YouTube's API doesn't label Shorts.</p>
                  </div>
                  <div>
                    <p style={{ fontFamily: SANS, fontSize: 11, fontWeight: 600, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--yte-muted)', marginBottom: 6 }}>Usual upload time</p>
                    <p style={{ fontFamily: SANS, fontSize: 14, color: 'var(--yte-ink)', lineHeight: 1.6 }}>
                      {ex.top_weekday ? `${ex.top_weekday}s, ${String(ex.top_hour_utc).padStart(2, '0')}:00 UTC` : '–'}
                    </p>
                    <p style={{ fontFamily: SANS, fontSize: 12, color: 'var(--yte-muted)', marginTop: 4 }}>Most common weekday and hour across these uploads.</p>
                  </div>
                  <div>
                    <p style={{ fontFamily: SANS, fontSize: 11, fontWeight: 600, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'var(--yte-muted)', marginBottom: 6 }}>Most viewed</p>
                    {ex.most_viewed && (
                      <a href={`https://www.youtube.com/watch?v=${ex.most_viewed.id}`} target="_blank" rel="noopener noreferrer" style={{ textDecoration: 'none', display: 'flex', gap: 10 }}>
                        {ex.most_viewed.thumbnail && <img src={ex.most_viewed.thumbnail} alt="" style={{ width: 96, aspectRatio: '16/9', objectFit: 'cover', flexShrink: 0 }} />}
                        <span style={{ fontFamily: SANS, fontSize: 13.5, color: 'var(--yte-ink)', lineHeight: 1.4 }}>{ex.most_viewed.title}<br /><span style={{ color: 'var(--yte-muted)' }}>{fmtNum(ex.most_viewed.views)} views</span></span>
                      </a>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Limits + CTA */}
            <div style={{ background: 'var(--yte-ink)', padding: isMobile ? 26 : 34, color: '#fff' }}>
              <div style={{ display: 'flex', flexDirection: isMobile ? 'column' : 'row', alignItems: isMobile ? 'flex-start' : 'center', gap: isMobile ? 18 : 28 }}>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <p style={{ fontFamily: SANS, fontSize: 15, color: '#fff', fontWeight: 700, marginBottom: 10 }}>What this audit can't see: CTR, retention, traffic sources and audience.</p>
                  <p style={{ fontFamily: SANS, fontSize: 14.5, color: 'rgba(255,255,255,0.7)', lineHeight: 1.65 }}>
                    The full Channel Audit reads those from your own channel, covers 10 areas and ranks what to fix first. Pay as you go from $5 with credits that never expire, or subscribe monthly or yearly.
                  </p>
                </div>
                <a href="/features/channel-audit" className="cau-btn" style={{ padding: '16px 28px', flexShrink: 0 }}>See the full audit →</a>
              </div>
            </div>

            <DataFromYouTube />
          </div>
        </section>
      )}

      {/* ══ HOW THE SCORE WORKS ══ */}
      <section className="cau-section-pad" style={{ padding: isMobile ? '64px 22px' : '96px 48px', background: 'var(--yte-surface)', borderTop: '1px solid var(--yte-line)', borderBottom: '1px solid var(--yte-line)' }}>
        <div className="cau-wrap cau-body">
          <SectionTitle eyebrow="Method" size={H2}>How the score works</SectionTitle>
          <p style={{ maxWidth: 760 }}>
            The audit reads three things from the YouTube Data API: the channel's public stats, its last 50 uploads, and each of those videos' views, likes, comments, length, title, description and tags. That costs 3 units of our daily API quota and takes a couple of seconds. Then six checks run on that data. Each check scores 0 to 100, and the total is a weighted sum, so a weak upload schedule costs more than a missing tag.
          </p>
          <div style={{ overflowX: 'auto', margin: '24px 0' }}>
            <table className="cau-table">
              <thead><tr><th>Check</th><th>Weight</th><th>What it measures</th></tr></thead>
              <tbody>
                {WEIGHTS.map(w => <tr key={w.check}><td>{w.check}</td><td style={{ fontVariantNumeric: 'tabular-nums' }}>{w.weight}</td><td>{w.measures}</td></tr>)}
              </tbody>
            </table>
          </div>
          <p style={{ maxWidth: 760 }}>
            A few rules keep the numbers honest. Videos under 7 days old are left out of every views figure, because their views are still climbing. Every figure is a median, never an average, so one viral video can't hide a slump. Shorts and long-form are judged separately, and a Short here means 3 minutes or less, which is an approximation because YouTube's API doesn't say which videos are Shorts. If a channel hides its likes on a video, that video is dropped from the engagement check, and any check with fewer than 5 usable videos says "Not enough data" and leaves the score instead of guessing. Channels with fewer than 5 public uploads get basic stats and no score.
          </p>
          <p style={{ maxWidth: 760 }}>
            Every fix sentence is written in advance, one per band of each check. Nothing on this page is generated by AI: the same channel on the same day always gets the same score.
          </p>
        </div>
      </section>

      {/* ══ BENCHMARKS ══ */}
      <section className="cau-section-pad" style={{ padding: isMobile ? '64px 22px' : '96px 48px' }}>
        <div className="cau-wrap cau-body" style={{ maxWidth: 1040 }}>
          <SectionTitle eyebrow="Benchmarks" size={H2}>Where the benchmarks come from</SectionTitle>
          <div style={{ maxWidth: 760 }}>
            <p>
              <strong style={{ color: 'var(--yte-ink)' }}>Reach per subscriber.</strong> Our <a href="/blog/youtube-views-per-sub-tier">views per subscriber study</a> measured 1,152 channels and 55,964 videos. The median upload reaches 10.58% of subscribers at 10K, 5.29% at 100K and 2.93% at 1M. The audit draws a line between those three points on a log scale and reads off the benchmark for your exact subscriber count. Below 10K it uses the 10K figure, the smallest tier in the study, and the check says so.
            </p>
            <p>
              <strong style={{ color: 'var(--yte-ink)' }}>Engagement.</strong> Our <a href="/blog/youtube-engagement-rate">engagement rate study</a> measured (likes + comments) / views across 49,802 videos. Long-form medians run from 2.290% in news to 4.659% in beauty, so the audit compares you with your own niche, not one site-wide number. For niches the study didn't publish a figure for (vlogs, sports, comedy, entertainment, and channels in no clear niche), it uses the median for your subscriber tier from the same study instead.
            </p>
            <p>
              <strong style={{ color: 'var(--yte-ink)' }}>Breakouts.</strong> Our <a href="/blog/youtube-viral-views-multiple">viral views study</a> checked 54,880 videos against each channel's own median: 22.4% reach 2x and about 8% reach 5x. The audit uses the same idea, an <a href="/blog/youtube-outlier-video">outlier score</a>, on your last 50 uploads.
            </p>
          </div>
        </div>
      </section>

      {/* ══ LIMITS + READING ══ */}
      <section className="cau-section-pad" style={{ padding: isMobile ? '64px 22px' : '96px 48px', background: 'var(--yte-surface)', borderTop: '1px solid var(--yte-line)', borderBottom: '1px solid var(--yte-line)' }}>
        <div className="cau-wrap cau-body">
          <SectionTitle eyebrow="Limits" size={H2}>What a free audit can't see</SectionTitle>
          <p style={{ maxWidth: 760 }}>
            Click-through rate, audience retention, traffic sources and audience demographics are private. YouTube only shows them to the channel owner in YouTube Studio, and they explain most of why a video does or doesn't take off. This audit can tell you that your last 10 videos get fewer views than the 40 before, but not whether that's because fewer people clicked or because more people left early. Treat the score as a first pass from the outside, then open Studio, or run the <a href="/features/channel-audit">full Channel Audit</a>, to find the cause.
          </p>

          <div style={{ marginTop: 56 }}>
            <SectionTitle eyebrow="Reading it" size={H2}>How to read your score</SectionTitle>
          </div>
          <div style={{ overflowX: 'auto', marginBottom: 20 }}>
            <table className="cau-table">
              <thead><tr><th>Band</th><th>Score</th><th>What to do first</th></tr></thead>
              <tbody>
                {BANDS.map(b => <tr key={b.band}><td style={{ color: bandColor(b.band) }}>{b.band}</td><td style={{ whiteSpace: 'nowrap' }}>{b.range}</td><td>{b.what}</td></tr>)}
              </tbody>
            </table>
          </div>
          <p style={{ maxWidth: 760 }}>
            The top three fixes are ranked by points on the table: a check's weight times the points it's missing. Do the first one before the others. A low score isn't a verdict on the content: a channel that paused for two months loses most of its consistency points, and those come back as soon as uploads restart.
          </p>
        </div>
      </section>

      {/* ══ BY HAND ══ */}
      <section className="cau-section-pad" style={{ padding: isMobile ? '64px 22px' : '96px 48px' }}>
        <div className="cau-wrap cau-body">
          <SectionTitle eyebrow="By hand" size={H2}>How to audit a channel by hand</SectionTitle>
          <p style={{ maxWidth: 760 }}>
            If it's your channel, YouTube Studio has the private half of the picture. Six steps, about 30 minutes. The full walkthrough is in our <a href="/blog/youtube-channel-audit">YouTube channel audit guide</a>.
          </p>
          <ol style={{ maxWidth: 760, paddingLeft: 22, display: 'flex', flexDirection: 'column', gap: 10, marginTop: 8 }}>
            {HAND_STEPS.map((s, i) => <li key={i} style={{ fontFamily: SANS, fontSize: 15.5, color: 'var(--yte-soft)', lineHeight: 1.7 }}>{s}</li>)}
          </ol>
          <p style={{ maxWidth: 760, marginTop: 20 }}>
            Views falling with no obvious cause? Read <a href="/blog/youtube-views-dropped-suddenly">why YouTube views drop suddenly</a> and <a href="/blog/youtube-channel-plateau">how to get past a plateau</a>.
          </p>
        </div>
      </section>

      {/* ══ RELATED ══ */}
      <section className="cau-section-pad" style={{ padding: isMobile ? '64px 22px' : '88px 48px', background: 'var(--yte-surface)', borderTop: '1px solid var(--yte-line)', borderBottom: '1px solid var(--yte-line)' }}>
        <div className="cau-wrap">
          <SectionTitle eyebrow="Go further" size={H2}>The studies and tools behind the audit</SectionTitle>
          <div className="cau-grow-grid">
            {RELATED.map(r => (
              <a key={r.href} href={r.href} className="cau-grow-card">
                <div style={{ fontFamily: SANS, fontSize: 11, fontWeight: 600, color: 'var(--yte-accent)', letterSpacing: '0.14em', textTransform: 'uppercase', marginBottom: 12 }}>{r.label}</div>
                <h3 style={{ fontFamily: DISPLAY, fontSize: 18, fontWeight: 600, color: 'var(--yte-ink)', letterSpacing: '-0.2px', marginBottom: 8, lineHeight: 1.25 }}>{r.title}</h3>
                <p style={{ fontFamily: SANS, fontSize: 13.5, color: 'var(--yte-soft)', lineHeight: 1.6 }}>{r.body}</p>
              </a>
            ))}
          </div>
        </div>
      </section>

      {/* ══ FAQ ══ */}
      <div className="cau-section-pad" style={{ padding: isMobile ? '60px 22px' : '104px 48px' }}>
        <div style={{ maxWidth: 1080, margin: '0 auto', display: 'grid', gridTemplateColumns: isMobile ? '1fr' : '320px 1fr', gap: isMobile ? 36 : 80, alignItems: 'start' }}>
          <div>
            <Eyebrow>Frequently asked</Eyebrow>
            <h2 className="cau-h2" style={{ fontSize: 'clamp(34px, 4.4vw, 50px)', marginBottom: 14 }}>Audit, <em>answered.</em></h2>
            <p className="cau-lead" style={{ fontSize: 14.5, maxWidth: 300 }}>
              Still unsure? <a href="/contact" className="cau-link">Email us.</a>
            </p>
          </div>
          <div style={{ borderTop: '1px solid var(--yte-line)' }}>
            {FAQS.map((item, i) => {
              const isOpen = openFaq === i
              return (
                <div key={i} style={{ borderBottom: '1px solid var(--yte-line)' }}>
                  <div
                    onClick={() => setOpenFaq(isOpen ? null : i)}
                    role="button" tabIndex={0} aria-expanded={isOpen}
                    onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setOpenFaq(isOpen ? null : i) } }}
                    style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 18, padding: isMobile ? '20px 0' : '24px 0', cursor: 'pointer', userSelect: 'none' }}
                  >
                    <h3 style={{ flex: 1, fontFamily: DISPLAY, fontSize: isMobile ? 18 : 20, fontWeight: 600, color: isOpen ? 'var(--yte-accent)' : 'var(--yte-ink)', lineHeight: 1.3, letterSpacing: '-0.2px' }}>{item.q}</h3>
                    <span aria-hidden="true" style={{ flexShrink: 0, fontFamily: SANS, fontSize: 26, fontWeight: 300, color: 'var(--yte-accent)', lineHeight: 1, transform: isOpen ? 'rotate(45deg)' : 'none', transition: 'transform 0.2s' }}>+</span>
                  </div>
                  <div className={`cau-faq-answer${isOpen ? ' open' : ''}`}>
                    <div className="cau-faq-answer-inner">
                      <p style={{ fontFamily: SANS, fontSize: isMobile ? 14.5 : 15.5, color: 'var(--yte-soft)', lineHeight: 1.78, paddingBottom: isMobile ? 22 : 26, maxWidth: 680 }}>{item.a}</p>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>

      <div className="cau-section-pad" style={{ padding: isMobile ? '0 22px 40px' : '0 48px 48px' }}>
        <div className="cau-wrap"><DataFromYouTube /></div>
      </div>

      <LandingFooter />
      <NewsletterCaptureTimed source="youtube-channel-audit" />
    </div>
  )
}

const DEFAULT_NICHES = [
  ['all', 'All niches'], ['beauty', 'Beauty'], ['comedy', 'Comedy'], ['cooking', 'Cooking'],
  ['education', 'Education'], ['entertainment', 'Entertainment'], ['finance', 'Finance'],
  ['fitness', 'Fitness'], ['gaming', 'Gaming'], ['music', 'Music'], ['news', 'News'],
  ['sports', 'Sports'], ['tech', 'Tech'], ['travel', 'Travel'], ['vlogs', 'Vlogs'],
].map(([key, label]) => ({ key, label }))
