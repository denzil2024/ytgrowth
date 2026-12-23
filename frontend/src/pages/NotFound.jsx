import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import LandingFooter from '../components/LandingFooter'
import SiteHeader from '../components/SiteHeader'
import { useProseStyles } from '../blog/proseStyles.jsx'
import { brandName } from '../brandHost'

/* Not-found page. The server already answers unknown paths with a 404 and a
   noindex body; this keeps the browser on the requested URL with a clear
   message instead of silently redirecting to the home page. */

const SANS = "'Plus Jakarta Sans', system-ui, sans-serif"

function useBreakpoint() {
  const [w, setW] = useState(typeof window !== 'undefined' ? window.innerWidth : 1280)
  useEffect(() => {
    const h = () => setW(window.innerWidth)
    window.addEventListener('resize', h)
    return () => window.removeEventListener('resize', h)
  }, [])
  return { isMobile: w <= 768 }
}

const btn = {
  display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
  fontFamily: SANS, fontSize: 12.5, fontWeight: 700, letterSpacing: '0.1em',
  textTransform: 'uppercase', padding: '15px 30px', textDecoration: 'none',
}

export default function NotFound() {
  useProseStyles()
  const BRAND = brandName()
  useEffect(() => { document.title = `Page not found, ${BRAND}` }, [BRAND])
  const { isMobile } = useBreakpoint()

  return (
    <div style={{ background: 'var(--yte-bg)', minHeight: '100vh', fontFamily: SANS, color: 'var(--yte-ink)' }}>
      <SiteHeader />
      <section style={{ padding: isMobile ? '56px 22px 72px' : '110px 48px 120px', background: 'var(--yte-bg)' }}>
        <div style={{ maxWidth: 760, margin: '0 auto', animation: 'bpFadeUp 0.5s ease both' }}>
          <span className="bp-eyebrow">
            <span aria-hidden="true" className="bp-eyebrow-rule" />
            <span className="bp-eyebrow-text">404</span>
          </span>
          <h1 className="bp-h1" style={{ fontSize: isMobile ? 32 : 48, letterSpacing: '-0.4px' }}>Page not found</h1>
          <p style={{ marginTop: 18, fontSize: 17, lineHeight: 1.6, color: 'var(--yte-soft)', maxWidth: 560 }}>
            There's no page at this address. It may have moved, or the link may have a typo.
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 32 }}>
            <Link to="/" style={{ ...btn, background: 'var(--yte-accent)', color: '#fff' }}>Go to the home page</Link>
            <Link to="/tools" style={{ ...btn, background: 'var(--yte-surface)', color: 'var(--yte-soft)', border: '1px solid var(--yte-line)' }}>Free tools</Link>
            <Link to="/blog" style={{ ...btn, background: 'var(--yte-surface)', color: 'var(--yte-soft)', border: '1px solid var(--yte-line)' }}>Blog</Link>
          </div>
        </div>
      </section>
      <LandingFooter />
    </div>
  )
}
